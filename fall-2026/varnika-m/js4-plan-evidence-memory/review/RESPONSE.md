# Response to the first review (2026-12-06)

**The review:** [review-claude-2026-12-06.md](review-claude-2026-12-06.md). It is the `result` field of [review-raw.json](review-raw.json), unedited.
**The reviewer:** a fresh `claude -p` session (`claude-opus-5-5`; the usage record also lists `claude-haiku-4-5-20251001`), started 2026-12-06 22:23:27 UTC, with no tools, no settings and an empty folder. It ran 76 s and cost $0.21. Its input was [review-prompt.txt](review-prompt.txt): the assignment's plan requirements plus draft v1 ([PLAN-draft-v1.md](PLAN-draft-v1.md), SHA-256 `1263f0ba…`).

## Who verified what

- **Claude Code** checked the criticisms that make factual claims, against the data and the code:
  - **#3:** JS2's trace hashes the decompressed body: `../../js2-loop-tools-diff/agent/loop.py`, line 247, `raw_sha256=hashlib.sha256(response.body)`.
  - **#8:** the Nov 10 Anthropic body has **2,855** occurrences of `"id":` for **677** jobs. The Lever body has 304 postings, 304 unique ids, and **0** duplicated ids, so the duplicate case is possible but does not occur in this data.
  - **#1:** the JSON-escape example (`–`, `\/`) does **not** occur in the Greenhouse body. But the decoded Greenhouse `content` is HTML-escaped (`&lt;div class=&quot;content-intro&quot;…`), so a quote taken from readable text is still not a substring of the decoded value, and the criticism's conclusion holds for that reason.
  - The others (#2, #4, #5, #6, #7, #9, #10) are about the plan's own text, and Claude Code checked them against draft v1.
- **I (Varnika)** read every criticism with Claude Code's check next to it, and **accepted all 10** on 2026-12-06. Whether I re-ran the #8 count myself is recorded in FRICTIONAL.md.

## Each criticism and how PLAN.md v2 addresses it

| # | Criticism (short) | Decision | Where v2 addresses it |
|---|---|---|---|
| 1 | "Verbatim quote" cannot support absence claims (new, not stated), and raw bytes differ from readable text | accepted | Section 2 defines *decoded* and *posting text*. Section 5 gives each claim kind its own evidence form: absence uses the full id set or field list, with its size and body hash. |
| 2 | The S4 count identity breaks on the boards section 5 says to handle (empty or 404); some failed edges have no action | accepted, and **recorded as the counterexample that changed the plan** (P6) | Section 2 defines "usable board". The S4 identity applies only to boards usable on both days, and excluded boards are listed with a reason. Section 8 has one row per edge. PLAN.md section 10 (section 9 in v2) tells the Linear story. |
| 3 | SHA-256 defined two ways (decompressed vs the `.gz` file) | accepted | Section 2: one rule, the hash of the decompressed body, as in JS2 |
| 4 | Seconds budget scope undefined; no path for an exhausted Claude budget; Claude budget unconfirmed | accepted | P5 (mine): 60 calls and 15 minutes for S9; 120 s is for S2 only. Section 7 says what each budget covers, and that rejected replies are not re-asked. Section 8 has the "Claude budget used up" row. |
| 5 | No step hands the shortlist and the posting text to the workers | accepted | S6 outputs `shortlist.json` with a text hash. The new edges S3 → S8 and S3 → S9 have a hash condition (section 8). |
| 6 | The stale-write retry is incoherent: it may resend unchanged or lose the other writer's facts; the version edge is ambiguous | accepted | Section 6: re-read, merge by stated rules, write once; stale twice means stop. The S5 edge is "the version last read + 1". |
| 7 | The "live" check is not independent and could be fooled by substring matches | accepted | Section 5 marks "live" and "gone" as **consistency** checks, matched by exact equality on decoded ids. The matrix says which checks are independent and of what. |
| 8 | An "independent count" by text search over-counts; duplicate ids unhandled | accepted | Section 2: the posting count is the decoded top-level list length, computed by the checker, not the parser; counts are of unique ids, and duplicates are reported separately |
| 9 | The notes edge does not test coverage; the notes writer is unspecified; "deterministic" is wrong for Claude | accepted | Section 8: every shortlisted id has a Worker A note and a Worker B note or status. Section 6: the same versioned writer for notes. Section 4: "fixed order; content reproducible only from the saved replies". |
| 10 | Some summary numbers cannot be recomputed; the planted error is undefined | accepted | S11 is separate code, with every source as input. Section 5 names the planted errors X7 (summary +57) and X7b (pay +$10,000) and their expected results. Section 8 says a planted error that is not caught stops the run. |
