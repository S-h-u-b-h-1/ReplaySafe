# ReplaySafe · Winter dispatch desk

ReplaySafe helps a developer on a winter relief team answer a simple question. Did the desk receive a new request for blankets, or did the same pickup arrive twice?

In the synthetic demo, a four-blanket request repeats before a separate request for three. The faulty handler sends eleven blankets. A fix sends seven. Masking every ID the same way makes the fix send only four, while replacing IDs on every arrival makes it send eleven.

ReplaySafe keeps identity relationships and arrival order. AWS Powertools for Lambda runs locally in Python to erase contact data and headers and log counts. The tool compares each decision before export, replays both handlers from fresh stock, and refuses a contract that needs a removed field.

All 300 seeded synthetic replays matched a separate checker. This covers one sequential handler after authentication. The exported JSON cannot authenticate the original webhook. ChatGPT and Codex assisted with implementation, tests and the demo. The video uses Piper narration and the recorded local run.

## Try it

Select the repeated webhook and press **Replay arrivals**. Pack the first and third arrivals. The second is the same four-blanket parcel. In **Two claims**, distinct event IDs still refer to the same parcel. In **Limited shelter stock**, switch the arrival order with five blankets available and see which request fits. **Contact required** blocks export because a routing decision would depend on erased information.

Export a JSON case, then choose that file to replay it locally in the browser. The page compares each built-in case with Python results before enabling export. Imported files have schema and checksum checks. An import has no raw reference, so it cannot independently establish how the source handler behaved.

## Reproduce

Use Python 3.12, Git and an internet connection to install the pinned AWS library.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python demo.py --export incident.json
python demo.py incident.json
python demo.py --scenario two-claims
python verify.py
python build.py
python -m http.server 8765 --bind 127.0.0.1 --directory dist
```

Visit http://127.0.0.1:8765. The static build runs real AWS Powertools masking and structured logging in Python, checks both handlers and tests the baselines. Only the synthetic replay bundles, results and explicitly public source files are served. A browser-side implementation independently replays the sanitized records. The standard Python library and AWS open-source tools suffice. There are no live signing credentials, cloud services from AWS, real relief partners or customer records.

## Evidence and limits

The seed is 20261217. The generator samples 3 to 30 arrivals from 2 to 12 source records, 1 to 8 units per parcel and 0 to 100 starting stock. Each comparison covers both handlers, every ordered decision, dispatch count, quantity and remaining stock. The list-based checker and the implementation use different state representations. These are measurements on this generator only. We did not benchmark against commercial systems.

Only successful dispatches reserve a parcel or event. Each fixed run checks duplicate event or parcel before available stock. The faulty handler ignores both checks. The unsupported routing case is a dependency declaration only. The replay does not reproduce external services, concurrent transactions or undisclosed dependencies.

Quantities and grouping can still be identifying. SHA-256 can detect accidental edits. Anyone can recompute it. Use synthetic inputs only. Sanitised bytes cannot verify an original signature.

## Provenance and credits

Solo entry by Shubhaang Kataruka. Original local commits 4fb3e79 and 0c08f2d on 17 December 2026. This distribution is a separate release of the web edition developed on 20 December. Its generated source snapshot uses the publication clock and does not contain the earlier local Git history. Run git clone ./ReplaySafe.bundle ReplaySafe with the downloadable bundle. Rebuilding the static site generates a fresh release snapshot of the files in the build allowlist.

Inspired by WeMakeDevs Winter Hacks and the winter Blanket Run prompt. Keploy and Speedscale already offer replay and redaction. The focus here is a small reproducible decision comparison with a refusal path. No general novelty or production safety claim is made.

Original code is MIT licensed. [AWS Powertools for Lambda (Python)](https://github.com/aws-powertools/powertools-lambda-python) is MIT licensed. AI assistance included ChatGPT and Codex for implementation, testing, graphics and writing. The illustrated demo uses actual output from the earlier local Python version, narrated with Piper and the [LJ Speech voice](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_US/ljspeech/medium/MODEL_CARD). Its graphics were rendered with Pillow and FFmpeg.
