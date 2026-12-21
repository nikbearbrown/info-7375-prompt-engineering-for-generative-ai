# The console while the evidence was planted — 2026-12-17

**Historical evidence. Do not regenerate these.**

These fourteen images are the console as it appeared while the planted change in
`dev-stale-cache-01-live-06` was live and `ap-0001`'s fingerprint was **mismatched**:

```
approved fingerprint : 1840cf232a7c3086…
live fingerprint     : 21b4146f54ff7bde…
match                : NO
ev-0055  trace_span  mismatched
```

They are kept because the state they show is no longer reachable. Ashwin restored the evidence at
2026-12-18T01:37:57Z, and a `--restore` cannot be un-run: the run folder now holds the original
bytes, `ev-0055` verifies, and no future capture can show the mismatch again.

They also record a claim the console was making at the time — that a spent approval means *"the
evidence moved after approval"* — which stopped being true the moment the files came back. The
correction is C-018. Keeping the old wording visible is the point: it is easier to argue that a
description was imprecise than to show it, and these show it.

The current screenshots, one level up in `docs/screenshots/`, show the restored state: fingerprint
matching, both citations verified, and `ap-0001` still permanently spent.

Captured by `web/e2e/shots.spec.ts` at 1440px and 1024px, full page.
