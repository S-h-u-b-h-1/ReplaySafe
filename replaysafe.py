"""Local synthetic winter-relief replay. No cloud calls or live ingress."""
import copy
import hashlib
import json
import re
from aws_lambda_powertools import Logger
from aws_lambda_powertools.utilities.data_masking import DataMasking

VERSION = '1.0'
CONTRACTS = {'dispatch-v1': ('event_id', 'parcel_id', 'shelter_id', 'units'),
             'contact-routing-v1': ('event_id', 'parcel_id', 'shelter_id', 'units', 'contact')}
SAFE = frozenset(CONTRACTS['dispatch-v1'])
MASK = DataMasking()
LOG = Logger(service='replaysafe', level='INFO')

class InvalidIncident(ValueError):
    pass

def integer(value, low, high):
    return type(value) is int and low <= value <= high

def validate_incident(incident):
    if not isinstance(incident, dict) or not isinstance(incident.get('contract'), str) or incident['contract'] not in CONTRACTS:
        raise InvalidIncident('Choose a declared supported contract.')
    if not integer(incident.get('stock'), 0, 100000):
        raise InvalidIncident('Stock must be an integer from 0 to 100000.')
    events = incident.get('events')
    if not isinstance(events, list) or not 1 <= len(events) <= 1000:
        raise InvalidIncident('Provide 1 to 1000 events.')
    for event in events:
        if not isinstance(event, dict) or not SAFE <= event.keys():
            raise InvalidIncident('Every event needs event_id, parcel_id, shelter_id and units.')
        if not integer(event['units'], 1, 10000):
            raise InvalidIncident('Units must be an integer from 1 to 10000.')
        for key in SAFE - {'units'}:
            if not isinstance(event[key], str) or not 1 <= len(event[key]) <= 200:
                raise InvalidIncident('Identifiers must be nonempty bounded strings.')
    return incident

def sanitize(incident, mode='aliases'):
    """AWS erasure is followed by strict projection; raw keys never enter output."""
    validate_incident(incident)
    if mode not in ('aliases', 'blanket', 'per-arrival'):
        raise InvalidIncident('Unknown transformation.')
    maps = {k: {} for k in ('event_id', 'parcel_id', 'shelter_id')}
    prefixes = {'event_id': 'event', 'parcel_id': 'parcel', 'shelter_id': 'shelter'}
    result = []
    excluded = 0
    for event in incident['events']:
        # Erase every unapproved field with Powertools before projection.
        unknown = [key for key in event if key not in SAFE]
        # Fixed wrapper avoids interpreting untrusted field names as JSONPath.
        wrapped = {'approved': {k: copy.deepcopy(event[k]) for k in SAFE},
                   'private': {k: copy.deepcopy(event[k]) for k in unknown}}
        masked = MASK.erase(data=wrapped, fields=['private'])
        if masked['private'] != '*****':
            raise InvalidIncident('AWS erasure did not produce the declared mask.')
        projected = {'units': masked['approved']['units']}
        excluded += len(unknown)
        for key, mapping in maps.items():
            value = event[key]
            if value not in mapping:
                mapping[value] = f'{prefixes[key]}_{len(mapping)+1}'
            projected[key] = (mapping[value] if mode == 'aliases' else
                              f'{prefixes[key]}_{1 if mode == "blanket" else len(result)+1}')
        result.append(projected)
    return result, excluded

def execute(events, stock, handler):
    """Fixed handler deduplicates event AND parcel; all state is fresh per run."""
    seen_events, seen_parcels, trace = set(), set(), []
    for i, event in enumerate(events):
        status = 'dispatched'
        if handler == 'fixed':
            if event['event_id'] in seen_events or event['parcel_id'] in seen_parcels:
                status = 'duplicate_ignored'
            elif event['units'] > stock:
                status = 'insufficient_stock'
        elif handler != 'buggy':
            raise InvalidIncident('Unknown example handler.')
        if status == 'dispatched':
            stock -= event['units']
            seen_events.add(event['event_id'])
            seen_parcels.add(event['parcel_id'])
        trace.append({'arrival': i+1, 'status': status, 'units': event['units'] if status == 'dispatched' else 0})
    return {'remaining_stock': stock, 'dispatched_units': sum(x['units'] for x in trace),
            'dispatches': sum(x['status'] == 'dispatched' for x in trace), 'trace': trace}

