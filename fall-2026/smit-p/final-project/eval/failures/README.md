# Failure cases

Each case is something that actually happened in a run (date and evidence given), what caught it (or that nothing
did), and its state now. Written by Claude on 2026-12-10 from the runs logged in FRICTIONAL.md and the eval results in
`eval/*/results/`. "Open" means the failure still happens today.

| # | Case | Seen | Caught by | State |
|---|---|---|---|---|
| F1 | Haiku left out a notable event that fit the trip (嵐山花灯路, Kyoto Dec 11) | 2026-12-07, live Haiku run (FRICTIONAL.md) | nothing at first: the plan passed every check | fixed: `notable_event_missing` sends the plan back (now twice, see F10; test `test_notable_event_that_fits_is_sent_back_twice`) |
| F2 | Edit checker errors were shown but not enforced: a proposal changing another day could be approved | 2026-12-10, found while building the controlled failure | nothing (the UI only displayed the errors) | fixed: `rejected_by_checks` before the gate, `blocked_by_checks` at approval (tests `ControlledFailure`) |
| F3 | No dinner after an evening event in Arashiyama: the area's restaurants list closing by 18:00 | 2026-12-07 rules plan; 2026-12-10 Haiku plan | the validator does not require a dinner slot | open: the day ends without dinner; the plan shows it, it does not invent one |
| F4 | A day pairs distant areas (Nijō Castle, Central, then the Arashiyama event ~10 km away) | 2026-12-07 Haiku run | travel check passes: times are estimated at 25 km/h + 10 min, not routed | open: estimates can be wrong; labeled "estimate, not routed" in the plan notes |
| F5 | Trips more than ~4 weeks out get no events: Google Events lists mostly the coming weeks | 2026-12-07, Kyoto Jan 6-9: 28 events returned, none on the trip dates | shown as "no events listed" | open: a source limit, stated in the README |
| F6 | The departure day's end time is assumed (13:30), because return-flight times are not looked up | every flight plan | stated in the plan notes as an assumption | open |
| F7 | Haiku needs several tries: 3 submissions sent back (stops scheduled while closed, then the missing event) before one was accepted | 2026-12-07 live Haiku run | the validator inside the loop | handled: the checks, not the model, keep the plan valid; costs extra calls |
| F8 | Anyone with the page can approve; the approver's name is free text, not authenticated | by design so far | nothing | open: out of scope for the course build; recorded in packet/gates.md |
| F9 | Over budget that no choice of stops can fix (Boston→Kyoto: $2,184 fare + lodging vs $2,500): the agent retried until its 10-call limit, twice (plan and edit), 20 calls, 323,611 input tokens | 2026-12-10, dev eval run 1 | the step limit (`budget_exhausted`); the product then falls back to the rules plan | fixed: accepted with the over-budget warning shown when transport + lodging alone exceed the budget; an edit is blocked for budget only if it raises the total (tests) |
| F10 | Haiku skipped the notable event again, and the second submission was accepted under the send-back-once rule | 2026-12-10, dev eval run 1 (Osaka→Kyoto) | the check fired once, then let it through | fixed: sent back twice; dev run 2 scheduled it (1/1) |
| F11 | "Make day 2 more relaxed" produced a day with more stops (Chicago→Austin, 4→5) and passed every check | 2026-12-10, dev eval run 1 | nothing in code: whether a request was met is not checkable in general | open: the person at the gate sees "+1 added" in the diff |
| F12 | GSA per diem failed with "no api_key": an empty `GSA_API_KEY=` line in .env overrode the DEMO_KEY default | 2026-12-10, every US case in dev run 1 | recorded as a missing part; nothing broke downstream | fixed (`perdiem.py`) |
| F13 | The routing server returned a 41 km "drive" Boston→Lisbon and 1,778 km Boston→Paris (straight line 5,131 / 5,531 km); Lisbon was then planned as a $5.74 drive, leaving the $2,862 fare out of the total | 2026-12-10, **held-out** run (all three systems) | nothing: the eval's numbers looked fine; found by reading the $304 total | fixed: a road shorter than the straight line is rejected (test `DriveRoute`); found via held-out, logged here and in eval/README.md |
| F14 | The one-shot baseline used place ids that do not exist (4 + 2) and stated prices for places with no listed price (2 + 1) | 2026-12-10, dev and held-out | the validator (`ungrounded`), price comparison in the eval | comparison only: this is why Waypoint never lets the model state a price |
| F15 | A Wikivoyage district page failed with HTTP 429 (rate limit) during gathering (Denver→San Francisco) | 2026-12-10, held-out | recorded as a missing part; the plan used the other districts | open: fewer places for that city on that run |

