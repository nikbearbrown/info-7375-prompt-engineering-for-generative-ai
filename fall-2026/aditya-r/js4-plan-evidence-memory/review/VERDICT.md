# Verdict on the first review — Aditya Raj

**Status: decided by Aditya on 2026-12-06.** Claude Code transcribed his message into this file, at his request. The decisions and their wording are his. Claude only arranged them into the table and added the clearly marked notes on what was changed in the plan.

PLAN edges E1 and E9 required this file before any implementation or network request. History is kept: v1 is at `f5a8711d` and in `PLAN.v1.md`; the proposal in `PLAN.v2-PROPOSED.md`; the adopted plan in `../PLAN.md` (v2).

## Aditya's personal check (what it establishes, and nothing more)

**Ran:** the read-only command in `REVIEW_2026-12-06_claude.md` §5, from `js4-plan-evidence-memory/`, in his own terminal (screenshot kept locally).

**His output:**
```text
Oct30 meta.total 902 jobs 902 | Nov10 meta.total 920 jobs 920
6866549002 in Oct30: False | Nov10 first_published 2023-09-01T07:35:12-04:00 updated_at 2026-11-02T11:31:42-05:00 | Software Engineer - New Grad (2027 Start) - Amsterdam
6886281002 in Oct30: False | Nov10 first_published 2023-09-01T07:36:46-04:00 updated_at 2026-11-02T11:31:34-05:00 | Software Engineer - New Grad (2027 Start) - Berlin
8133691002 in Oct30: False | Nov10 first_published 2025-08-29T17:19:05-04:00 updated_at 2026-11-02T11:31:38-05:00 | Software Engineer - New Grad (2027 Start) - Aarhus
```

**Attributed to Aditya:**
- both Databricks captures' `meta.total` equals their job counts (902 and 920);
- the three ids above are absent from the Oct 30 capture and present on Nov 10, with exactly those `first_published` / `updated_at` values.

**Not attributed to Aditya:** the claim that 15 of the 93 ids new on Nov 10 have this pattern. That remains Claude's analysis (`REVIEW_2026-12-06_claude.md` §3), until an exhaustive check is run (PLAN §11 adds one).

**Prediction vs output:** they matched. There was no discrepancy to reconcile.

## Decisions

| Item | Decision | Aditya's words (transcribed) | How the plan changed (Claude's note) |
|---|---|---|---|
| Δ1 | **Modify** | "I accept dated, sourced, reversible observations and saving and hashing the bodies R5 cites. Use precise event names. An ID absent on Oct 30 and present on Nov 10 is first observed by this watch on Nov 10 if we have no earlier positive observation. Reserve 'relisted' for an evidenced present → absent → present sequence, and define it in terms of board observations. A historical first_published value does not establish that the watch saw the job earlier. Keep a verified per-job 404/410 as a timestamped observation about that endpoint. The two board snapshots do not establish that the individual endpoint returned 404 or that the employer closed and reopened the role. Reflect this distinction in the plan, digest, memory transitions, and tests." | PLAN §6 event vocabulary: `first_observed_by_watch`, `absent_from_verified_complete_board`, `not_observed_in_response`, `relisted_on_board` (present → verified-complete absent → present), `endpoint_status`. Tests T-E1…T-E6 and mutants M3, M8, M9. |
| Δ2 | **Accept with qualification** | "The first Notion/Ashby capture can establish positive membership for an ID it contains. Where completeness cannot be verified, qualify negative claims as 'not observed in this response.' Show what this means for Priya's S50 example, including the conflicting remote/hybrid/onsite evidence and the absence of a work-authorization statement." | E10; §1 S50; digest wording; the S50 trace in the README. |
| Two dates (D2) | Seeded replay | "Use seeded replay for the two-date requirement. Prefer the verified Oct 30 and Nov 10 Databricks captures for a comparable same-board diff. Report original observation times and the actual JS4 replay time separately. A live observation today, if obtained within the approved plan, gets its own label. I'll use live Canvas for the submission deadline." | R1/R9; every version records `observed_utc` (original) and `replayed_utc` / `run_utc` (JS4) separately; a live run is labeled LIVE. |
| Digest (D3) | Deterministic | "Use a deterministic digest for the scored demonstration. Generate the clean digest via the normal agent entry point and verify it. Create a labeled test copy with exactly one consequential fact changed. Pass it through the same verifier against the untouched source. Save both verdicts, the raw field or quote, and the effect of failure on the downstream report. The verifier must inspect the underlying evidence independently of the digest generator." | R7; K8. The verifier does not import the generator's modules (a test enforces this). |
| Network boundary and budgets (§6) | **Approved as written** | "I approve the network boundary and numerical budgets in §6 as written. For this assignment, use the fixed-template digest with zero Claude digest calls." | Budget row "Claude digest calls" = **0**. Every other number unchanged. |
| PREMORTEM P1–P3 | Claude's draft, attribution kept; Aditya adopts P1 | "Claude drafted PREMORTEM P1–P3. Keep that attribution. My pre-run prediction: I'm adopting P1 because both watchers can read the same version of memory before either one writes. If Greenhouse saves first, I expect the Ashby watcher's first write to be rejected because it's working from an older version. I'll check the final state after Ashby retries to see whether it contains both watchers' updates." | Added under *Aditya's changes* in PREMORTEM.md. The predictions are not edited. |
| Which check counts as independent (D5) | stays with Aditya | — | Left for his sign-off. |

