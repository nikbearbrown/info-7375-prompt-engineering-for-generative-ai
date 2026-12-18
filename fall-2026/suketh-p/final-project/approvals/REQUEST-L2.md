# Open-status check request L2 · for the student's approval

Written by Claude Code on 2026-12-16. Its run ID changed on 2026-12-17 from 2026-12-16-open-2, before any approval, because the check will now run on the 17th. Nothing in this request has run. It runs only after the student approves it in the chat, in their own words. Claude Code then copies that approval into `APPROVALS.md`, unchanged.

## Why a second check

- **L1's four pages expired without a decision.** They were issued at 20:03:43 EST on 2026-12-15 and expired 24 hours later, at 20:03:43 EST on 2026-12-16 (rule 11). `gate-decide` now refuses them ("proposal expired"). They stay in `proposals/` as the record.
- **L1's open status is too old.** It was checked from 20:02:58 to 20:03:03 EST on 2026-12-15. By rule 11 the gate defers an approval made more than six hours after the check, so new pages built on it could shortlist nothing.
- **The 14 postings still need the student's verdicts.** The held-out results in `runs/2026-12-14-heldout-1` are unchanged: L45 worth a look, 13 needs a person. The demo must also show the human gate.

## What it does

The `liveness` command makes the same **5 requests** as [REQUEST-L1](REQUEST-L1.md), one after another, 1 second apart, and reads each answer the same way (see "What it does" there):

| # | Request | For |
|---|---|---|
| 1 | `https://api.ashbyhq.com/posting-api/job-board/notion` | L01 |
| 2 | `https://api.ashbyhq.com/posting-api/job-board/openai` | L07, L21, L23, L35, L45, L49, L52, L53, L58, L59 |
| 3 | `https://boards-api.greenhouse.io/v1/boards/anthropic/jobs/5508496008` | L11 |
| 4 | `https://boards-api.greenhouse.io/v1/boards/figma/jobs/5802956004` | L27 |
| 5 | `https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8464634` | L33 |

Each answer is saved, gzip-compressed, under `runs/2026-12-17-open-2/raw/` and hashed before it is read. The results go to `runs/2026-12-17-open-2/open-status.json`.

What the answers can change at the gate:
- A Greenhouse posting that answers 404 is gone, and the gate refuses it whatever the verdict.
- An Ashby posting missing from its board's listing, or any posting whose answer cannot be read, is unverified, and the gate defers it.

## Limits

- **At most 5 requests**, each an HTTPS GET to one of two hosts only: `api.ashbyhq.com` and `boards-api.greenhouse.io` (`fineprint/policy.py`). A request beyond the limit is not sent, and its posting stays unverified.
- **10 seconds** for each answer.
- **Files** are written only inside `runs/2026-12-17-open-2/`, and a run ID that already exists is refused.
- **When:** the student's choice. The verdicts must come within 6 hours of the check, so it should run when the student can read the four pages and decide the same evening.

## The command

```bash
python3 -B -m fineprint liveness --run-id 2026-12-17-open-2 --approve 2026-12-17-open-2:5 --results runs/2026-12-14-heldout-1
```

## After the check (offline: no network, no model call)

1. **Propose.** Four new pages, laid out as L1's were (L01 to L18, L19 to L33, L35 to L49, L52 to L59). Each expires 24 hours after it is issued:

   ```bash
   python3 -B -m fineprint propose --results runs/2026-12-14-heldout-1 --open-status runs/2026-12-17-open-2
   ```

   The pages are `proposals/2026-12-17-open-2-p1` to `-p4`: a `.json` file, with the page itself as `.md`.

2. **Read.** The student reads each page, either in the terminal with `review` or as the page's `.md` file in the app's file pane. The `.md` holds the same bytes, and `review` prints the SHA-256 to decide on.

3. **Verdicts, in the student's words.** In the chat, the student sends Claude Code one verdict per posting: approve, refuse or defer. For each posting they approve that carries "sponsorship: I cannot tell whether this role offers sponsorship.", they also say whether they accept not knowing. Claude Code copies that message into `APPROVALS.md` unchanged and fills the verdicts into one `gate-decide` command per page:

   ```bash
   python3 -B -m fineprint gate-decide --proposal proposals/2026-12-17-open-2-p1.json --fingerprint SHA256-OF-THE-PAGE --verdict "BOARD KEY=approve|refuse|defer" --acknowledge "BOARD KEY" --approver "Suketh Reddy Produtoor"
   ```

   `--acknowledge` appears only for an approved posting whose sponsorship unknown the student accepts. Without it, the gate defers that posting.

   The student sent their verdicts at 12:01:50 EST on 2026-12-17, before approving this request. Claude Code fills them in once the new pages exist, and the student checks each page's open status before running the commands.

4. **Decide.** The student runs `review` and then `gate-decide` for each page, in their own terminal. Claude Code runs neither.

5. **Record.** Claude Code commits the run, the pages, `proposals/decisions.jsonl`, `shortlist/shortlist.json` (written only if a posting is shortlisted) and the student's console.

## What it does not do

- It makes no call to Claude.
- It decides nothing. Every verdict is the student's, and the student runs every gate command.
- It changes no result, label, prompt or code, and leaves the held-out score as it is.
- It applies to no job, signs in to no job site and sends nothing to any employer.

## The student's approval

Received by 12:08:48 EST on 2026-12-17, word for word. [APPROVALS.md](APPROVALS.md) also has it, with the question it answers:

> I approve 2026-12-17-open-2 to run now with at most five read-only requests in total to the public Greenhouse and Ashby job-board addresses, and I’ll submit my gate verdicts within six hours of the check.
