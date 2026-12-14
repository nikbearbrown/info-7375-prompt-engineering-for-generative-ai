# 9. Audit note

*Packet document 9 of 10. Previous: [artifact](artifact.md "says: The usable output"). Next: [transfer-reflection](transfer-reflection.md "says: Transfer reflection"). The structure and §1 are by Claude Code (2026-12-12). §2–§5 are **[Omkar]**'s.*

**The order is the point** (Chapter 15): predictions are written first; the review comes after them; each finding is then judged by a person. `python3 -m js5.review` refuses to run until §2 below has at least three filled prediction rows.

## 1. The author's predictions (Claude Code, written before any review of this packet)

Frozen: `evidence/AUDIT-PREDICTIONS-claude-frozen.md`, sha256 in [TIMELINE](../evidence/TIMELINE.md "says: Audit-note predictions (Claude Code) frozen").

| # | predicted finding | where | I expect it to be | because |
|---:|---|---|---|---|
| C-1 | "The evaluation set was chosen, labelled and run by the same author who built the gate, so 67.9% is not an independent measure" | `js5/evalset.py` (`REAL`, the CONSTRUCTED list), APPROVAL §9 | **genuine** | it is true. The 7 CONSTRUCTED items are mine, and the closed-text rule was written after seeing one of them fail |
| C-2 | "REGISTER labels postings public but never checked them for people's names" | REGISTER §1, "Checked by a person?" | **genuine, already acknowledged** | the register says so itself. The right response is to defend with the passage, not to revise |
| C-3 | "The controlled failure is not a real failure because it was planted" | CONTROLLED-FAILURE Part A | **false positive** | the assignment asks for a failure triggered on purpose. The plant is labelled, and the 404s it met were real |

## 2. [Omkar] My predictions, before running the review

*Fill in at least three rows, then run `python3 -m js5.review`. A prediction has to forbid something: "it will find weak integration" can be matched by anything.*

| # | I predict the reviewer will find… | where (file, section) | genuine or false positive? | why I think so |
|---:|---|---|---|---|
| O-1 | The reviewer will point out that `js5.gate` labels a posting `"gone"` on HTTP 404 (`lever:spotify:9899871a-…`) even when the employer's whole Lever board returned 0 postings that day after 110 earlier, conflating a board/feed wipeout with the role closing. | `CONTROLLED-FAILURE.md`, `REGISTER.md` §4 | Genuine | We saw this directly on 2026-12-12 with Spotify (`CONTROLLED-FAILURE.md` / `REGISTER.md` §4)—the code can't distinguish a closed posting from an empty board, so calling it `"gone"` instead of `"gone from Lever"` is a real reporting limit. |
| O-2 | The reviewer will point out that `R-closed-text` only checks `closed_text` captured at run time (`js5/gate.py:146`) rather than re-checking updated posting text at recheck (`js5/gate.py:164`), so a posting whose text changes to `"This position has been filled."` after capture gets `DEFERRED` instead of `REFUSED`. | `js5/gate.py:146`, `js5/gate.py:164` | Genuine | I hit this exact gap in `tests/omkar_scenarios.py` case S6—because nothing parses the updated body text at recheck, `A7` catches the hash change and defers instead of firing `R-closed-text`. |
| O-3 | The reviewer will note that `approve`/`decide` relies on typing back the fingerprint at a terminal (`APPROVAL.md` A8), which acts as a speed bump rather than real authentication and doesn't verify who actually typed it. | `APPROVAL.md` A8, `REGISTER.md` §3 | False positive (or intentional design trade-off) | `REGISTER.md` §3 explicitly documents A8 as a speed bump rather than authentication for a local CLI tool with no login or multi-user accounts, so treating it as a broken auth mechanism misses the stated scope. |

## 3. The review

*`python3 -m js5.review` makes one read-only Claude call, with no tools, on the packet, APPROVAL, REGISTER, CONTROLLED-FAILURE and CLAIMS. It saves the verbatim reply, the model, the date and the cost to `review/`. Paste the file name here:* [`review/REVIEW-2026-12-13T22-08-34Z.md`](../review/REVIEW-2026-12-13T22-08-34Z.md "says: Review of the packet") (run by Omkar at his terminal, 2026-12-13T22:08:34Z; 8 findings; $0.2051986)

## 4. [Omkar] Each finding, judged

*One row per finding. **Located** means you found the passage it is about. Responses: **revise** (a supported defect: change the file and say what changed), **defend** (the packet already covers it: cite the passage), or **acknowledge** (an unresolved limit). Accepting every finding is a failure, and so is rejecting every one.*

