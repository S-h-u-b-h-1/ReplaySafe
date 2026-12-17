"""Deterministic synthetic evaluation; independent expected outcome oracle."""
import json
import logging
import random
import time
from datetime import datetime, timezone
from pathlib import Path
from replaysafe import capture, replay

def oracle(events, stock, fixed):
    accepted = []
    trace = []
    for index, e in enumerate(events, 1):
        duplicate = any(e['event_id'] == old['event_id'] or e['parcel_id'] == old['parcel_id'] for old in accepted)
        status = ('duplicate_ignored' if duplicate else 'insufficient_stock' if e['units'] > stock else 'dispatched') if fixed else 'dispatched'
        units = e['units'] if status == 'dispatched' else 0
        stock -= units
        if status == 'dispatched': accepted.append(e)
        trace.append({'arrival':index,'status':status,'units':units})
    return {'remaining_stock':stock,'dispatched_units':sum(x['units'] for x in trace),'dispatches':len(accepted),'trace':trace}

def main():
    logging.getLogger('replaysafe').setLevel(logging.ERROR)
    rng = random.Random(20261217)
    counts = {'aliases':0,'blanket':0,'per-arrival':0}
    oracle_pass = replay_pass = privacy_pass = refusals = 0
    timings = []
    sizes = []
    for case in range(300):
        pool = [{'event_id':f'FAKE_EVENT_{i}', 'parcel_id':f'FAKE_PARCEL_{i}',
                 'shelter_id':f'FAKE_SHELTER_{i%3}', 'units':rng.randint(1,8),
                 'contact':'FAKE_CONTACT_SECRET','headers':{'token':'FAKE_TOKEN_SECRET'}} for i in range(rng.randint(2,12))]
        events = [dict(rng.choice(pool)) for _ in range(rng.randint(3,30))]
        stock = rng.randint(0,100)
        incident = {'contract':'dispatch-v1','stock':stock,'events':events}
        start = time.perf_counter()
        report = capture(incident)
        timings.append((time.perf_counter()-start)*1000)
        sizes.append(len(json.dumps(report['bundle'],separators=(',',':')).encode()))
        expected = {name:oracle(events,stock,name=='fixed') for name in ('buggy','fixed')}
        oracle_pass += report['reference'] == expected
        replay_pass += replay(report['bundle']) == expected
        privacy_pass += 'FAKE_' not in json.dumps(report)
        for comparison in report['comparisons']:
            counts[comparison['mode']] += comparison['matches_reference']
        refused = capture({**incident,'contract':'contact-routing-v1'})
        refusals += refused['status'] == 'unsupported' and 'bundle' not in refused
    result = {'measured_at_utc':datetime.now(timezone.utc).isoformat(), 'cases':300,'seed':20261217,
              'reference_matches_independent_oracle':oracle_pass,'export_replay_matches_oracle':replay_pass,
              'reports_without_seeded_private_markers':privacy_pass,'required_contact_refusals':refusals,
              'transformation_incident_matches':counts,
              'capture_ms':{'median':round(sorted(timings)[150],3),'p95':round(sorted(timings)[284],3)},
              'bundle_bytes':{'minimum':min(sizes),'median':sorted(sizes)[150],'maximum':max(sizes)},
              'scope':'Synthetic sequential dispatch-v1 fixtures only. Equality checks both declared handlers and full ordered traces. Local timing includes all three transformations; no cloud/network calls. Not a production benchmark or proof for arbitrary handlers.'}
    Path('evidence').mkdir(exist_ok=True)
    Path('evidence/evaluation.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
    assert oracle_pass == replay_pass == privacy_pass == refusals == 300
    assert counts['aliases'] == 300

if __name__ == '__main__': main()
