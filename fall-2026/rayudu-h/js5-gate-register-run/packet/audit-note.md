# Audit note and Gap Account

## 1. Predictions, written before the review ran (Dec 16, 2026, about 12:30 PM EST, Claude Code)

What I expect a reviewer of the gate to find:

| # | Predicted finding | Already known? |
|---|---|---|
| A1 | Approvals can't be authenticated: anyone with write access can append a line to `approvals/approvals.jsonl` | yes, APPROVAL.md section 9 |
| A2 | The location parser has false friends: "Toronto, CA" reads as California, and a location field can contradict the text | yes, the eval set's F1 and F2 |
| A3 | Keyword-only matches reach the shortlist, because there is no relevance rule (D6) | yes, K-31 to K-33 and F4 |
| A4 | On Ashby, "live" means present in the listing; there is no per-job check | yes |
| A5 | The ranking favors Perplexity: all 10 proposed items are Perplexity or Notion, because Anthropic titles carry the seniority penalty | not written down yet |
| A6 | The E2 escalation pattern is broad: any "clearance" or "national security" escalates | not written down yet |

## 2. The review

**Correction to section 1's heading:** it says "about 12:30 PM". The predictions were committed at **12:21:06** (`3cd54e5`) and the review started at 12:21:19 (`review/claude-review-js5.json.started`). The time was my estimate, and it was wrong. The order holds.

**Reviewer:** a fresh `claude -p` session (`claude-sonnet-5-5`, Claude Code 2.1.330). It had no tools, no settings and no session persistence, and ran in an empty folder. Run Dec 16, 2026, 12:21 PM EST, for 26 seconds.
- The prompt is `review/js5-review-prompt.md`: APPROVAL.md, CONTROLLED-FAILURE.md, js5/gate.py, the eval report and the release verdicts.
- The raw reply is `review/claude-review-js5.json`.

**Predicted vs found:**
- A1 matched as F4, A2 as F2, A3 inside F2 and F5, A4 inside F1.
- **A5 (the ranking favors Perplexity) was not raised.**
- **A6 (E2 is broad) was raised inside F7.**
- The reviewer found **F3, F8 and F9**, which I didn't predict.

| Finding | What the reviewer said (short) | Claude's recommended verdict | Hemanth's verdict |
|---|---|---|---|
| F1 | Greenhouse liveness is "fetch didn't raise"; the "HTTP 200" label is inferred, not observed | **genuine, low.** A 4xx raises (the 404 was caught), but a 200 "job closed" page would pass, and the label overstates what was seen | agrees with Claude's verdict |
| F2 | location is a regex heuristic: "Toronto, CA"; the field can contradict the text | **genuine**, already known (A2; F1 and F2 got through) | agrees with Claude's verdict |
| F3 | the predicate picks the last record by file order; P7 compares timestamps as strings; "revoke" isn't in APPROVAL.md | **genuine, medium.** All of today's records share one UTC offset, so no wrong verdict today | agrees with Claude's verdict |
| F4 | the approval log is written by the agent's operator, so P1 and P4 only check what Claude Code wrote; P4 is overclaimed | **genuine.** The only evidence the yes is Hemanth's is the verbatim quote; P4 shows which fingerprint was *recorded*, not that Hemanth saw it | agrees with Claude's verdict |
| F5 | eval counts differ from APPROVAL.md (9→5, 18→17); the 85.7% headline is carried by the easy classes | **partly genuine.** The headline point is fair. 9→5 is explained in APPROVAL.md (overlaps counted under the factual class); 18→17 isn't (the one also dead moved to "dead") | agrees with Claude's verdict |
| F6 | the code was changed after the eval ran ("tuned against its own test"); G0 "defer" isn't in APPROVAL.md | **partly.** The doc divergence is genuine. The tuning claim is a false positive: the fix changed **no** eval outcome, since the v2 results come from the padded texts, and F1, F2 and F4 still got through | agrees with Claude's verdict |
| F7 | G3 misses "U.S. person" variants, export control, ITAR and "without sponsorship"; E2 fires on any "clearance" | **genuine.** Coverage of the authorization checks was never measured | agrees with Claude's verdict |
| F8 | a posting with no text in this run can pass G1 (listed via the job endpoint) with G3 and G4 "n/a", and its hash is an excerpt | **genuine: a real bug.** The SEEDED dead item took exactly this path. Today's real run had 0 such items (all 8 job-endpoint lookups were 404) | agrees with Claude's verdict |
| F9 | release doesn't re-check text at the employer; an unexplained changed proposal; the controlled failure isn't fully documented | **partly.** The text re-check is genuine. **The "unexplained changed proposal" is a false positive:** the 12:19 refusal was for `proposals-seeded/…`, labeled SEEDED, but my review prompt left the path out. The documentation was pending at review time | agrees with Claude's verdict |
| F10 | "ok lets do it" is weak acceptance; narrow keeps the old expiry | **mostly false positive.** Keeping the expiry is the rule (a narrow doesn't extend it), and the commits are in git. The weak-acceptance point is fair | agrees with Claude's verdict |

**Hemanth's judgment (Dec 16, 12:27 PM):** "agree". Hemanth accepted every recommended verdict above.

**What changed because of the review:** F1, F3, F7 and F8 were fixed in code, with a test for each. The F6 mismatch was fixed in APPROVAL.md. The fixes leave today's real proposal unchanged (same 10 items, same counts) and leave the eval results unchanged. F8 now also defers the SEEDED dead posting at G1, so it is caught **before** release as well as at release. F2, F4, F5, F9 and F10 are left as they are and listed under "Not checked" in the sign-off.

**Hemanth's own verdicts, asked again after the JS4 grade (Dec 16, about 1:22 PM), verbatim:**

> F2 real, F4 real, F8 real, F9 false alarm

| Finding | Hemanth's own verdict | What Hemanth had seen first |
|---|---|---|
| F2 location heuristic | **real** | their own H4 prediction: "Toronto, CA" got through until fixed; London written in the text still gets through |
| F4 approvals written by Claude | **real** | their own H2 trigger: a record naming Hemanth, written by Claude, was approved. Hemanth chose to leave it as a known limit |
| F8 no text, so no authorization checks | **real** | the SEEDED dead posting had taken that path; fixed with a test |
| F9 "unexplained changed proposal" | **false alarm** | it was the SEEDED copy in `proposals-seeded/`; the review prompt left out the folder name |

These match the verdicts Claude recommended. The difference is that Hemanth gave them after triggering H2 and H4 themselves.

## 3. The Gap Account: what a reviewer of this kind could never reach

The reviewer was a language model that read the documents and the code I pasted. It could never reach:
- **whether the postings are open now.** It saw the release record, not the employers' systems;
- **whether Hemanth read the 10 postings** before typing `approve`, or typed it at all. It saw a log line that Claude Code wrote;
- **whether the code shown is the code that ran.** It read `gate.py` as text and never executed it;
- **whether a real F-1 student would want this list**, or what Priya's DSO would say about a fellowship;
- **what is on Hemanth's machine**: the real résumé, the transcripts, and whether anything private slipped into a commit;
- **anything outside the prompt.** It didn't see FILTER.md, the JS4 code or the tests, so it couldn't check those claims. Its silence about them is not a pass.

