import copy
import json
import pytest
from app import app
from replaysafe import capture, digest, examples, replay, sanitize, InvalidIncident

def sample():
    return copy.deepcopy(examples()['winter-rush'])

def test_duplicate_incident_and_two_lossy_baselines():
    report = capture(sample())
    assert report['reference']['buggy']['dispatched_units'] == 11
    assert report['reference']['fixed']['dispatched_units'] == 7
    assert report['reference']['fixed']['remaining_stock'] == 13
    assert [x['status'] for x in report['reference']['fixed']['trace']] == ['dispatched','duplicate_ignored','dispatched']
    assert {x['mode']: x['matches_reference'] for x in report['comparisons']} == {'blanket':False,'per-arrival':False,'aliases':True}
    assert replay(report['bundle']) == report['reference']

def test_namespaces_and_relationships():
    incident = sample()
    incident['events'][0].update(event_id='same', parcel_id='same', shelter_id='same')
    incident['events'][1] = copy.deepcopy(incident['events'][0])
    incident['events'][2]['shelter_id'] = 'same'
    events, _ = sanitize(incident)
    assert events[0] == events[1]
    assert events[0]['event_id'] == 'event_1'
    assert events[0]['parcel_id'] == 'parcel_1'
    assert events[0]['shelter_id'] == events[2]['shelter_id']
    assert events[2]['parcel_id'] != events[0]['parcel_id']

def test_arrival_order_changes_capacity_result():
    incident = examples()['scarce-stock']
    a = capture(incident)
    incident['events'].reverse()
    b = capture(incident)
    assert a['reference']['fixed']['dispatched_units'] == 4
    assert b['reference']['fixed']['dispatched_units'] == 3
    assert replay(a['bundle']) == a['reference']
    assert replay(b['bundle']) == b['reference']

def test_repeated_parcel_with_new_event_is_duplicate():
    incident = sample()
    incident['events'][1]['event_id'] = 'retry-with-new-id'
    assert capture(incident)['reference']['fixed']['dispatches'] == 2

def test_retry_after_insufficient_stock_is_not_marked_dispatched():
    incident = sample()
    incident['stock'] = 3
    assert [x['status'] for x in capture(incident)['reference']['fixed']['trace']] == ['insufficient_stock','insufficient_stock','dispatched']

def test_one_valid_event_and_changed_irrelevant_contact():
    incident = sample()
    incident['events'] = incident['events'][:1]
    report = capture(incident)
    assert report['reference']['buggy']['dispatches'] == report['reference']['fixed']['dispatches'] == 1
    incident['events'].append({**incident['events'][0], 'contact':'FAKE_CHANGED_CONTACT'})
    report = capture(incident)
    assert report['reference']['buggy']['dispatches'] == 2
    assert report['reference']['fixed']['dispatches'] == 1
    assert replay(report['bundle']) == report['reference']

def test_missing_safe_field_is_rejected():
    incident = sample()
    del incident['events'][0]['parcel_id']
    with pytest.raises(InvalidIncident):
        capture(incident)

def test_capture_refuses_if_transformation_breaks_behaviour(monkeypatch):
    import replaysafe
    real_sanitize = replaysafe.sanitize
    def broken(incident, mode='aliases'):
        events, count = real_sanitize(incident, mode)
        if mode == 'aliases': events[0]['units'] += 1
        return events, count
    monkeypatch.setattr(replaysafe,'sanitize',broken)
    with pytest.raises(InvalidIncident, match='changed the declared outcomes'):
        capture(sample())

def test_reference_report_bundle_and_log_do_not_export_private_values(capfd):
    incident = sample()
    incident['events'][0]['odd.secret[*]'] = {'nested': 'FAKE_EXTRA_SECRET'}
    report = capture(incident)
    output = json.dumps(report) + ''.join(capfd.readouterr())
    for secret in ['FAKE_CONTACT_7591','FAKE_TOKEN_8821','FAKE_EXTRA_SECRET','private-event','private-parcel','private-shelter','odd.secret']:
        assert secret not in output
    assert report['excluded_field_count'] == 7

def test_powertools_is_executed(monkeypatch):
    import replaysafe
    original = replaysafe.MASK.erase
    calls = []
    def observed(**kwargs):
        result = original(**kwargs)
        calls.append(result['private'])
        return result
    monkeypatch.setattr(replaysafe.MASK, 'erase', observed)
    capture(sample())
    assert calls and all(x == '*****' for x in calls)

def test_required_removed_field_refuses_without_bundle():
    report = capture(examples()['unsupported-contact'])
    assert report['status'] == 'unsupported'
    assert 'bundle' not in report

def test_replay_is_repeatable_with_fresh_state():
    bundle = capture(sample())['bundle']
    assert replay(bundle) == replay(bundle)

@pytest.mark.parametrize('value', [None, [], {}, {'contract':[]}, {'contract':'other'}, {'contract':'dispatch-v1','stock':True,'events':[]}])
def test_invalid_incident_shapes(value):
    with pytest.raises(InvalidIncident):
        capture(value)

@pytest.mark.parametrize('key,value', [('units',True),('units',1.5),('units',0),('event_id',''),('event_id',{}),('parcel_id','x'*201)])
def test_invalid_event_fields(key,value):
    incident = sample()
    incident['events'][0][key] = value
    with pytest.raises(InvalidIncident):
        capture(incident)

@pytest.mark.parametrize('change', ['checksum','extra-top','extra-payload','private-event','raw-id','contract','boundary','float'])
def test_import_rejects_tampering_even_with_recomputed_checksum(change):
    bundle = capture(sample())['bundle']
    if change == 'extra-top': bundle['secret'] = 'NO'
    if change == 'extra-payload': bundle['payload']['contact'] = 'NO'
    if change == 'private-event': bundle['payload']['events'][0]['contact'] = 'NO'
    if change == 'raw-id': bundle['payload']['events'][0]['event_id'] = 'original@example.test'
    if change == 'contract': bundle['payload']['contract'] = 'contact-routing-v1'
    if change == 'boundary': bundle['payload']['boundary'] = 'original-signed-request'
    if change == 'float': bundle['payload']['events'][0]['units'] = 4.0
    bundle['sha256'] = 'bad' if change == 'checksum' else digest(bundle['payload'])
    with pytest.raises(InvalidIncident):
        replay(bundle)

def test_http_roundtrip_and_invalid_requests():
    client = app.test_client()
    assert client.get('/').status_code == 200
    assert client.get('/api/examples').status_code == 200
    report = client.post('/api/capture', json=sample())
    assert report.status_code == 200
    assert client.post('/api/replay', json=report.json['bundle']).json == report.json['reference']
    for body in [None, [], {'contract':[]}]:
        assert client.post('/api/capture', data=json.dumps(body), content_type='application/json').status_code == 400
    assert client.post('/api/capture', data='{bad', content_type='application/json').status_code == 400
    assert 'no-store' in report.headers['Cache-Control']
