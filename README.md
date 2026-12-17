# ReplaySafe

Reproduce a duplicate winter-relief parcel dispatch without exporting shelter contacts. A small local developer tool for Winter Hacks 2026, built for one participant, Shubhaang Kataruka, with Codex assistance.

The supplied synthetic incident sends **11 blanket units with the faulty handler**, versus **7 with the corrected handler**. The same sanitised bundle reproduces both outcomes. Blanket identity masking and a fresh identity per arrival each change the corrected outcome. A declared contract that needs a removed contact field is refused without an export.

## Run locally

Tested on Linux with Python 3.12.16. No AWS account, Docker, keys, paid API or cloud resources are needed. Python package downloads need network access.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python demo.py
python evaluate.py
python app.py
```

Open http://127.0.0.1:8765. Choose Winter rush, click **Sanitise & compare**, inspect the comparison and export JSON. Import that JSON to replay with fresh state. Choose Contact routing to see explicit refusal. `python demo.py` is the terminal fallback and writes the same safe bundle to `evidence/example-bundle.json`.

`requirements.in` records direct dependencies; `requirements.txt` pins the actual build environment including transitive dependencies. The earlier Mac preparation environment was unavailable in the scheduled worker, so this is a fresh Python 3.12 environment with Powertools 3.42.1, rather than the preparation environment's 3.41.0. No claim of testing on the user's Mac is made.

## What AWS does here

`replaysafe.sanitize` calls the actual **AWS Powertools for Lambda (Python) DataMasking.erase** utility on a private-field wrapper for every event, then projects an allowlisted export and replaces original identity values with aliases. The fixed wrapper prevents arbitrary input field names from being interpreted as JSONPath. Its erased result is checked before proceeding. This is erasure, not encryption. All unapproved fields are dropped, including the mask placeholder itself.

Powertools `Logger` emits only fixed reason codes, counts and bundle size. It never receives an event body. Tests spy on the erasure call and scan captured diagnostics and reports for seeded fake private values. AWS erasure is visible during `python demo.py`; this is local Python execution, not a Lambda deployment. No SAM, DynamoDB, IAM or cloud integration is claimed.

## Supported contract

`dispatch-v1` accepts an initial stock and an ordered list of synthetic, already-authenticated business events. Required event fields are `event_id`, `parcel_id`, `shelter_id`, and positive integer `units`. Stock is a bounded nonnegative integer. The adapter preserves **supplied observed arrival order**, not creation timestamps. The caller must supply that order correctly.

The deliberately faulty handler dispatches every arrival, allowing duplicate dispatches and negative stock. The fixed example handler dispatches only if neither event nor parcel has previously been dispatched and sufficient stock remains. Rejected insufficient-stock arrivals are not marked dispatched. Handler logic is bundled with this version; importing JSON cannot execute arbitrary code. Each run has fresh in-memory state.

Aliases are consistent within each identifier namespace and bundle; different original values remain different. Original-to-alias maps never leave memory. This preserves relations needed by this contract. It does not preserve arbitrary cross-field identity equality. Quantity, grouping and ordering remain visible; pseudonymisation is not anonymisation.

`contact-routing-v1` is an explicitly **unsupported dependency declaration**, not an implemented contact-routing handler: it declares contact as essential, so export is refused before replay. ReplaySafe does not discover hidden dependencies in arbitrary programs.

## Verification and measurements

Run `python -m pytest -q` and `python evaluate.py`. See [evidence/evaluation.json](evidence/evaluation.json) for actual timestamp, denominators, sizes and local timings. The seeded evaluator generates 300 incidents with 3–30 arrivals, 2–12 source identities, duplicate deliveries, varying parcel quantities and stock shortages. An independent list-based oracle checks both handlers and their full ordered traces. No results against Keploy or Speedscale were measured.

| Transformation | Matching synthetic incidents / 300 |
| --- | ---: |
| Relationship-preserving aliases | 300 |
| Blanket identity masking | 7 |
| New identity per arrival | 21 |

All 300 exported replays matched the independent oracle. All 300 reports excluded seeded `FAKE_` markers. All 300 contact-dependent declarations were refused. These tests describe this generator and contract only. They are not a production privacy audit or universal behaviour-preservation proof.

Capture checks equivalence of the alias replay before offering the bundle. Imported bundles independently reject extra fields, raw identifiers, wrong versions, unsupported contracts, invalid numeric types and checksum changes. SHA-256 covers only sanitised payload bytes. Anyone can recompute it: it detects accidental changes, not malicious authorship. An imported bundle cannot prove the source was authenticated or the original incident was captured truthfully.

## Boundaries

- Replay starts **after authentication**. Sanitised bodies cannot verify original webhook signatures. There is no live Stripe adapter or signature verification in this demo.
- Synthetic data only. Do not paste real customer contacts, credentials or production incidents. Data lives in server memory for processing, in your browser editor while open, and in files you deliberately export. The server does not save incident bodies.
- Sequential fixture logic only: no concurrent workers, external dependencies, clock-based branches or real delivery guarantees. No arbitrary application replay or automatic fix generation.
- Flask development server listens only on loopback and is not a production hosting design. Cloud deployment is optional and was not attempted; additional spending is $0.
- API/terminal behaviour is verified. Browser visual and interaction QA is currently unverified because the available browser cannot reach this worker's loopback server. Run the included UI checklist on the machine hosting the app before recording.

## Submission materials

See `docs/writeup.md`, `docs/demo-narration.md`, `docs/submission-checklist.md` and `docs/build-record.md`. The public repository URL, recorded video and submission receipt remain unset. No entry has been submitted.

## Credits and licence

MIT for original entry source. The organisers' Bug Time Machine prompt informed the concept. Keploy and Speedscale already provide capture/replay and redaction; no novelty or superiority over them is claimed. The narrow contribution is an explicit incident comparison, preserved relationships and an honest refusal path.

ChatGPT/Codex generated and tested the implementation, UI, fixtures and drafts under Shubhaang's scope and timing decisions. Participant review, a recorded demo and final submission are still required. No human interviews, production users or adoption claims exist.

Dependencies are unmodified packages; their own licences apply. AWS Powertools and Flask use MIT licences; inspect installed distribution metadata for transitive licences. Sources: [AWS erasure documentation](https://docs.aws.amazon.com/powertools/python/latest/utilities/data_masking/), [Powertools source](https://github.com/aws-powertools/powertools-lambda-python), [event](https://www.wemakedevs.org/aws/winter), [rules](https://www.wemakedevs.org/aws/winter/rules), [Stripe webhook boundary](https://docs.stripe.com/webhooks), [Keploy](https://keploy.io/faq), [Speedscale](https://docs.speedscale.com/concepts/filter/).
