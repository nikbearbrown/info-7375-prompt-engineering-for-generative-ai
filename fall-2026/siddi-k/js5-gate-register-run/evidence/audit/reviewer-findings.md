# Reviewer findings (verbatim)

- Reviewer: a fresh Claude Code CLI session (model `claude-opus-5-5`), not this conversation; run by Claude at Siddi's step 3 of the audit.
- When: 2026-12-13 09:57:55 to 10:01:46 ET; 47 turns; reported cost $1.74.
- What it saw: an export of commit 3c15276f (`git archive` of `fall-2026/siddi-k/`) plus the JS5 brief, with
  `packet/audit-note.md` replaced by a stub so it could not see Siddi's predictions. Read-only tools (Read, Grep, Glob).
- It did not open the audit note: every tool call is listed in `reviewer-tool-calls.txt` (46 calls); none names it.
- Prompt: `reviewer-prompt.md`. Raw stream: `reviewer-stream.jsonl`.
- Siddi's predictions were committed before it ran (a05d7e58, 09:52 ET). Siddi judges each finding in `packet/audit-note.md`.

---

I found 11 problems, ranked most serious first. The top four are gaps between what the documents say the gate does and what the code actually enforces. I checked each one by opening the files. I did not run any code, and I did not read `packet/audit-note.md`.

---

### 1. The gate never checks whether a posting is still live, so "becomes unavailable" is not enforced
- **Files:** `APPROVAL.md:31` says an approval stops counting "if any posting changes or becomes unavailable". `js5/gate.py:133-166` and the release step in `js5/__main__.py:148-165` only recompute the fingerprint from the saved file. Nothing looks up liveness again before release. The proposal's own `expires_at` (`gate.py:103`) is never read. The 24 hours run from the approval time, not from `liveness_checked_at`.
- **Why it matters:** The controlled failure was triggered by editing a JSON copy by hand. The failure it stands for is different: Radar actually closing on Greenhouse after approval. That would still be released, because the file does not change. For example, the 12:54Z re-release used liveness checked at 11:30:44Z. The fingerprint ties the approval to the agent's saved record, not to the boards themselves. Any claim that the gate stops a posting that has since closed goes beyond what the code does.
- **Confidence:** High.

### 2. A deferred posting has no way back in, and the report misstates the attention budget
- **Files:** The `config/gate.json:2` comment says a split verdict "enters a shortlist only after Siddi records a decision on it". `REGISTER.md:68` says Siddi "will examine both verdicts". But `decide` (`__main__.py:89-139`) records one decision for the whole proposal's fingerprint. No command records a decision on a single posting, and nothing moves a deferred item into a shortlist. `evidence/evalset/siddi-set-2026-12-13/REPORT.md:25-26` says SYN-04 "would use attention budget". In fact `build_proposal` applies the budget only to proposed items (`gate.py:94-100`), so deferred items never count against it.
- **Why it matters:** "Not yet" is a dead end in practice. The 9 deferred items in the real run (5 split verdicts, 4 Notion postings) have no recorded review. Escalation is the same: it is a label in `classify` and nothing routes it to anyone. Escalate also never fired on any real or evaluation-set data (`counts` shows 0). Only a regex unit test covers it.
- **Confidence:** High.

### 3. "Siddi only, in Siddi's own terminal" is not enforced or recorded
- **Files:** `packet/action-surface-map.md:11` lists `AGENT_IDENTITIES` and `config/gate.json` under "Where it is enforced". `README.md:10-11` says "Siddi ran every `decide` command in Siddi's own terminal". In the code, `--by` is free text (`__main__.py:92`), and the check is a string comparison against `["Siddi Kommuri"]` (`gate.py:146`). The records in `approvals.jsonl` hold no user, host or terminal information.
- **Why it matters:** Any process with a shell, including Claude Code, can run `decide --by "Siddi Kommuri"` and pass. The only record that Siddi ran it is the statement that Siddi pasted terminal output into the chat (`evidence/review/...-siddi-review.md:54-56`). The documents present a string match as enforcement. The terminal claim may well be true, but it should be described as Siddi's statement, not as something the records show.
- **Confidence:** High for the code; medium as an honesty issue.

### 4. The "boards in scope changed" condition is advertised but never switched on
- **Files:** `packet/gates.md:7-8` lists "same boards" among the conditions for an approval to count. `gate.py:161` only checks boards when `boards_in_scope` is passed in. The only real caller, `__main__.py:148`, never passes it, so the check never runs.
- **Why it matters:** `APPROVAL.md:31` makes a change in board scope end the approval. That rule exists only in a unit test (`test_gate.py:84`), never on the command line that was actually used.
- **Confidence:** High.

### 5. The code in the folder is not the code that produced the run's records
- **Files:** `js4/run.py:391`, `js5/proposal.py:36` and `js5/evalset.py:34` all load `config/filter.v1.2.json`. But the supervised run and the first evaluation-set pass used v1.1: `evidence/filter-v1.2/impact.txt:35-36` says the run "ran on v1.1", and `REPORT.md:4` says "rules filter v1.1". `packet/artifact.md:13` describes "the agent that produced it" as including "filter v1.2".
- **Why it matters:** The README's exact commands will not reproduce the released shortlist or the first evaluation-set results. The artifact page also names the wrong filter version for the output it describes. The README "What ran" table does not mention the switch either.
- **Confidence:** High.

