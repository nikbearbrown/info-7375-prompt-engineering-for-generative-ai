# The tool evidence matrix (brief Step 2.1, Chapter 11)

Every claim the agent makes about a posting that Siddi would rely on, and the check behind it. Each check is code in [js4/checks.py](js4/checks.py) or [js4/liveness.py](js4/liveness.py). None of them asks a model.

| Claim | Produced by | Check that supports it | Failure the check catches | Why it fails differently from what produced the claim |
|---|---|---|---|---|
| **Still live** (a new posting) | Code: the posting is on today's board list (S2) | A **per-posting lookup at the source** (S4): Greenhouse `GET …/jobs/{id}`; SmartRecruiters `GET …/postings/{id}` and its `active` flag. Live only if list **and** lookup agree (Siddi's rule). | A list that still shows a filled job, or a lookup that still serves a removed one | A different endpoint and response, made at a different moment. **Not fully independent:** the same company's applicant-tracking system answers both. Ashby (Notion) has no per-posting endpoint, so every Notion posting stays `unknown`. |
| **Still live** (a remembered posting) | Memory: "listed" on Nov 26 | The same lookup, today, plus today's complete board list | **Fresh is not true:** memory says listed, the job is gone | The claim comes from a stored copy of a past list; the check asks the source now |
| **New** | Code: the S3 diff (set difference against memory) | A **recount** from the raw board-list response saved by S2, and the **frozen** memory version the diff read (`state/versions/memory/v{N}.json`) | A diff bug, a diff against the wrong memory version, or a posting reported as new twice | It reads the raw bytes and the frozen file, not `diff.json` and not the live memory file. It is a second implementation of the same set operation, so a shared misunderstanding of "new" would pass both. |
| **Location** | **Claude** (`extract_v1`), reading only the posting **text** | **Lookup** against the source's structured location fields (Greenhouse `location.name`; Ashby `location` and `secondaryLocations`; SmartRecruiters `location`) | Claude inventing or misreading a place, or the text and the structured field disagreeing | A model's reading cannot check itself; the structured field was written by the employer separately from the prose. The field can be a placeholder ("LOCATION", "N/A"), and then the check fails for the field's reason, not Claude's. |
| **Remote / hybrid / onsite** | **Claude** (`extract_v1`) | Lookup against structured fields: Ashby `isRemote` / `workplaceType`, SmartRecruiters `location.remote`, "remote" in a Greenhouse location name | A model calling a job remote because the text says "distributed team" | Same as location. Greenhouse has no remote field, so the check only sees "remote" in the location name. |
| **Sponsorship / work authorization** | **Claude** (`extract_v1`), with a quote | **Exact lookup:** the quote is in the posting text verbatim **and** contains a sponsorship or authorization word. For "not stated": none of those words appear anywhere in the text. | An invented or paraphrased statement; "not stated" when the text does mention authorization | Exact string matching cannot paraphrase. **Its limit:** it confirms the words are there, not what they mean. "We are unable to sponsor" and "we sponsor" both contain "sponsor", so the claim's *value* (offers / does not offer) is still the model's reading. |
| **Pay** | **Claude** (`extract_v1`), with a quote | **Exact lookup:** the quote is in the text verbatim, and every claimed number appears in it. For "not stated": no money amounts anywhere in the text. | A wrong number ("$190,000" when the text says "$150,000"), or pay claimed for a posting that states none | It parses numbers out of the employer's own sentence. It does not check currency or period. |
| **Every number in the report summary** | Code: the report builder, from the diff, notes and liveness records | A **recount** from the raw list responses, the frozen memory version, `notes.json` and `liveness.jsonl` | **The planted error:** the summary says 99 new postings while the trace supports a different number | A second code path from the raw files; the planted copy changes one number on purpose |

## The checks that ran

Run `2026-12-07T01-38-45Z`. Every row is in [evidence/CHECK-RESULTS.md](evidence/CHECK-RESULTS.md), generated from the run's files by `tools/matrix_results.py`. In total: **24 claim checks** (15 pass, 6 FAIL, 3 not applicable), **9 summary-number checks** (all pass), and **9 planted-error checks** (one FAIL, the planted one).

| Check | Ran on | Result |
|---|---|---|
| **Live (source lookup)** | the 2 new postings the rules kept; memory's 12-posting Nov 26 shortlist | The 2 new postings: **live** (list + HTTP 200). Memory's 12: 6 live, **3 gone (404): memory's claim FAILED**, 3 Notion **unknown: FAILED**, because a "live" claim needs a lookup and Ashby has none. |
| **New (recount)** | the 2 new postings | both pass: in today's raw list and absent from frozen memory v1 |
| **Location (structured field)** | Claude's extraction for the 2 postings | 8346831 "New York, NY" = field `New York, NY`: pass. 8430938: text states none, so not applicable. |
| **Remote (structured fields)** | Claude's extraction | 8346831 "hybrid": **not applicable**, because Greenhouse has no structured remote field. This is a real hole: the claim cannot be checked against the source. |
| **Sponsorship (exact lookup)** | Claude's extraction for the 2 postings; the planted posting | The 2 postings: "not stated", and the text has no sponsorship words: pass. The planted posting: "does not offer", and its quote is verbatim in the text and contains "sponsor" and "right to work": pass ([evidence/injection/…/checks.json](evidence/injection/)). |
| **Pay (exact lookup)** | Claude's extraction for the 2 postings | both "not stated", and the text has no money amounts: pass. The quote mode (numbers inside a verbatim quote) ran only in the tests. |
| **Summary vs recount** | every number in the report | 9 of 9 equal |
| **Planted error** ("42 in the trace, 99 in the claim") | the same summary with `new_postings` changed to **99** | **caught**: `summary.new_postings` FAIL, summary says 99, recount says 79. Had it not been caught, the run would have stopped before writing memory (S8). |

**The 6 FAILs are the checks working, not the agent breaking.**
- All 6 are memory's own claim, "this posting is live", inherited from the Nov 26 list.
- 3 are refuted by the source (404).
- 3 cannot be confirmed, because Ashby offers no per-posting lookup and Siddi's rule needs one.

**What the checks do not cover:** the checks above confirm that words and numbers exist in the source. They do not decide what the words mean. "Unable to sponsor" and "we sponsor" both contain "sponsor", so the *value* of a sponsorship claim is still the model's reading. The quote check only rules out invented or paraphrased quotes.
