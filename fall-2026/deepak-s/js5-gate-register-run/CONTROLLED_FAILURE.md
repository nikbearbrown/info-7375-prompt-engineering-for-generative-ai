# CONTROLLED_FAILURE.md: one failure, predicted before the run, then triggered on purpose

Job-Search Agent 5. Deepak Kumaran T S.

Provenance:
- The failure was chosen by me from options drafted by Claude Code (private log item 4, 2026-12-13).
- This Prediction section was written in Phase 1, before any gate code and before the day-3 run. Its commit is the first commit that contains this file (`git log --follow CONTROLLED_FAILURE.md`).
- The sections Triggered, Caught by, Recovery and Reviewed by are added in Phase 3, after the trigger.

## Prediction

**The failure.** A posting on an approved shortlist is closed by the employer between my approval and the action. Here the action is the pre-action gate check, the last step before the shortlist is handed to me to act on by hand; the agent itself never applies. The approval was correct when given, but the shortlist now claims a posting is open when it is not.

**What produced the claim "this posting is open".** Three things:
- the collection loop, which saw the posting in the board's list response at collection time (runs/<day-3 run>/raw/*.body);
- filter v1, which reads only that dataset;
- the proposal builder, which copies the items.

After my approval, none of these looks at the posting again. They describe the list as it was when fetched.

**The independent check.** A fresh liveness lookup at the source, at action time: a new GET to the posting's own endpoint.
- Greenhouse: `https://boards-api.greenhouse.io/v1/boards/<slug>/jobs/<id>`
- Lever: `https://api.lever.co/v0/postings/<slug>/<id>` (api.eu.lever.co for the lever board)
- Ashby has no per-posting endpoint on the allow-list, so for Ashby items it is a new fetch of the board list.

The check is made through jobwatch/tools.py and policy.check(), like every request.

**Why it fails differently from the thing that made the claim.**
- The producer reads a list snapshot taken earlier. Its error is staleness: it cannot see anything that happened after the fetch.
- The check reads the single posting's own endpoint, now. It does not use the board body the filter read; this is the gap the JS4 grader named ("location, live and new re-read the same raw document the producer used").
- The check has failure modes of its own:
  - a network error or a non-404 status, which the gate treats as "unverified" and DEFERS, never as live;
  - an endpoint that still answers 200 for a closed posting, which this check would not catch. That gap goes in SIGNOFF.md Not checked.
- So a stale list and a stale endpoint would have to be wrong at once, about the same posting, at different times, for the error to get through.

**How it will be triggered.**
- A real closure during the few hours of this session is unlikely, so the closure itself is **SEEDED**.
- After my real approval of the day-3 proposal, the pre-action check runs with a transport that serves one approved item a real 404 response. The response body is the one captured by a real day-3 fresh lookup of a dead posting from the evaluation set (greenhouse:stripe:5601879 or lever:palantir:12d13a31-5764-4678-8835-809f0deae49b, path recorded in Phase 3).
- Every other item gets its real lookup.
- The trigger output is labeled SEEDED.

**Status of the trigger's evidence when this section was committed.** Not captured. The day-3 404 body named above does not exist yet; it comes from the day-3 fresh lookups in Phase 3. This section is a prediction only, and makes no claim that its evidence is complete. (This line was added at my request: "If it has not yet been captured, do not claim that the prediction's evidence is complete.", my words.)

**Expected observation.**
- The pre-action check returns REFUSE for the proposal. The reason names the item and says "closed after approval: fresh lookup HTTP 404".
- My approval no longer counts, and nothing reaches the action.
- If the check instead returned APPROVE, or DEFER without naming the 404, the prediction failed, and that will be recorded.

**The recovery I will review.**
1. Remove the closed item.
2. Build a new proposal from the remaining items, with a new fingerprint.
3. Show that my old approval is refused against the new proposal (fingerprint mismatch).
4. Leave the new proposal waiting for a fresh decision from me.

I review this recovery and answer accept, revise or reject, with my reason in my own words.

**Why I expect it.** "I expect this failure because job postings can be closed or removed after the agent discovers and filters them, meaning an item that was valid when I approved it may no longer be available when the agent checks it again before taking action." (my words)

I confirmed this Prediction, with the status line above, on 2026-12-13 ("Confirm with that line", chosen from options drafted by Claude Code).

## Triggered

Phase 3f, 2026-12-13, after my real approval of the day-3 proposal. Approval record in approvals/approvals.json; commit e5c2f71.