| # | finding (short) | located? where | genuine / false positive | my reasoning | response |
|---:|---|---|---|---|---|
| R-1 | Approved over known contradictions (`3+ years`, Toast) while `artifact.md` says clean `APPROVED`. | Yes — `CONTROLLED-FAILURE.md` Part D vs. `packet/artifact.md` | **Genuine** | I approved it as a reading list, not an application, but `APPROVAL.md` §4 only checks liveness contradictions and `artifact.md` leaves out the Toast and 3+ year caveats. | **revise** — add a note in `packet/artifact.md` that I approved it as a human reading list despite the Toast and 3+ year caveats. |
| R-2 | `"5 of 5 live"` relies on weaker board-list membership for Ashby (`ashby:linear`). | Yes — `packet/artifact.md`, `CLAIMS.md` K3 | **Genuine** | Ashby has no per-posting endpoint (`APPROVAL.md` A7), so list membership checks less than my Greenhouse and Lever lookups. | **defend / acknowledge** — point out that `artifact.md` already says `"(by board-list membership only)"`, and acknowledge the API limit. |
| R-3 | Strongest gate verdicts shown mostly on constructed data; `A6` and `E-owner-fact` never fired on real data. | Yes — `packet/gates.md`, `CLAIMS.md` K6, K7 | **Genuine** | My JS3 filter rejected the 4 real sponsorship/export postings first (`REGISTER.md` §5), so `E-owner-fact` only fired on constructed `9000000003`. | **acknowledge** — accept this as a coverage limit of my 7-employer sample. |
| R-4 | Eval set is non-independent (built by author/Claude), and `99.4%` measures the JS3 filter, not the gate. | Yes — `APPROVAL.md` §9, `CLAIMS.md` K2, K8 | **Genuine** | The `99.4%` skip rate (`849 of 854`) is the JS3 filter's skip rate, not the gate's, and the 28-item eval set (including the made-up closed-text posting) was built inside this project rather than externally. | **revise** — separate the JS3 filter skip rate (`849 of 854`) from JS5 gate precision and note the non-independent eval set. |
| R-5 | Cross-file count and status mismatches (fooling count 4 vs. 5, suspect boards 2 vs. 3, expiry wording, `REGISTER.md` header vs. §7). | Yes — `APPROVAL.md` §1/§9, `CLAIMS.md` K1/K9, `REGISTER.md` header vs. §7 | **Genuine** | My `REGISTER.md` §7 note was true when I wrote it before `register.json` was filled, and a few counts drifted across the markdown files. | **revise** — add a dated note under `REGISTER.md` §7 saying the roles were filled afterwards, and fix the suspect-board, fooling-case, and expiry wording. |
| R-6 | Human approval independence is weak (Claude edited `register.json` and ran release; A8 is a speed bump; expiry at release questioned). | Yes — `REGISTER.md` §7, `README.md`, `packet/artifact.md` | **Partly genuine / False positive on expiry** | A8 is a speed bump and Claude ran `release` and typed the register names at my request, but I typed `decide` myself at my terminal at `07:44:32Z` well before the `10:02Z` expiry (`gate-log/`), unlike my `21:50Z` stale repro. | **defend** — cite `gate-log/` showing I approved `4aae4cb3` at my terminal and it was released inside its 24 h window; acknowledge A8's scope. |
| R-7 | `audit-note.md` §3–§5 and `transfer-reflection.md` Memo B were blank at review time; O-1/O-2 cited repo files outside the packet. | Yes — `packet/audit-note.md` §2–§5, `packet/transfer-reflection.md` | **False positive (protocol order)** | By protocol (`audit-note.md`), I had to leave §3–§5 and Memo B blank until *after* `js5.review` ran; I do accept that my O-1 restated `REGISTER.md` §4. | **defend** — cite the `audit-note.md` order rule and complete §4, §5, and Memo B post-review. |
| R-8 | Unscanned person names in postings, `hr@example.com` in raw scan, 66 files vs. 1,515 postings unclear, and 60-day retention unchanged. | Yes — `packet/data-boundary.md`, `REGISTER.md` §1, §6 | **Genuine** | My regex scan skipped person names; the 66 raw files include JS4 runs and seed without a per-file count, so the overlap with 1,515 scanned postings isn't shown; and I'm lowering local retention to 30 days. | **revise / acknowledge** — change local retention to 30 days in `REGISTER.md` §1 and `register.json`, note the missing per-file breakdown, and keep unscanned names as an open limit. |

**Predictions scored:** C-1 **matched** (R-4); C-2 **matched** (R-8); C-3 **missed** (not raised); O-1 **missed** (not raised, already in `REGISTER.md` §4); O-2 **missed** (no tool access to `js5/gate.py` / `tests/omkar_scenarios.py`); O-3 **partly** (R-6 — it raised A8 as a speed bump, as I predicted, and also questioned the approval timing, inside a wider point about human approval independence).

## 5. [Omkar] Gap Account: what a reviewer of this kind could never reach

*The reviewer is a model that reads only these files. For each gap, ask: would a better prompt, a second run or more evidence close it? If yes, it is **contingent**: say what would close it. If it depends on the reviewer being this kind of thing (not in your life, no stake, nothing it answers for), it is **structural for this review**: name who could reach it and who is accountable now.*

