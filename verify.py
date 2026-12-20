"""A separate, list-based reference and reproducible synthetic workload."""
from copy import deepcopy
from contextlib import redirect_stdout
from io import StringIO
import json
import random
import subprocess
import sys
from replaysafe import InvalidIncident, capture, digest, examples, replay


def oracle(events, stock, fixed):
    accepted = []
    trace = []
    for index, e in enumerate(events, 1):
        duplicate = any(e['event_id'] == old['event_id'] or e['parcel_id'] == old['parcel_id']
                        for old in accepted)
        status = 'dispatched'
        if fixed and duplicate:
            status = 'duplicate_ignored'
        elif fixed and e['units'] > stock:
            status = 'insufficient_stock'
        units = e['units'] if status == 'dispatched' else 0
        stock -= units
        if units:
            accepted.append(e)
        trace.append({'arrival':index,'status':status,'units':units})
    return {'remaining_stock':stock,'dispatched_units':sum(x['units'] for x in trace),
            'dispatches':len(accepted),'trace':trace}


def reject(call, value):
    try:
        call(value)
    except InvalidIncident:
        return
    raise AssertionError("Should have refused this input")


def smoke():
    presets = examples()
    r = capture(presets["winter-rush"])
    assert [r["reference"][k]["dispatched_units"] for k in ("buggy","fixed")] == [11,7]
    assert [(b["fixed"]["dispatched_units"],b["first_change"]) for b in
            r["comparisons"].values()] == [(4,3),(11,2),(7,None)]
    for k in ("winter-rush","two-claims"):
        record = capture(presets[k])
        assert replay(record["bundle"]) == record["reference"]
        assert record["reference"]["fixed"]["dispatches"] == 2
        assert record["reference"]["fixed"]["dispatched_units"] == 7
    pair = capture(presets["two-claims"])["bundle"]["payload"]["events"]
    assert pair[0]["event_id"] != pair[1]["event_id"]
    assert pair[0]["parcel_id"] == pair[1]["parcel_id"]
    assert pair[0]["shelter_id"] != pair[2]["shelter_id"]
    limited = presets["scarce-stock"]
    assert capture(limited)["reference"]["fixed"]["dispatched_units"] == 4
    limited["events"].reverse()
    assert capture(limited)["reference"]["fixed"]["dispatched_units"] == 3
    for patch in ({"units":4.0},{"units":True},{"units":-1},{"event_id":[]},{"parcel_id":""}):
        q = deepcopy(presets["winter-rush"])
        q["events"][0].update(patch)
        reject(capture,q)
    for patch in ({"contact":"FAKE_NEW"},{"units":True},{"event_id":"raw"}):
        modified = deepcopy(r["bundle"])
        modified["payload"]["events"][0].update(patch)
        modified["sha256"] = digest(modified["payload"])
        reject(replay,modified)
    altered = deepcopy(r["bundle"])
    altered["payload"]["stock"] += 1
    reject(replay,altered)
    assert replay(r["bundle"]) == replay(r["bundle"]) == r["reference"]
    proc = subprocess.run([sys.executable,"demo.py"],capture_output=True,text=True,check=True)
    logs = proc.stdout+proc.stderr
    assert 'capture_complete' in logs and 'required_field_removed' in logs
    assert not any(needle in logs+json.dumps(r) for needle in ("FAKE_","private-","Authorization"))


def evaluate():
    rng = random.Random(20261217)
    matches = dict.fromkeys(["blanket","per-arrival","aliases"],0)
    for case in range(300):
        pool = [dict(event_id=f'FAKE_EVENT_{i}', parcel_id=f'FAKE_PARCEL_{i}',
                     shelter_id=f'FAKE_SHELTER_{i%3}', units=rng.randint(1,8),
                     contact='FAKE_CONTACT_SECRET', headers={'token':'FAKE_TOKEN_SECRET'})
                for i in range(rng.randint(2,12))]
        events = [dict(rng.choice(pool)) for _ in range(rng.randint(3,30))]
        stock = rng.randint(0,100)
        incident = dict(contract="dispatch-v1",stock=stock,events=events)
        report = capture(incident)
        expected = {name:oracle(events,stock,name=="fixed") for name in ("buggy","fixed")}
        assert report["reference"] == replay(report["bundle"]) == expected, case
        assert 'FAKE_' not in json.dumps(report)
        for m,row in report["comparisons"].items():
            matches[m] += row["matches_reference"]
        refused = capture(dict(incident,contract="contact-routing-v1"))
        assert refused["status"] == "unsupported" and "bundle" not in refused
    assert matches["aliases"] == 300
    return dict(seed=20261217, cases=300, oracle_matches=300, refusals=300,
                reports_without_markers=300, matches=matches)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Please run without -O so assertions are active.")
    smoke()
    print(json.dumps(evaluate(),indent=2))
