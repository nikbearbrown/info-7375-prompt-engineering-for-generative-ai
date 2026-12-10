# Consolidated review card for Aditya (JS5)

- **From and to:** Claude Code → Aditya, 2026-12-10 (UTC).
- **Where else it appears:** the same card was sent in chat. Saved here so each answer traces to the question that was asked (review RF9).
- **How to answer:** all at once, in the reply format at the end.
- **Deadline:** the proposal **expires 2026-12-13T20:54:51Z (Sun Dec 13, 3:54:51 PM EST)**. An approval dated later can only be `EXPIRED`.

Run everything from `course-repo/fall-2026/aditya-r/js5-gate-register-run/`.

## 1. The proposal you are asked to decide

- **What it is:** `out/runs/production/PROPOSAL.md`, fingerprint **`da9e85621a96d7ed8f01dc75eb8766dd115697f45192a9b481a2534bafefef8e`**. The full content is at the end of that file, or via `python3 -m js5 show out/runs/production/proposal.json`.
- **Scope:** 3 boards (Databricks 845, Figma 132, Notion 177), LIVE-captured by JS4 2026-12-06T20:54:51–52Z, replayed. **It does not say that any job is open today.**
- **Budget:** 5. **Covered: 2. Overflow: 0.**
- **Covers exactly:**
  1. `greenhouse:figma:6233043004`, AI Engineer, Internal Tools: remote in the US; **5+ yrs**; $153,000—$296,000; your JS3 label `yes` (S43).
  2. `greenhouse:figma:5551532004`, Software Engineer - Machine Learning: remote in the US; **5+ yrs (3+ in ML)**; $153,000—$376,000; your label `yes` (S05).
