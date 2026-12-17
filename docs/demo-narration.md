# Demo narration — target 2:40, strictly under 3:00

This is a recording script, not evidence that a video exists. Use the running localhost UI on the machine hosting it; terminal fallback is `python demo.py`. Rehearse once and check the finished duration rather than relying on these estimates.

## 0:00–0:20 — problem

“A winter-relief developer sees a blanket parcel dispatched twice. Sharing the incident should not mean sharing shelter contacts and tokens. ReplaySafe checks whether a sanitised incident still reproduces the declared business behaviour. Every value in this demo is synthetic.”

Show Winter rush and its three arrivals. Click Sanitise & compare.

## 0:20–0:50 — real output

“The faulty handler dispatches eleven blanket units. The fixed handler ignores the duplicate and dispatches seven. Here is the observed arrival order: first dispatch, duplicate ignored, then another dispatch. We preserve this supplied order rather than sorting timestamps.”

Point to both output totals and the fixed timeline. Do not claim actual physical parcels were delivered.

## 0:50–1:15 — why simple masking fails

“Blanket masking makes distinct parcels look identical. A new identity per arrival hides the duplicate. Both change this incident's result. Stable aliases preserve identity relationships within each namespace. Capture checks both handlers and the entire ordered trace before offering an export.”

Show the three comparison rows. These are our simple baselines, not benchmarks against commercial tools.

## 1:15–1:40 — export and fresh replay

“This bundle keeps synthetic aliases, units and initial stock. Contact fields, headers and original identifiers are absent. I export and import the same file. Each replay begins with fresh state and reproduces both outcomes. The checksum detects accidental changes; it does not establish trusted authorship.”

Inspect export, download JSON, select it in the replay section. On terminal fallback show `evidence/example-bundle.json` and the successful replay output.

## 1:40–2:00 — refusal

“This dependency declaration requires contact data, which our policy removes. ReplaySafe refuses export instead of pretending the supported dispatch replay proves contact-routing behaviour. We do not automatically discover the dependencies of arbitrary programs.”

Switch to Contact routing and capture. Show EXPORT REFUSED and no bundle.

## 2:00–2:20 — actual AWS integration

“The real AWS Powertools DataMasking utility erases the private wrapper before projection, and Powertools Logger records counts without event bodies. The test suite verifies those library calls and scans for planted fake secrets. This runs locally, with no AWS account or cloud spending.”

Show `sanitize` in `replaysafe.py` plus `python demo.py` fixed structured logs. Do not label this Lambda, DynamoDB, SAM, encryption or cloud deployment.

## 2:20–2:40 — measured evidence and limits

“Across three hundred seeded synthetic incidents, aliases and exported replay matched the independent oracle in all three hundred. Blanket masking matched seven; per-arrival identities matched twenty-one. Three hundred contact-dependent cases were refused. This is a narrow sequential fixture contract, after authentication. Sanitised data is not an original signed webhook request.”

Show evidence/evaluation.json, test result and the real repository URL only once published. Do not say the URL exists before it does.
