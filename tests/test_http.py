"""Real TCP roundtrip, separate from Flask's in-process test client."""
import json
import threading
import urllib.request
from app import app
from werkzeug.serving import make_server

def test_live_loopback_capture_replay_and_refusal():
    server = make_server('127.0.0.1', 0, app)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = 'http://127.0.0.1:' + str(server.server_port)
    try:
        with urllib.request.urlopen(base+'/api/examples', timeout=5) as response:
            fixtures = json.load(response)
        def post(route, data):
            request = urllib.request.Request(base+route, data=json.dumps(data).encode(), headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(request, timeout=5) as response:
                return json.load(response)
        report = post('/api/capture', fixtures['winter-rush'])
        assert report['reference']['buggy']['dispatched_units'] == 11
        assert report['reference']['fixed']['dispatched_units'] == 7
        assert post('/api/replay', report['bundle']) == report['reference']
        assert post('/api/capture', fixtures['unsupported-contact'])['status'] == 'unsupported'
    finally:
        server.shutdown()
        thread.join(timeout=5)
        server.server_close()