*Questions only this project raises. They are prompts, not answers; answer the ones that are true for you, in your words:*
- *The packet says 8 items take about 25 minutes. Is that true of **your** attention, on a weeknight, in December?*
- *Would you actually apply to any of the 5 postings in the artifact? Does anything you know about these companies, or about what Boston hiring looks like right now, change that? The packet holds none of it.*
- *The persona does not state work authorization. For your own search, the matching fact is about you. Would you ever put it in a file a model reads?*
- *If this agent misses a good job, or puts a dead one on your list, who bears that? Who bears it if the reviewer is wrong?*

**[Omkar], 2026-12-13, after the review** (the italic prompts above are Claude Code's scaffolding; the text below is mine):

Because this reviewer is a read-only model with no tools looking only at the packet, `APPROVAL.md`, `REGISTER.md`, `CONTROLLED-FAILURE.md`, and `CLAIMS.md` (not `runs/`, `evalset/`, `proposals/`, or `js5/` source files), some gaps are **contingent** (giving it the underlying code or raw files would close them) and others are **structural** (they live in my real job search and stake in the outcome, which no text-only review has).

- **Why the reviewer missed O-2 (S6) and O-1 (Spotify `"gone"`):** The reviewer never saw `js5/gate.py` or `tests/omkar_scenarios.py`, so it had no way to discover that `R-closed-text` only checks capture-time text (`js5/gate.py:146`) while recheck (`js5/gate.py:164`) only hashes the body and defers via `A7`. And without external visibility into Spotify's hiring state, it couldn't tell whether Spotify's 0-posting Lever board meant the role closed or the company left Lever.
- **Attention and review fatigue late at night:** The packet estimates reviewing 8 items takes about 25 minutes, but I actually approved `4aae4cb3` at `07:44:32Z`—2:44 AM ET after a long day—when my attention was already worn down and it is much easier to skim past details like the Toast contradictions or Android mismatch than a clean daytime estimate suggests.
- **Whether I would actually apply to the 5 artifact postings:** The packet holds none of my real career priorities, what I know about these companies, or what Boston software engineering hiring looks like right now. Even when a posting passes the gate as a valid reading-list item, only I know whether the role or team is actually worth an application.
- **Work authorization and personal facts:** The persona leaves work authorization blank, whereas in my real search that is a concrete personal fact about me. Even if filling it in would prevent `E-owner-fact` escalations, I would not put my real immigration or work-authorization details into a repo file a model reads or pushes to git.
- **Who bears the cost of a miss or a bad review:** If the agent silently filters out a good job or lets a dead posting onto my list—or if the reviewer misses a real defect or flags a false one—the model pays nothing. I bear the missed opportunity or wasted application time directly.

| gap | contingent or structural (for this review) | what or who could reach it | who is accountable now |
|---|---|---|---|
| Code-level gate mismatches like S6 (`R-closed-text` at `js5/gate.py:146` vs. hash-only `A7` at `:164`) that aren't quoted in the packet | Contingent | Giving the reviewer read access to `js5/gate.py` and `tests/omkar_scenarios.py` (or quoting those lines in `packet/gates.md`). | Omkar Salian (for testing scenarios and logging the S6 defect in `FRICTIONAL.md`). |
| Whether recruiter or hiring-manager names appear inside the raw posting bodies (`REGISTER.md` §1 "Not checked") | Contingent | Giving a second pass or script access to the 66 raw files (this folder's plus JS4's runs and seed) with a person-name check instead of only the email/phone regex scan. | Omkar Salian (as owner who accepted `REGISTER.md` with that item still unverified). |
| Whether a 404 or 0-posting board wipeout (like Spotify leaving Lever) means the role is truly closed rather than moved | Structural (for this review) | Only Spotify itself—even its public careers page can lag or omit internal status, so neither the gate nor a repo-only reviewer can verify real hiring intent. | Omkar Salian (for verifying any role before acting on a `"gone"` label). |
| Whether my real attention holds up for 25 minutes late at night when reviewing an 8-item shortlist | Structural (for this review) | Only me—by actually logging when and how carefully I review a shortlist (like approving at 2:44 AM ET) rather than assuming fresh daytime focus. | Omkar Salian (as sole approver in `config/gate.json`). |
| Whether I would actually apply to any of the 5 artifact postings given my real background and Boston hiring conditions | Structural (for this review) | Only me, comparing the postings against my real résumé, goals, and local market knowledge outside the `Aarav Patel` fixture. | Omkar Salian (the agent only builds a reading list; applying is mine). |
| Putting my real work authorization in a file vs. keeping personal facts out of model-read files | Structural (for this review) | Only me, deciding outside the repo what privacy boundary I keep between local config and model prompts. | Omkar Salian (as project owner setting `config/` and privacy boundaries). |
| Consequence of a missed good role, a dead listing slipping through, or a wrong reviewer judgment | Structural (for this review) | Only me (and affected employers if a public claim like `"gone"` is wrong and contested). | Omkar Salian (the model has no stake; I own what is released, committed, and acted on). |

The sign-off that closes this audit note is in [README.md](../README.md#sign-off--job-search-agent-5 "says: Signed or withheld:").
