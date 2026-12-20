"""ReplaySafe: local synthetic capture, disclosure checks and bounded replay."""
from copy import deepcopy
from hashlib import sha256
import json
import re
from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.data_masking import DataMasking

CONTRACTS = {
    "dispatch-v1": {"event_id", "parcel_id", "shelter_id", "units"},
    "contact-routing-v1": {"event_id", "parcel_id", "shelter_id", "units", "contact"},
}
SAFE = CONTRACTS["dispatch-v1"]
PREFIX = {"event_id": "event", "parcel_id": "parcel", "shelter_id": "shelter"}
META = dict(contract="dispatch-v1", version="1.0", boundary="synthetic-post-authentication")
MASK = DataMasking()
LOG = Logger(service="replaysafe", level="INFO")


class InvalidIncident(ValueError):
    """Only fixed error text reaches the caller."""


def check(condition, message):
    if not condition:
        raise InvalidIncident(message)


def bounded(n, lo, hi):
    return type(n) is int and lo <= n <= hi


def validate(incident):
    check(type(incident) is dict and type(incident.get("contract")) is str and
          incident["contract"] in CONTRACTS, "Unknown business contract.")
    check(bounded(incident.get("stock"), 0, 100000), "Invalid starting stock.")
    events = incident.get("events")
    check(type(events) is list and 1 <= len(events) <= 1000, "Provide 1 to 1000 arrivals.")
    for e in events:
        check(type(e) is dict and SAFE <= e.keys(), "Missing required event evidence.")
        check(bounded(e["units"], 1, 10000), "Invalid requested quantity.")
        check(all(type(e[k]) is str and 1 <= len(e[k]) <= 200 for k in PREFIX), "Invalid identifier.")


def sanitize(incident):
    """Erase private values once, then assign aliases in observed order."""
    validate(incident)
    check(CONTRACTS[incident["contract"]] <= SAFE, "Required contact would be removed.")
    aliases = {key: {} for key in PREFIX}
    output = []
    excluded = 0
    for raw in incident["events"]:
        # Never turn untrusted keys into JSONPath expressions.
        wrapped = {"approved": {k: raw[k] for k in SAFE},
                   "private": {k: v for k, v in raw.items() if k not in SAFE}}
        excluded += len(wrapped["private"])
        masked = MASK.erase(data=wrapped, fields=['private'])
        if masked['private'] != '*****':
            raise InvalidIncident("AWS erasure failed. Export blocked.")
        clean = masked["approved"]
        row = {"units": clean["units"]}
        for key, prefix in PREFIX.items():
            names = aliases[key]
            row[key] = names.setdefault(clean[key], f"{prefix}_{len(names)+1}")
        output.append(row)
    return output, excluded


def execute(events, stock, handler):
    """Only successful dispatches consume stock or reserve identities."""
    check(handler in ("buggy", "fixed"), "Unsupported handler.")
    seen, sent, trace = set(), set(), []
    for index, event in enumerate(events, 1):
        state = "dispatched"
        if handler == "fixed":
            if event["event_id"] in seen or event["parcel_id"] in sent:
                state = "duplicate_ignored"
            elif event["units"] > stock:
                state = "insufficient_stock"
        quantity = 0
        if state == "dispatched":
            quantity = event["units"]
            stock -= quantity
            seen.add(event["event_id"])
            sent.add(event["parcel_id"])
        trace.append(dict(arrival=index, status=state, units=quantity))
    return dict(remaining_stock=stock, dispatched_units=sum(t["units"] for t in trace),
                dispatches=sum(t["units"] > 0 for t in trace), trace=trace)


def runs(events, stock):
    return {h: execute(events, stock, h) for h in ("buggy", "fixed")}


def digest(payload):
    data = json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(data.encode()).hexdigest()


def replay(bundle):
    """Treat the checksum as an accidental-edit check, never as authority."""
    check(type(bundle) is dict and set(bundle) == {"payload", "sha256"}, "Unexpected bundle fields.")
    p = bundle["payload"]
    check(type(p) is dict and p.keys() == META.keys() | {"events", "stock"},
          "Unexpected payload fields.")
    check(all(p[k] == v for k,v in META.items()), "Unsupported version or replay boundary.")
    validate(p)
    for event in p["events"]:
        check(event.keys() == SAFE, "Unapproved event fields.")
        for k,prefix in PREFIX.items():
            check(re.fullmatch(prefix + r"_[1-9][0-9]{0,5}",event[k]), "Invalid alias.")
    check(digest(p) == bundle["sha256"], "Bundle checksum mismatch.")
    return runs(p["events"],p["stock"])


def capture(incident):
    validate(incident)
    if CONTRACTS[incident["contract"]] - SAFE:
        LOG.info("capture_refused", extra={"reason_code": "required_field_removed"})
        return dict(status="unsupported", reason="This contract needs contact, which the export policy removes. No bundle created.")
    events, excluded = sanitize(incident)
    stock = incident["stock"]
    p = dict(META, stock=stock, events=events)
    bundle = dict(payload=p, sha256=digest(p))
    reference = runs(incident["events"], stock)
    restored = replay(json.loads(json.dumps(bundle)))
    check(restored == reference, "Sanitisation changed a decision. Export blocked.")
    comparisons = {}
    for mode in ("blanket", "per-arrival", "aliases"):
        transformed = deepcopy(events)
        if mode != "aliases":
            for i,e in enumerate(transformed,1):
                for k,prefix in PREFIX.items():
                    e[k] = f"{prefix}_{1 if mode == 'blanket' else i}"
        result = runs(transformed, stock)
        changes = [a["arrival"] for h in ("fixed","buggy")
                   for a,b in zip(reference[h]["trace"],result[h]["trace"]) if a != b]
        comparisons[mode] = dict(matches_reference=result == reference,
            first_change=min(changes,default=None), fixed=result["fixed"])
    metrics = dict(event_count=len(events), excluded_field_count=excluded,
                   bundle_bytes=len(json.dumps(bundle).encode()))
    LOG.info("capture_complete", extra=metrics)
    return dict(status="captured", reference=reference, comparisons=comparisons,
                bundle=bundle, metrics=metrics)


def examples():
    first = dict(event_id="private-event-A", parcel_id="private-parcel-A",
                 shelter_id="private-shelter-A", units=4, contact="FAKE_CONTACT_7591",
                 headers={"Authorization":"FAKE_TOKEN_8821"})
    other = dict(first,event_id="private-event-B",parcel_id="private-parcel-B",units=3)
    another = dict(other,shelter_id="private-shelter-B")
    return {
        "winter-rush": dict(contract="dispatch-v1",stock=20,events=[first,deepcopy(first),other]),
        "two-claims": dict(contract="dispatch-v1",stock=7,events=[
            first,dict(first,event_id="private-event-C",contact="FAKE_SECOND"),another]),
        "scarce-stock": dict(contract="dispatch-v1", stock=5, events=[first,another]),
        "unsupported-contact": dict(contract="contact-routing-v1",stock=20,events=[first])
    }