- **Not covered (needs a person):**
  - **S50**: workplace conflicting (`isRemote` true / Hybrid / #LI-Onsite, San Francisco);
  - `ashby:notion:e32799d2…`: the same conflict, plus two graduation wordings.
- **Skipped after the filter:** 15, each with reasons in the view. **Filter rejects:** 1,140.
- **The independent check:** `PASS_WITH_FLAGS`. Both pay quotes match the source only if whitespace is ignored (**X1**).
- **What an approval permits:** only `out/approved/<fp>.json` on your machine. Never contact or applying (APPROVAL.md §1).

## 2. Defaults that are yours (APPROVAL.md §14)

- **A1** Priya needs sponsorship and is not a citizen (synthetic; `persona/js5_supplement.json`). **Note:** two of the 10 eval skips rest on A1. Without it the rate is 8/19 = 42.1 %, below 50 % (RF5).
- **A2** "5+ years" is a flag, not a skip. If you reject it, both covered items are skipped and the list is empty.
- **A3** the graduation rule (in/between → skip; by → include; both → defer).
- **A4** expiry 7 days after observation.
- **A5** budget 5.
- **A6** you are the only reviewer.
- **What a change does:** changing A1–A5 gives a **new proposal**. I would rebuild it and ask you only about that.

## 3. The controlled failure (PM-1): judge the recovery

Open `evidence/controlled_failure/README.md` §4–§7.
- **The plant:** a reader that trusts `isRemote` alone. S50 became "Fully remote (United States)" and moved into `covered`. The planted proposal is fingerprint `1ee9f5a0…`.
- **The independent check:** `CONTRADICTED` (it reads `workplaceType=Hybrid` and `#LI-Onsite` from the raw bytes).
- **The gate:** the original approval presented against the changed proposal is `STALE` (G4 + G7 + G8). An approval of the planted proposal itself is `CHECK_FAILED`.
- **The recovery:** the plant is removed, and the result is byte-identical to `da9e8562…`. All 6 locked predictions held.
- **Limits:**
  - the headline catch was not blind (the order slip: a trial run before the premortem);
  - the "correction" is a revert of a defect we planted.

## 4. The reviewer's findings: judge each as genuine (G) or false positive (FP)

- **Evidence:** the verbatim report is `review/REVIEW_2026-12-10.md`. What I checked, and my proposed response, are in `packet/audit-note.md` §3.
- **Responses:** applied in one commit, and revertible. None changes the proposal.

| ID | Finding | Where to look |
|---|---|---|
| RF1 | a synthetic decision could create the approval file through the CLI. **I reproduced it, then fixed it.** | audit-note §3; `tests/test_gate.py::TestReviewFindings` |
| RF2 | a refusal did not block a later approval. **I reproduced it, then fixed it.** | same |
| RF3 | the checker was loosened after it failed; the generator still says "verbatim" (**X1**) | `evidence/first_checker_run/README.md` |
| RF4 | "no network capability" overstated (inherited `board.py` imports `urllib`) | README C11 |
| RF5 | the 50 % headline depends on A1 | README C03; `scripts/check_claims.py` → `eval_without_A1` |
| RF6 | the predictions were visible to the reviewer | audit-note §1–§2 |
| RF7 | stale test log (54 vs 59) and a circular claim | `evidence/test_runs/` |
| RF8 | the review was described in the past tense before it existed | README (at `bee196ae`) |
| RF9 | no card in the folder, a missing hash table, an unstated expiry risk | this file; SOURCES §6 |
| RF10 | 11 label keys, not 15; inputs beyond `scope.json`; decisions accepted from any path | REGISTER D7; data-boundary |
| RF11 | the checker shares the screen's on-site signals; "in the US" is unchecked | C07; Gap Account S3 |
| RF12 | four documentation errors | APPROVAL errata |
| RF13 | a `~/Desktop/...` path in FRICTIONAL | FRICTIONAL entry 1 |

## 5. Three commands you can run yourself (from the folder above)

1. `python3 -m js5 show out/runs/production/proposal.json | tail -3`: recomputes the fingerprint of exactly what you would approve, and checks that it matches `fingerprint.txt`. Drop the `| tail -3` to read everything.
2. `python3 -I -c "import gzip,json;j=json.load(gzip.open('raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz'))['jobs'][24];print(j['title'],j['location'],j['isRemote'],j['workplaceType'],'#LI-Onsite' in j['descriptionHtml'])"`: reads S50's raw record with no JS5 code at all. Does it justify "needs a person"?
3. `python3 -m js5 failure | tail -8 && python3 scripts/check_claims.py | tail -1`: re-triggers the controlled failure and prints whether each prediction held; then recomputes every number in the final report from the saved records.

## 6. For your ship / narrow / defer / stop decision

The question: would you rely on this agent for your search tomorrow? The evidence and limits are in `packet/transfer-reflection.md` (Memo A). In short:
- **What the screen did well:** its skips caught real things. These were:
  - dead ids;
  - "without employer sponsorship";
  - citizenship and clearance;
  - "not intended for … entry-level";
  - "Remote - Brazil".
- **What it got wrong:** it was **fooled by keyword stuffing** (P05). The eval is 19 hand-picked cases, written by the same author as the code. The covered list is 2 roles that each ask for 5+ years.
- **What has not been done:** no live data since 2026-12-06. A real search needs new captures, and so a network authorization JS5 does not have. No real person's search was tested.

## 7. Sign-off facts (for your own sign-off)

- **Checks available:**
  - 62 `unittest` tests (newest log in `evidence/test_runs/`);
  - `scripts/check_claims.py` (15 recomputations);
  - the `js5 failure` replay;
  - the clean extraction of the final ZIP (run after your reply);
  - the three commands above, if you run them.
- **Who cleared which gate:**
  - **G-B, the checker:** mechanical.
  - **G-A, the approval:** you.
  - **G-C, the defaults:** you.
  - **G-D, the register roles:** you.
  - **G-E, the recovery:** you.
  - **G-F, the findings:** you.
  - **G-G, the signature:** you.
- **Real unchecked items** (pick at least three that you agree are true):
  - personal names in the posting texts;
  - whether any posting is open today;
  - the providers' terms of service for republishing the captures (**R1**);
  - whether the screen's skips are right beyond the 19 eval cases;
  - a blind re-review;
  - anything the checker shares with the screen (S3).
- **Not claiming:** eligibility, liveness, safety, reliability beyond these cases, or independence beyond what is stated.

## Reply format (copy, fill in, send once)

```text
DECISION on da9e8562 (covers greenhouse:figma:6233043004, greenhouse:figma:5551532004):
  outcome: approve | refuse | defer | escalate
  when (date + time + zone):
  reason (your words):
  if escalate, to whom + the question:
  minutes you spent reviewing (optional; measures the attention budget):
DEFAULTS: A1 __  A2 __  A3 __  A4 __  A5 __  A6 __   (accept, or change: ...)
X1 pay quotes: a (keep, flagged) | b (fix the generator -> new proposal; I ask you only about it)
R1 keep the 2026-12-06 captures in the public repo: yes | no | ask course staff
REGISTER roles (rules owner, sole reviewer, pause): accept | change: ...
RECOVERY PM-1: accept | reject, because:
FINDINGS (G or FP, optional note):
  RF1 __ RF2 __ RF3 __ RF4 __ RF5 __ RF6 __ RF7 __ RF8 __ RF9 __ RF10 __ RF11 __ RF12 __ RF13 __
  revert my response for (IDs, if any):
GAP ACCOUNT: add / remove / correct:
COMMANDS I ran myself (numbers + what I saw):
SHIP | NARROW | DEFER | STOP, with reasons; what would make me revisit:
Rely on it tomorrow? (one line):
ONE TASK I will delegate more readily:
ONE THING I will keep practicing myself:
FRICTIONAL, my own observations (2-5 bullets, your words):
SIGN-OFF: sign | withhold, name, date; Not checked items you choose; anything to add to Not claiming:
```
