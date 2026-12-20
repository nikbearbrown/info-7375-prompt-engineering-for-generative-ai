# Data boundary

> **Draft assembled by Claude (Claude Code, Opus 5.5) on 2026-12-13** from the records linked below. Not yet reviewed by Shubham Bagwe. The owner's own register is [REGISTER.md](../REGISTER.md); this page summarises it for the JS5 run and points to the code that enforces each line.

## What comes in

| Input | Class ([REGISTER.md §1](../REGISTER.md#1-data-inventory)) | How it arrives |
|---|---|---|
| Stripe and Figma board listings | public text, stored as personal (mixed) | HTTPS GET to `boards-api.greenhouse.io` |
| Ramp and Linear board listings | public text, stored as personal (mixed) | HTTPS GET to `api.ashbyhq.com` |
| Kiran Joshi persona | synthetic | [`persona/kiran-joshi.resume.example.json`](../persona/kiran-joshi.resume.example.json) |
| Earlier saved board data (JS2–JS4) | personal (mixed) | files under `data/watch`, `data/live`, `data/js4` |
| The owner's decisions | personal | typed at an interactive terminal (`approve`, `decide`) |

The owner's real résumé is not in the repository; `.gitignore` excludes `private/`, `resume.json` and `*.resume.json` ([REGISTER.md §1](../REGISTER.md#source-and-file-register)).

## The allow-list and where it is enforced

- **The agent's fetches** go through the allow-listed transport in [`src/job_search_agent/http.py`](../src/job_search_agent/http.py): HTTPS only, no userinfo, host exactly on the list, default port. The hosts are `HOSTS` in [`src/job_search_agent/js4/watcher.py`](../src/job_search_agent/js4/watcher.py). The method is not checked by the transport; the fetcher only offers `get()` ([REGISTER.md §3](../REGISTER.md#3-never-actions-outside-the-agents-authority)).
- **The independent checker** [`scripts/js3_liveness.py`](../scripts/js3_liveness.py) has its own host set (`ALLOWED_HOSTS`) and shares no code with the agent.
- **Tests** run with the network and subprocesses blocked by [`tests/conftest.py`](../tests/conftest.py).

## What goes out

- **JS5 commands send nothing to a model.** `propose`, `eval`, `trigger`, `approve`, `decide` and `status` use the deterministic v0.3 filter and the gate; none calls the Claude CLI (see [action-surface-map.md](action-surface-map.md)). Model calls in this project happened in JS1–JS4 (judging and summaries) and are registered in [REGISTER.md §1](../REGISTER.md#source-and-file-register).
- **Board requests** carry a fixed User-Agent and nothing about the owner or Kiran.
- **Course repository:** committed JS5 files are copied into the course folder by [`scripts/sync_js5.sh`](../scripts/sync_js5.sh), which commits locally and never pushes. Pushing to GitHub is the owner's step; after that, deletion is a history-cleanup job ([REGISTER.md §1](../REGISTER.md#retention-git-and-deletion-limitations)).

## What is kept, and what was minimised

| Output | Contains | Minimisation |
|---|---|---|
| `data/js5/runs/<ts>/` | raw board responses | none possible: raw text can name recruiters; kept for reproducibility, deleted at course end |
| `data/js5/proposals/` | titles, locations, short evidence quotes | quotes are truncated |
| `data/js5/decisions.jsonl` | owner's name, decision, reason, tty | **no OS login**: dropped before the first approval at the register's request (`49a00f99`); [claim C-04] checks the record keeps only the tty |
| `data/js5/tests/pytest.xml` | test names, counts, time | **hostname removed** by the owner's instruction before commit |

## Never

The never-list (apply, email, message, scrape outside the allow-list, store another person's non-public data, treat publication as consent, let the agent approve itself) and how each is enforced today is [REGISTER.md §3](../REGISTER.md#3-never-actions-outside-the-agents-authority). The deferral case ("stop and ask a person") is [REGISTER.md §5](../REGISTER.md#5-deferral-stop-and-ask-a-person).

## Known gaps

- The allow-list does not cover requests the separate Claude CLI process makes; JS5 makes no such calls, but earlier layers did.
- No data-loss-prevention control stops a recruiter's name in posting text from being stored; those files are labelled personal (mixed) instead.