def digest(payload):
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()

def capture(incident):
    validate_incident(incident)
    if not set(CONTRACTS[incident['contract']]) <= SAFE:
        LOG.info('capture_refused', extra={'reason_code': 'required_field_removed'})
        return {'status': 'unsupported', 'reason': 'This contract needs contact, which the export policy removes. No bundle created.'}
    events, excluded = sanitize(incident)
    payload = {'version': VERSION, 'contract': 'dispatch-v1', 'boundary': 'synthetic-post-authentication',
               'stock': incident['stock'], 'events': events}
    bundle = {'payload': payload, 'sha256': digest(payload)}
    comparisons = []
    originals = {h: execute(incident['events'], incident['stock'], h) for h in ('buggy', 'fixed')}
    for mode in ('blanket', 'per-arrival', 'aliases'):
        transformed, _ = sanitize(incident, mode)
        runs = {h: execute(transformed, incident['stock'], h) for h in ('buggy', 'fixed')}
        comparisons.append({'mode': mode, 'matches_reference': runs == originals, 'runs': runs})
    if not comparisons[-1]['matches_reference'] or replay(bundle) != originals:
        raise InvalidIncident('Sanitised replay changed the declared outcomes; no export created.')
    LOG.info('capture_complete', extra={'event_count': len(events), 'excluded_field_count': excluded,
                                       'bundle_bytes': len(json.dumps(bundle).encode())})
    return {'status': 'captured', 'bundle': bundle, 'excluded_field_count': excluded,
            'reference': originals, 'comparisons': comparisons,
            'scope': 'Synthetic dispatch-v1 only; outcome comparison checks this incident, not arbitrary production equivalence.'}

def replay(bundle):
    """Validate imported structure independently of its untrusted checksum."""
    if not isinstance(bundle, dict) or set(bundle) != {'payload', 'sha256'}:
        raise InvalidIncident('Invalid bundle structure.')
    payload = bundle['payload']
    if not isinstance(payload, dict) or set(payload) != {'version','contract','boundary','stock','events'}:
        raise InvalidIncident('Invalid bundle fields.')
    if payload.get('version') != VERSION or payload.get('contract') != 'dispatch-v1' or payload.get('boundary') != 'synthetic-post-authentication':
        raise InvalidIncident('Unsupported bundle version, contract or replay boundary.')
    validate_incident(payload)
    for event in payload['events']:
        if set(event) != SAFE:
            raise InvalidIncident('Bundle contains unapproved event fields.')
        for key, prefix in [('event_id','event'),('parcel_id','parcel'),('shelter_id','shelter')]:
            if not re.fullmatch(prefix+r'_[1-9][0-9]{0,5}', event[key]):
                raise InvalidIncident('Bundle identifiers must be synthetic aliases.')
    if not isinstance(bundle['sha256'], str) or digest(payload) != bundle['sha256']:
        raise InvalidIncident('Bundle checksum mismatch.')
    return {h: execute(payload['events'], payload['stock'], h) for h in ('buggy', 'fixed')}

def examples():
    first = {'event_id':'private-event-A', 'parcel_id':'private-parcel-A','shelter_id':'private-shelter-A',
             'units':4,'contact':'FAKE_CONTACT_7591','headers':{'Authorization':'FAKE_TOKEN_8821'}}
    second = {**first, 'event_id':'private-event-B','parcel_id':'private-parcel-B','units':3}
    return {'winter-rush': {'contract':'dispatch-v1','stock':20,'events':[first,copy.deepcopy(first),second]},
            'scarce-stock': {'contract':'dispatch-v1','stock':5,'events':[first,second]},
            'unsupported-contact': {'contract':'contact-routing-v1','stock':20,'events':[first]}}
