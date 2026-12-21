# 02 — Data boundary

Drafted by Claude Code and reviewed by Tushar.
Date: Nov 3, 2026; updated Dec 11, 2026 (D34, D37, D38) and Dec 17, 2026 (counts, T7.6) and Dec 19, 2026 (task authorship, demo video)

Every source the project will touch, with a label: **public**, **synthetic**, **internal**, **personal**, **unknown**, or **credential**. Written on Nov 3, 2026, before the build. The rows for traces, the eval log and patches were updated on Dec 11, 2026 to say what is actually done.

| Source / file | Label | Where it lives | Retention | Deletion |
|---|---|---|---|---|
| Task repos, contracts, checks (`tasks/*/repo/`, `contract.json`, `check.sh`) | synthetic (written by Claude Code, reviewed by Tushar) | This public repo; copied into the sandbox pod for each run | Life of the repo | `git rm`; earlier versions stay in public git history and any forks |
| Python base image (`python:3.12-slim`, pinned by digest since D37, built as `apg-sandbox:dev`) | public | Docker Hub; local Docker image cache; the kind node's image store after `kind load` | Until pruned or the cluster is deleted | `docker image rm`; `kind delete cluster` |
| Go dependencies (`github.com/anthropics/anthropic-sdk-go` and its transitive deps) | public | Go module cache (`~/go/pkg/mod`); `go.mod`/`go.sum` in the repo pin versions | Until the cache is cleaned | `go clean -modcache`; remove from `go.mod` |
| Traces (`traces/<run_id>.json`) | synthetic (synthetic tasks plus model output about them) | Written to the local `traces/` folder, which is git-ignored. Traces cited in PLAN.md or the docs are copied to `evidence/traces/` and committed to this public repo: 140 as of Dec 17, 2026 | `traces/`: until deleted. `evidence/traces/`: life of the repo | Delete the file; a committed trace stays in git history and in any fork or course-repo copy |
| Eval log (`results/eval-log.jsonl` and `results/EVAL-LOG.md`) | synthetic | Committed to this public repo. Every `apg eval` appends one line, 15 as of Dec 17, 2026 | Life of the repo | Delete the line or file; committed versions stay in git history and in any fork or course-repo copy |
| Patches from the gate (`out/<run_id>/approved.patch`, `pending.patch` and `pending.patch.sha256`) | synthetic (agent-written code) | Local `out/` folder, git-ignored. Some are copied into `evidence/patches/`, which is committed. A `pending.patch` is written for every deferred run, including every `apg eval` run with a diff; it is a copy of the agent's changes leaving the pod, and nothing applies it (D34) | `out/`: until deleted. `evidence/patches/`: life of the repo | Delete the files; committed copies stay in git history |
| `ANTHROPIC_API_KEY` (Console workspace `apg-harness`) | credential | Environment only, set in `~/.zshrc`. Never in the repo, a trace, a log, or a sandbox pod | Until revoked | Revoke or rotate the key in the Anthropic Console |
| Data sent to the Claude API by the harness (task contract text, file contents and command output from the sandbox, tool calls and results) | synthetic | Anthropic's API backend | Anthropic API: "we automatically delete inputs and outputs on our backend within 30 days of receipt or generation", with exceptions for longer-retention services under your control (e.g. Files API), agreements such as zero data retention, Usage Policy enforcement, and law. Flagged Usage Policy violations: inputs and outputs "for up to 2 years". [1] Not used for training by default. [2] | Automatic per [1]; no manual deletion path is stated for API inputs and outputs |
| Claude Code transcripts (building this project) | internal | Local: plaintext under `~/.claude/projects/`. The conversation content is also sent to Anthropic to run Claude Code, under Tushar's university enterprise plan | Local: 30 days by default (`cleanupPeriodDays`). Anthropic side, commercial users (Team, Enterprise, API): "Standard: 30-day retention period". [3] **UNVERIFIED** that the university plan is on these standard commercial terms; Tushar to confirm with the university | Local: delete files under `~/.claude/projects/`. Anthropic side: per [3]. Transcripts sent via `/feedback`, `/bug`, or `/share` are kept 5 years [3], so don't send them |
| `FRICTIONAL.md` | personal (Tushar's own reflections) | This public repo; the course repo copy at each milestone | Life of both repos | `git rm`; stays in git history of both repos |
| Demo video (`Patel_Tushar_INFO7375_demo.mov`, T7.4) | personal (Tushar's screen and voice) | Tushar's Mac (the local file); an unlisted YouTube upload, which anyone with the link can watch ([DEMO.md](../DEMO.md)); to be included in the Canvas upload `Patel_Tushar_INFO7375_FinalProject.zip`. Kept out of GitHub: the repo holds only its link, filename and SHA-256 ([DEMO.md](../DEMO.md)) | Local file: until Tushar deletes it. YouTube: until Tushar removes the upload. Canvas: set by the course; not documented here | Delete the local file. Remove the upload in YouTube Studio (Content, then the video's options menu, Delete forever). For the Canvas copy, no deletion path is documented here |
| Course repo copy (`fall-2026/tushar-p/final-project/`) | internal (course submission) | The course's GitHub repo | Set by the course | Course repo rules; stays in its git history |

### Agent-written code on the host (added Dec 11, 2026, D34)

- **What happened.** On Nov 18, 2026, Tushar applied one pending patch (run `20261118T035113Z-99cf4d75`) to a copy of the task repo in a temporary directory on his Mac. He ran the agent's code with the host's Python, outside the sandbox, during the T5.2 diff review ([docs/07-evidence.md](07-evidence.md), "Review of the 40 held-out PASS diffs (T5.2)"). The patch had not been approved by the gate.
- **The rule from Dec 11, 2026 on:** agent-written patches are read on the host as text only and run only inside a sandbox pod. The full rule is in [docs/05-gates.md](05-gates.md), "Pending patches".

## Sources

Read by Claude Code (web fetch) on Nov 3, 2026:

1. Anthropic Privacy Center, "How long do you store my organization's data?" (page dated July 1, 2026). https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data (redirected from privacy.anthropic.com)
2. Anthropic Privacy Center, "Is my data used for model training?" (page dated August 18, 2026): "By default, we will not use your inputs or outputs from our commercial products (e.g. Claude for Work, Anthropic API, Claude Gov, etc.) to train our models." https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training
3. Claude Code docs, "Data usage" (undated). https://code.claude.com/docs/en/data-usage