---

## Final review: Aditya Raj, 2026-12-06 (after the runs)

Transcribed by Claude Code from Aditya's message. The decisions and the quoted words are his.

| Item | Decision | Aditya's words (transcribed) |
|---|---|---|
| Amendment A1 (PLAN §12) | **Accept**, recorded as a review **after** the amendment was applied. The failed first E8 check is kept | "The first run used a November 10 posting as its example of a currently listed job. Its endpoint returned 404 on December 6. I agree with selecting the calibration ID from the latest live board capture." |
| F124 (`8760167002`, citizenship/clearance) | **Leave as a documented generator miss**; keep the human-review flag visible alongside the overall PASS | "I'm not treating 'no statement found by this scan' as evidence about the employer's actual requirements." |
| Independent checks (D5) | **K6 (workplace) and K8 (pay), within a specific scope** | "I count them as independent checks on the digest's reading of the source. K6 goes back to the raw workplace fields and posting text. K8 checks the quoted salary range against the source, and I saw it catch the altered upper bound. Both checks still depend on the employer's posting, and Claude wrote both code paths. Neither establishes whether Priya can work from Boston." |
| Personal checks | done | "I ran scripts/personal_checks.sh, compared F035 and F037 with the raw-check output, ran the verifier on both digests, and inspected the last-writer-wins control. The clean digest had 158 facts, zero failures, and three human-review flags. The planted digest failed on F037. In the forced worker run, Ashby's stale write was rejected, v2's hash stayed the same, and the retry preserved both workers' observations in v3. The control lost the Greenhouse update. Claude wrote the scripts; I ran them and compared the results myself." |
| Sign-off | **Signed** | "Signed, Aditya Raj, December 6, 2026." |

**Documentation correction found before packaging.** ChatGPT, consulted by Aditya, noticed that `evidence/planted/PLANTED.md` named the Nov 10 Notion capture as the source the verifier read, while F037 cites the Dec 6 live capture.
- **What the verifier actually opens:** the file the fact line cites, `raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz`.
- **The cause:** the paragraph's path was hard-coded in `js4/run.py`.
- **The fix:** the path is now parsed from the fact line with the verifier's own pattern.
- **After regenerating:** only that one line of `PLANTED.md` changed. Every digest, `digest_check.json` and `REPORT.md` is byte-identical, and `js4/verify.py` is unchanged. So no checked result changed, and the sign-off stands.
