# Open-status check request L1 · for the student's approval

Written by Claude Code on 2026-12-15. Nothing in this request has run. It runs only after the student approves it in the chat, in their own words. Claude Code then copies that approval into `APPROVALS.md`, unchanged.

## Why now

- **The held-out run left 14 postings for a person.** `runs/2026-12-14-heldout-1` decided all 30 held-out postings: 1 worth a look (L45), 16 ruled out and 13 needs a person. Each of the 14 that are not ruled out needs the student's verdict at the gate.
- **The gate needs a fresh open status.** By the student's rule 11, "The open-status check must be at most six hours old at publication." Without one, the gate defers each of these 14 postings and shortlists nothing (`fineprint/gate.py`).
- **The README lists the gate session as not run yet.** The demo must also show the human gate.

## What it does

The `liveness` command asks whether each of the 14 postings is still open, and makes **5 requests**, one after another, 1 second apart:

| # | Request | For |
|---|---|---|
| 1 | `https://api.ashbyhq.com/posting-api/job-board/notion` | L01 |
| 2 | `https://api.ashbyhq.com/posting-api/job-board/openai` | L07, L21, L23, L35, L45, L49, L52, L53, L58, L59 |
| 3 | `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/5508496008` | L11 |
| 4 | `https://boards-api.greenhouse.io/v1/boards/figma/jobs/5802956004` | L27 |
| 5 | `https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8464634` | L33 |

How each answer is read (`fineprint/liveness.py`):
- **A Greenhouse posting** is asked about at its own address. It is open on a 200 whose job ID is the posting's key, and gone on a 404. Anything else leaves it unverified: another ID, a body that is not a job, a redirect (never followed), another status, a timeout or a dropped connection.
- **An Ashby posting** has no address of its own. Its board's public listing, the same address the capture used, is fetched once for the whole board. The posting is open, "listed as of" that time, when its address is in the listing; otherwise it is unverified.

Each answer is saved, gzip-compressed, under `runs/2026-12-15-open-1/raw/` and hashed before it is read. The results go to `runs/2026-12-15-open-1/open-status.json`.

## Limits

- **At most 5 requests**, each an HTTPS GET to one of two hosts only: `api.ashbyhq.com` and `boards-api.greenhouse.io` (`fineprint/policy.py`). A request beyond the limit is not sent, and its posting stays unverified.
- **10 seconds** for each answer.
- **Files** are written only inside `runs/2026-12-15-open-1/`, and a run ID that already exists is refused.
- **When:** the student's choice. The gate decisions must come within 6 hours of this check, so it is best run when the student has time to review the pages the same afternoon or evening.

## After the check (offline: no network, no model call)

1. **Propose.** The 30 held-out results become four proposals of at most 8 postings each, in label order. Each expires 24 hours after it is issued, and the console prints the SHA-256 of each page:

   ```bash
   python3 -B -m fineprint propose --results runs/2026-12-14-heldout-1 --open-status runs/2026-12-15-open-1
   ```

   | Proposal (`.json`, with its page `.md`) | Postings | Need a verdict |
   |---|---|---|
   | `proposals/2026-12-15-open-1-p1` | L01 to L18 (8) | L01, L07, L11 |
   | `proposals/2026-12-15-open-1-p2` | L19 to L33 (8) | L21, L23, L27, L33 |
   | `proposals/2026-12-15-open-1-p3` | L35 to L49 (8) | L35, L45, L49 |
   | `proposals/2026-12-15-open-1-p4` | L52 to L59 (6) | L52, L53, L58, L59 |

   A ruled-out posting is listed with its quote and needs no verdict.

2. **Review.** The student reads each page in their own terminal, so the page whose SHA-256 they give is the page they read:

   ```bash
   python3 -B -m fineprint review --proposal proposals/2026-12-15-open-1-p3.json
   ```

3. **Decide.** For each page they decide on, the student gives a verdict per posting: approve, refuse or defer. By rule 11 the student is the sole approver, so the approver name is "Suketh Reddy Produtoor".

   ```bash
   python3 -B -m fineprint gate-decide --proposal proposals/2026-12-15-open-1-p3.json --fingerprint SHA256-OF-THE-PAGE --verdict "BOARD KEY=approve|refuse|defer" --approver "Suketh Reddy Produtoor"
   ```

   - A posting with no verdict is deferred, not refused.
   - **Sponsorship:** 13 of the 14 postings, L45 among them, carry "sponsorship: I cannot tell whether this role offers sponsorship." By rule 11 ("I must acknowledge every sponsorship unknown item"), approving one also needs `--acknowledge "BOARD KEY"`. Without it, that posting is deferred.
   - For an Ashby posting, KEY is its address. For L45: `ashby/openai https://jobs.ashbyhq.com/openai/4acc3515-887f-4bc9-8c2a-00f36ae480c3`.
   - Only an accepted decision writes `shortlist/shortlist.json`. Every decision, accepted or not, is added to `proposals/decisions.jsonl` and never rewritten.

4. **Record.** Claude Code commits the proposals, the decisions and the student's consoles.

## The command

```bash
python3 -B -m fineprint liveness --run-id 2026-12-15-open-1 --approve 2026-12-15-open-1:5 --results runs/2026-12-14-heldout-1
```

## What it does not do

- It makes no call to Claude.
- It decides nothing. Every verdict is the student's, at the gate.
- It changes no result, label, prompt or code, and leaves the held-out score as it is.
- It applies to no job, signs in to no job site and sends nothing to any employer.

## The student's approval

Received by 12:36:09 EST on 2026-12-15, word for word. [APPROVALS.md](APPROVALS.md) also has it, with the question it answers:

> I approve open-status check 2026-12-15-open-1 for 2 p.m. ET on 15 December. Make at most five read-only requests in total to the public Greenhouse and Ashby job-board addresses. I’ll give my gate verdicts within six hours of the check.

Moved by the student to tonight after 8 pm Eastern, received by 13:04:15 EST, in their words: "Lets do it in the night after 8 as I have other works to do now". See [APPROVALS.md](APPROVALS.md).
