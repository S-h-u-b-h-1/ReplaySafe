"""Reliable terminal fallback for the same API/UI workflow. Synthetic data only."""
import json
from pathlib import Path
from replaysafe import capture, examples, replay

report = capture(examples()['winter-rush'])
print('WINTER RUSH / post-authentication synthetic incident')
for handler, result in report['reference'].items():
    print(f"{handler}: {result['dispatched_units']} units, {result['dispatches']} dispatches")
for comparison in report['comparisons']:
    print(f"{comparison['mode']}: {'MATCH' if comparison['matches_reference'] else 'MISMATCH'}")
assert replay(report['bundle']) == report['reference']
Path('evidence').mkdir(exist_ok=True)
Path('evidence/example-bundle.json').write_text(json.dumps(report['bundle'],indent=2)+'\n')
print('Sanitised bundle written; fresh-state replay matches reference.')
refused = capture(examples()['unsupported-contact'])
assert refused['status'] == 'unsupported' and 'bundle' not in refused
print('CONTACT ROUTING /', refused['reason'])
