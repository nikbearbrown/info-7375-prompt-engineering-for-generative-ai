# Audit note

## Executive summary
I’d keep the demo local. Both edit routes now block failed proposals. I can verify the browser session that sent a decision, but I can’t tell who read the change.

## What I knew going in

Before the December 14 critique, the [December 7 scaffold](../evidence/2026-12-07-initial-premortem.txt) had already named a silent change to another day as a risk. The [roadmap](../evidence/2026-12-07-roadmap-risks.txt) also anticipated trouble getting a stranger through setup. I don’t have a separate prediction of what the reviewer would find. The 95% fixture and 90% browser estimates came after the critique, before their respective replays.

## What failed

In Kyoto the planner left out a festival and still passed (F1). The check now sends a missed event back for another try. It can still accept a day without dinner (F3). I’d notice that pretty quickly on the trip.

F2 was more serious. An edit could show an error and still be approved. In the replay I expected the main trip path to catch a day 1 deletion during a day 2 edit.

**Fixture result, 2026-12-15.** The prediction held. The fault dropped Lunch Place from day 1. The edit checker returned `immutable_day_changed` and `rejected_by_checks`. Zero gates opened. Clearing the switch and retrying opened one gate for day 2 alone. The saved plan matched the original at version 1 both times. See `evidence/day2-check.txt`. The [live browser run](evidence.md) also caught a day 1 deletion. With the switch off, the browser test refused the day 2 proposal. The saved checksum matched at all three checkpoints.

## Final review verdicts · December 20, 2026

All ten findings were genuine in the reviewed version. None was a false positive. The [row-by-row assessment](../evidence/review/2026-12-14-independent-review.md) separates observed behavior from possible impact. The December 15 changes cover all ten. The $1 example in finding 1 needs a correction. An edit that lowers an existing overrun can pass. The regression test forces a failed proposal directly.

## Gap Account

The December 14 reviewer could read the code but couldn’t sit next to a traveler. Even a perfect reading of the hash check couldn’t tell whether I noticed the $40 increase or thought the extra cost was worth it. The December 18 receipt confirms the approval and which proposal it covered. My [observation](evidence.md#my-gate-decision--december-18-2026) supplies the context.

The same gap showed up during installation. A code reviewer could check that the commands were valid. It took [two people trying them](../STRANGER-RUN.md) to find out that one person didn’t know how to get the files or where to type those commands. A repeat run with the revised guide is still missing.

I asked to hide unknown prices and hours. That made the schedule shorter, but a traveler looking at the total can’t tell how much is missing. The API still carries the evidence. I’d bring back a count beside the total and let people expand it to see the missing items and dated sources.

The evaluation has a similar blind spot. Four of four held-out plans passed the agent checks. A parser can supply the wrong price to both the planner and the checker. I’d compare the adult price against the original listing in a separate test before trusting that result.

## Sign-off decision · December 20, 2026

**Withhold public release. Keep Waypoint as a local demo.** I could approve a change to day 2 and see the known total go from $514 to $554. Getting to that screen was harder for someone new. In the [two setup attempts](../STRANGER-RUN.md), Henil got the app running, but my friend who hadn’t used GitHub couldn’t get through installation. I’d want to see that friend finish a trip using the revised guide before calling setup ready.


- **Checked** — Main trip edit rejection and recovery, two price examples and two ambiguous opening times.
- **How** — Saved-plan comparison, direct parser calls and the December 20 backend run. All 88 tests passed.
- **Browser decision** — I approved the day 2 edit as `Smit` on December 18 at 9:10:02 a.m. CST. The [decision log](../evidence/2026-12-18-gate.jsonl) matches the proposal shown in the browser.
- **Not checked** — A repeat install with the revised guide, key rotation or how often real listings trigger parser errors.
- **Not claiming** — A complete trip price or proof of the identity behind a typed name.
- **Cleared by** — Smit approved [one itinerary edit](evidence.md#my-gate-decision--december-18-2026). No one has cleared a public release.

## Supporting files
- [eval/README.md](../eval/README.md) — dev and held-out results
- [eval/deliberate/README.md](../eval/deliberate/README.md) — 12 deliberate failure cases and their limits
- [eval/failures/README.md](../eval/failures/README.md) — failed cases F1–F15
- [evidence/review/2026-12-14-independent-review.md](../evidence/review/2026-12-14-independent-review.md) — final verdicts and the fixes for each finding
- [VERIFICATION.md](../VERIFICATION.md) — what was checked, how, and what was not
- [packet/pre-mortem.md](../packet/pre-mortem.md) — the prediction for the controlled failure

---

Chapter 15 · 9 of 10 · Next → [Transfer reflection](transfer-reflection.md)
