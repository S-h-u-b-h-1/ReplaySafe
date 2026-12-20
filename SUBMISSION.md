# ReplaySafe

A developer fixes a duplicate dispatch at a winter relief desk. Can another developer reproduce it without seeing shelter contacts?

ReplaySafe turns a synthetic webhook incident into a shareable regression test. A request for four blankets arrives twice, followed by a different request for three. The faulty handler sends eleven. The fix sends seven. Give every parcel the same ID and the fix sends four. Give each arrival a new ID and it sends eleven.

AWS Powertools for Lambda runs in Python during capture. DataMasking erases private fields and Logger records counts. ReplaySafe preserves identity relationships and arrival order, checks both handlers at every step, and refuses export when a decision needs a removed contact.

Across 300 seeded incidents, stable aliases matched all 300 original traces. The two simple transformations matched 7 and 21. An independent checker verified all 300 replays.

The demo covers one sequential, post-authentication contract. Its JSON cannot verify the original signature. ChatGPT and Codex assisted with code, tests, writing and demo production. The video uses Piper narration and the working site.

## Try it

[Open the winter dispatch desk](https://replaysafe-winter.vercel.app/) and press **Replay arrivals**. Switch to **Limited shelter stock** and reverse the order. Then select **Contact required** to see why an honest refusal matters.

[Watch the demo](https://www.youtube.com/watch?v=Ri1ILQgX5KE) · [GitHub](https://github.com/S-h-u-b-h-1/ReplaySafe) · [Measured results](https://replaysafe-winter.vercel.app/evaluation.json) · [AWS Powertools](https://github.com/aws-powertools/powertools-lambda-python)

Solo project by Shubhaang Kataruka for AWS Winter Hacks 2026. The demo uses synthetic data and the AWS open-source Python library. No AWS cloud deployment or partnership with a relief agency is claimed.
