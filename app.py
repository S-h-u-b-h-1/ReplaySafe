"""Loopback-only development server; no persistent incident storage."""
from flask import Flask, jsonify, request, send_from_directory
from replaysafe import capture, replay, examples, InvalidIncident

app = Flask(__name__, static_folder='static')
app.config['MAX_CONTENT_LENGTH'] = 1024 * 1024

@app.after_request
def headers(response):
    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['Content-Security-Policy'] = "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:; frame-ancestors 'none'"
    return response

@app.errorhandler(InvalidIncident)
def invalid(error):
    return jsonify(error=str(error)), 400

@app.errorhandler(400)
def bad_json(error):
    return jsonify(error='Provide valid JSON.'), 400

@app.get('/')
def home():
    return send_from_directory('static', 'index.html')

@app.get('/api/examples')
def presets():
    return jsonify(examples())

@app.post('/api/capture')
def create():
    return jsonify(capture(request.get_json()))

@app.post('/api/replay')
def run():
    return jsonify(replay(request.get_json()))

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=8765, debug=False)