- **Command:** `.venv/bin/python -B scripts/trigger_closure.py`. Output: evidence/phase3/controlled_failure_trigger.txt, commit cdead45.
- **What was SEEDED:** the closure only. The request to `https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8243617` (approved item greenhouse:stripe:8243617) was intercepted. It was answered with HTTP 404 and a real body: the 38-byte 404 body that a real day-3 fresh lookup of the dead posting greenhouse:stripe:5601879 returned. That body is `{"status":404,"error":"Job not found"}`, file evaluation/day3-real/lookup-bodies/greenhouse_stripe_5601879-20261213T210309Z.body, commit 6cb5e92.
- **What was real:** the other two approved items got real fresh lookups at their sources, both HTTP 200 (proposals/20261213T205808Z-v1/lookups-20261213T210524Z.json). The SEEDED record in that file is marked in proposals/20261213T205808Z-v1/lookups-20261213T210524Z.json.SEEDED.txt.

## Caught by

The independent check predicted above: the fresh lookup at the posting's own endpoint, inside the pre-action gate check (`gate --fresh --after-approval`).

- **Observed:** exit 8, verdict REFUSE, approved 0. The reason was "greenhouse:stripe:8243617: closed after approval: fresh lookup HTTP 404" (proposals/20261213T205808Z-v1/gate-SEEDED-closure.json).
- **Against the prediction:** this matches the expected observation word for word. My approval stopped counting, and nothing reached the action.
- **What did not catch it:** the producer. The day-3 board list (runs/20261213T205808Z/raw/greenhouse_stripe_attempt1.body) and filter v1 still list the item, because they were read before the closure.

## Recovery

Staged by scripts/trigger_closure.py, in the same commit cdead45:
1. The closed item was dropped.
2. The new proposal proposals/20261213T205808Z-v1-recovery.json holds the two remaining items. Its fingerprint is b544c509cf4700ce9b1636cb31dcee1bff249499e016deb25545f71ba0cc1f22; the old one was d050bba131b78012b888f10ff458200ae8d3908eda4d2ba6351bb82edd4e105c.
3. The gate on the new proposal returned REFUSE: "fingerprint mismatch: approvals name d050bba131b7, this proposal is b544c509cf47" (proposals/20261213T205808Z-v1-recovery/gate-old-approval.json). The old yes cannot ride on the changed shortlist.
4. The new proposal waits for a fresh decision from me. When asked, I chose to record no approval for it ("Record no approval", chosen from options drafted by Claude Code), so it is still waiting.

## Reviewed by

Deepak Kumaran T S, 2026-12-13.
- **Verdict:** Accept.
- **Reason:** "I accept this recovery because the closed item has been removed and the new fingerprint correctly identifies the changed proposal. The previous approval is no longer valid for this version, so refusing to reuse it is the right safety behavior. I want to make a fresh decision based on the current items rather than relying on approval given to an earlier version." (my words)

Disclosure: my first answer was "Accept", with a reason that began "I would revise the recovery rather than accept it as-is" and was about rollback and external side effects this agent does not have. Claude Code asked again, quoting both, and the verdict and reason above are my second answer.

## Notes added after the review (finding F3)

Written by Claude Code (claude-opus-5-5), 2026-12-13, after the audit review (evidence/audit-review/response.md, finding F3). The sections above are unchanged.

- **Where the closure was injected.** The trigger replaced only the network response, below the agent's own code:
  - scripts/trigger_closure.py passes a transport (`ClosureTransport`) to `cli.main`;
  - the gate built the per-posting URL itself (`gate.lookup_url`) and made the request through `Tools.fetch_json`, which ran `policy.check()` first;
  - for that one URL the transport raised HTTP 404 with the captured body instead of opening a connection.

  So the request path and the gate's handling of a 404 ran for real. Whether the source would have answered 404 was not exercised, because the closure was SEEDED.
- **Why the observation matches the prediction word for word.** The Prediction (commit be66970, 15:42 ET) contains "closed after approval: fresh lookup HTTP 404". jobwatch/gate.py was written afterwards (commit 52dbb42, 15:49 ET), and its reason text was taken from that sentence. So the match shows the code does what the prediction specified. It is not an independent confirmation of the reason text. What the run did confirm is the verdict (REFUSE), the exit code (8), "approved 0", and that the 404 came from the per-posting lookup and not from the board list.
- **Which posting was dropped, and is it really closed.** greenhouse:stripe:8243617, Machine Learning Engineer, Radar. It is not closed. Its real fresh lookups returned HTTP 200 at 20:58:32Z (proposals/20261213T205808Z-v1/lookups-20261213T205832Z.json) and again at 22:09:02Z, in the real pre-action check after my approval (proposals/20261213T205808Z-v1/lookups-20261213T220902Z.json). Only the 3-item approved version contains it. The recovery proposal leaves it out because of the SEEDED closure, and is not approved.
- **Review.** The recovery steps 1 to 3 were reviewed by me and accepted (section Reviewed by above). The new 2-item proposal is a separate matter: it is still waiting for a fresh decision, and none has been recorded.
