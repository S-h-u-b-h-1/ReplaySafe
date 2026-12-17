# ReplaySafe — incident replay for a winter-relief developer

**Participant:** Shubhaang Kataruka, solo. **Status:** local implementation and measured terminal/API evidence; publication and video pending.

Winter-relief dispatches can receive duplicate webhook deliveries. Reproducing a duplicate parcel bug with a colleague should not require forwarding shelter contacts or tokens. But deleting or flattening identity data can change the failure. ReplaySafe creates an inspectable synthetic replay bundle and checks the supported behaviour before exporting it.

The demo adapts to the current winter/festive event theme: a volunteer blanket-parcel dispatch workflow. It is an invented scenario, not an integration with a real relief organisation, Stripe account or production webhook.

Implemented during the build window: a Flask local UI/API, three synthetic scenarios, strict input validation, actual AWS Powertools erasure and structured diagnostics, consistent per-bundle aliases, two declared example handlers, a comparison against two lossy transformations, safe bundle export/import, refusal of a contact-dependent contract, regression tests, and a reproducible seeded evaluation. There is no cloud deployment and no extra spending.

The faulty handler sends eleven blanket units in the main incident. The corrected example sends seven, ignoring one duplicate. Stable aliases reproduce both outcomes. Blanket masking merges unrelated parcels; per-arrival identities erase duplication. Both fail on this incident. A contact-dependent declaration is refused because erasure removes essential evidence. That contract is a rejection fixture, not an implemented routing product.

AWS Powertools `DataMasking.erase` processes a wrapper of all non-allowlisted event fields before projection. Original identity strings are replaced by scoped aliases and the map stays in memory. Powertools `Logger` receives fixed messages and counts, never raw bodies. Unit checks confirm real erasure calls and scan reports/logs for planted fake secrets. Local open-source AWS integration was chosen because cloud access was unverified and the spending limit was $0.

In 300 seeded generated incidents, both original reference handlers matched a separately implemented list-based oracle in 300/300 cases. Exported alias replay matched that oracle in 300/300. Blanket masking matched reference behaviour in 7/300, and per-arrival identities in 21/300. All 300 contact-dependent declarations were refused. All 300 report serialisations excluded seeded private markers. Exact environment, sizes, timestamps and local capture timings are in `evidence/evaluation.json` and `evidence/verification.txt`. These are synthetic fixture measurements, not competitor or production benchmarks.

The concept is informed by the organisers' Bug Time Machine prompt. Keploy and Speedscale already offer capture/replay and redaction. No claim that replay plus masking is new, or that ReplaySafe beats those tools, is justified. The implemented contribution is a small explicit behaviour comparison, preserved relationships and order, and refusal when a declared dependency is lost.

The supported contract is sequential `dispatch-v1` in fresh in-memory state. It does not model concurrency, external services or hidden dependencies. Replay begins after authentication; exported bytes cannot verify original webhook signatures, and imported bundles prove no source authenticity. A SHA-256 digest is an integrity check only. Aliases and remaining structure are pseudonymous, not universally anonymous. The UI is implemented, but browser interaction/visual checks were blocked because the available remote browser could not reach this worker's localhost. Terminal and HTTP checks passed.

ChatGPT/Codex generated and verified code, tests, evaluation, UI and drafts under the participant's decisions and constraints. Participant review and recording remain pending. Dependencies and licences are credited in README; original source uses MIT. No real customer data, user study, production adoption or winning claim is asserted.

Publish this draft only after the final test evidence and real repository/video links are checked. Links are deliberately not invented here.
