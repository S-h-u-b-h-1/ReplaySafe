# Delivery status

This checkpoint is not a submitted entry.

- [x] Read preparation plan v4, worksheet v1 and pinned preparation dependencies.
- [x] Rechecked current official event/rules and adapted to winter/festive theme.
- [x] Waited for 17 December 2026 08:00 IST before project source creation.
- [x] New local Git repository, working code, tests and measured evaluation.
- [x] Running AWS open-source integration with local-only, $0 route.
- [x] README, licence, credits, writeup and under-three-minute narration prepared.
- [ ] Participant review and browser UI checklist below.
- [ ] Create a new public GitHub repository and push the actual history.
- [ ] Verify repository opens signed out; no secrets or raw incident files included.
- [ ] Record actual demo, verify duration is strictly under 3 minutes, upload to YouTube public/unlisted, test signed out.
- [ ] Read the live event submission form, fill actual fields and observe final-action requirements.
- [ ] Submit before the official deadline; save and verify receipt and final links.

## Timing

Official window checked at kickoff: 17 December 2026 08:00 IST through the end of 20 December at midnight IST, interpreted as 21 December 00:00 IST. Internal submission target: 20 December 21:00 IST. If official wording is clarified, use the earlier applicable cutoff. Stop all entry edits at the deadline; do not backdate commits. No background entry editing process is installed by this checkpoint.

## Real blockers at this checkpoint

The requested Mac workspace was not mounted in this worker. Source is in the portable checkpoint, not silently written to `/Users/shubhaang/...`. Restore it there or another empty directory. The new venv differs from preparation; exact installed pins are included.

GitHub CLI has no signed-in account, and the available connector has no new-repository creation capability. No public repository was created, no token was requested, and no unrelated repository was reused. After normal GitHub authentication on the user's machine, use:

```sh
gh repo create ReplaySafe --public --source=. --remote=origin --push
```

Run this from the restored repository after reviewing its contents. If that name already exists, choose a fresh name instead of overwriting anything. The ZIP contains complete local Git history. A git bundle is included as an additional portable backup.

The extension browser tool was unavailable. The cloud browser could not connect to worker loopback. The worker's Chromium install lacked an executable, and its official download returned 403. No security permissions were weakened. This blocks visual/browser interaction verification and demo recording here, not the passing terminal/API route.

No YouTube upload or event submission has occurred. Do not claim publication, submission or live deployment until verified.

## UI checklist on the machine running the app

1. Run `python app.py`, open localhost:8765, capture Winter rush. Confirm 11 versus 7 units and MISMATCH/MISMATCH/MATCH rows.
2. Inspect safe export; check original fake contacts/tokens/IDs are absent. Download it and import it. Confirm 11/7 again.
3. Change input; previous result/export must disappear. Malformed JSON shows an error. Re-capture a fixture.
4. Capture Contact routing. Confirm refusal and no visible export. Capture Scarce stock and inspect the arrival-order result.
5. Import a rehashed bundle with an added contact field: rejection must occur. Normal import still works.
6. Check 1440px and 390px widths, keyboard focus, readable screen recording, and no console errors before recording.
