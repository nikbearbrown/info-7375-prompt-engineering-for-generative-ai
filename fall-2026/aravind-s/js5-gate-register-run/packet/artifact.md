# Artifact: the usable output, and how to reproduce it

Written 2026-12-09, after the supervised run (JS5). Claude Code drafted it, and I read and approved it on 2026-12-09
("Yes, commit"); every path below is in this repo.

## What the workflow produced

**Jane's apply queue**, [js5/queue/queue.v1.json](../js5/queue/queue.v1.json): the four postings I approved on live
day 1, each exactly as I reviewed it, with the decision and fingerprint that allowed it. A person works through it
by hand; nothing in it is ever sent or submitted ([APPROVAL.md](../APPROVAL.md), rule 1).

| # | Posting | Board |
|---|---|---|
| 1 | Software Engineer, Agent Platform | OpenAI (Ashby) |
| 2 | Software Engineer, Compute Infrastructure | OpenAI (Ashby) |
| 3 | Software Engineer, Core Services | OpenAI (Ashby) |
| 4 | Full Stack Software Engineer, ChatGPT Finances | OpenAI (Ashby) |

Before anyone works it, the independent checker must pass (APPROVAL.md 1.2, rule 1):

```bash
python3 tools/check_approval.py --all
```

Behind it, each step's record: the proposal, the review page I read, my decision, the fresh fetch at use and the
independent check, in `js5/approvals/p-2026-12-08T215854Z/` and `js5/runs/2026-12-08T220935Z-gate-use/`.

## The tool that produced it

The agent itself: `python3 -m job_agent`, Python 3.9 or later, standard library only, nothing to install.

| Command | What it does |
|---|---|
| `search --worker W1`, `search --worker W2` | the watchers: fetch the boards, save the answers, filter |
| `propose` | at most 3 postings for one sitting (APPROVAL.md 1.3; 5 before), bound by a fingerprint |
| `review <proposal id>` | the review page and the confirmation code; starts the review clock |
| `decide <proposal id>` | my outcome for each posting, once |
| `use <decision id>` | the fresh fetch, every check at the moment of use, then the queue |
| `revoke <decision id>` | takes back an unused yes |
| `gate-status` | the waiting list and the counts |

## How to reproduce it

**Offline, byte for byte**, from the committed records (no network):

```bash
python3 -m unittest discover -s tests -t .
python3 tools/check_approval.py --all
python3 tools/controlled_failure.py
python3 tools/score_eval.py js5/eval/2026-12-07T044944Z
```

The first runs every test, the second the independent check on the real queue, the third the controlled failure in
a temporary copy, and the fourth rewrites the evaluation's RESULTS.md with the same bytes.

**Live, the same steps on another day:** `search` for both watchers, `propose`, `review`, `decide`, `use`, then the
independent check. The boards will have other postings by then, so the proposal will differ; what must hold is that
the queue gets only what was approved, exactly as reviewed, and that the independent check passes.