### 6. The evidence for Siddi's review before approving is thinner than the packet suggests
- **Files:**
  - At 07:46 Siddi wrote, "I still need to check the remaining rows myself" (`siddi-review.md:19`). One minute later came eight "Yes" answers (`:37-44`).
  - The eight rows are title, liveness, rules verdict and Claude verdict for each posting (`:34`). Location and work-authorization wording were not among them.
  - The "Matches? (Siddi)" column in `2026-12-13T11-29-30Z-sheet.md:8-15` is empty. Yet `packet/evidence.md:33` cites the sheet as Siddi's field check, with `expects: Matches? (Siddi)`, which matches only the empty column header.
  - The 07:46 answer ends with "a citation-style line" (`siddi-review.md:13-14`), a sign that it was pasted from another AI assistant.
  - The approval note's reasoning about "the location difference" (`approvals.jsonl` line 1) rests on that pasted, unverified three-city claim.
- **Why it matters:** The provenance notes are candid. But "Siddi checked 8 field rows and approved" (`README.md:51`) and "Siddi's field check of the shortlist" describe a one-minute comparison of two values Claude's tool put side by side. The approval's own reasoning rests on text from another AI.
- **Confidence:** Medium.

### 7. The removed claim C18 probably comes from a mix-up with another posting, and the records already show it
- **Files:** C18 says Radar is listed in "New York, Seattle and South San Francisco HQ" (`evidence/claims.json:193`). `runs/2026-12-13T11-29-30Z/js5/proposal.json:171-172` gives exactly that location string for a different posting in the same proposal: stripe:8194283, "PhD Data Scientist, Intern".
- **Why it matters:** `CLAIMS-GRAPH.md:52` leaves this "as an open question" and puts it down to cached pages. The likelier explanation (the other assistant or Siddi confused two Stripe postings) is right there in the saved records. That matters because Siddi's approval reasoning relied on this claim (finding 6).
- **Confidence:** Medium. The Stripe careers page could genuinely list three cities, but no saved record shows that.

### 8. The claims check tests weaker statements than the claims themselves
- **Files:** `evidence/claims.json`:
  - **C8** (`:84-89`) is checked by looking for the text "released 2 postings". That text also appears in the baseline console (`1-baseline-console.txt:7`), so it does not show that Radar was gone.
  - **C3 and C4** check only the counts (3 and 9), not "confirmed dead", the 4 Notion + 5 split breakdown, or the 86%.
  - **C5** checks `liveness == "live"`, not "list and lookup agreeing".
  - **C17** (`:181-187`) checks only that the `ALLOWED_HOSTS` constant exists. It does not show that "every network request" goes through it.
- **Why it matters:** C17 is false as worded. Every Claude judgment goes through the Claude CLI to Anthropic, outside the allow-list, as `REGISTER.md:47` itself says. Also, `js5/claims.py:42` labels missing text "CONTRADICTED" instead of "UNSUPPORTED". Because Claude wrote both the claims and their checks, "18 claims supported" mostly confirms that each check matches its own wording.
- **Confidence:** High for C8 and C17; medium for the rest.

### 9. The evaluation set can't embarrass the agent much, and the skip rate is inflated by deferrals
- **Files:** `config/evalset.json` has five items, all of which should be skipped. None should be kept, and none tests work authorization. `REPORT.md:16-18` counts deferrals as skips, both for the evaluation set (SYN-04) and for the run's "12 of 14 (86%)", where 9 of the 12 are deferrals.
- **Why it matters:** "0 fooled" (C13) holds only because a posting deferred to Siddi's review counts as skipped. Siddi's own reading (`REPORT.md:59`) says SYN-04 should have been refused. With no posting that should be kept, a filter that rejects everything would also score 5 of 5. Siddi notes this at `:48`, but C12 and C13 are presented in `packet/evidence.md` without the caveat.
- **Confidence:** Medium.

### 10. The data-boundary page contradicts the register on personal data
- **Files:** `packet/data-boundary.md:12-13` says "anything personal is kept in an ignored folder that is never committed". `REGISTER.md:36` classifies approval records as personal, and they are committed under `evidence/approvals/`. The register's retention and deletion answers ("retain for the course audit period", "deleted after the assignment's retention period", `REGISTER.md:14-22`) give no period and no method. Raw board responses are committed under `data/collections/` and `runs/`, even though §4 says postings may name recruiters.
- **Why it matters:** The brief asks how long each source is kept and how it is deleted. The packet page makes a promise the folder does not keep.
- **Confidence:** Medium. I could not open the `.gz` files to confirm whether any names are present.

### 11. Smaller documentation errors
- `tests/test_fingerprint_check.py:104` calls the records from "12:48Z and 13:54Z" "the two real records". The 13:54Z record is the seeded approval.
- The `js5/links.py:6` docstring says it writes `packet/LINKS.md`. It actually writes `evidence/LINKS.md` (`:50`).
- `README.md` "What ran" never says when `check/fingerprint_check.py` was written. That matters for showing the independent check existed before the trigger at 07:50 (it was already used in the 07:48 baseline).
- **Confidence:** High; low impact.
