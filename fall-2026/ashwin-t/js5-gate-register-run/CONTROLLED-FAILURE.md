# The controlled failure

## Prediction (written before anything was triggered)

**Author:** Ashwin Thankachan. F1–F5 are my own words, typed in the Claude Code chat on 2026-12-13 shortly before
14:10 ET and pasted verbatim by Claude Code. They are committed before the trigger code exists and before the
supervised run. The question labels are Claude Code's.

**F1. The failure I expect.** I expect an approved Klaviyo posting to become unavailable before release while the saved proposal and approval fingerprint still match.

**F2. The independent check.** The independent pre-release availability check should catch it because it makes a separate per-job request instead of trusting the original collection or approval record.

**F3. How I trigger it.** I would deliberately simulate an HTTP 404 response for posting `8041054003` during the pre-release check, without changing the approved proposal. This must be labeled as a simulated failure and kept separate from live evidence.

**F4. Recovery and review.** The gate should block release, record the reason and require a fresh collection, updated proposal and new approval from me before proceeding.

**F5. Pass and fail.** A valid fingerprint alongside a failed availability check and blocked release would prove the protection worked in this scenario. If the posting is released despite the simulated 404, the check has failed.

## What happened

Not yet run.
