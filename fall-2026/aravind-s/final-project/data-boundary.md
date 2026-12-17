# Data boundary: Klaxon

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026. Document 2 of 10.

Draft, 2026-12-08, for Aravind's review. Drafted with Claude Code from the dated records cited below. Aravind confirmed every label on 2026-12-08. He reviewed it on 2026-12-13 and asked for no changes.

## 1. The policy and the labels

Klaxon's rule is "Synthetic data and public sources only." ([CLAUDE.md](klaxon/CLAUDE.md#L29)). The same file keeps out anything from his co-op employer, and any real resume, contacts, job tracker or chat transcripts.

Every label below is Aravind's. They mean:
- **synthetic:** made by code or by Aravind for the demo. No real person, payment or money.
- **public:** published, in the public repo or its history.
- **internal:** kept on his Mac, not published, about no real person.
- **personal:** Aravind's own: his sign-in, his chats.
- **unknown:** no record says what it holds.

Much of Klaxon's data starts synthetic and becomes public when a run's files are pushed. Each row carries the label that governs it today.

## 2. Inventory

| Data | What it holds | Label | Provenance | Who or what reads it; to the model provider? | Retention and deletion | Where |
|---|---|---|---|---|---|---|
| 1. Demo payments data | Payments, ledger accounts, transactions, entries, processed events. Customers are `cus_001` to `cus_500`. Amounts are "mostly $10 to $150, a few up to $2,000". Currency: usd only. | synthetic | Klaxon's traffic generator and the schema's seed rows. "Synthetic data and a fake provider; nothing talks to a real payment company." | The services; the money check, as `klaxon_readonly`; a repair, as `ledger_writer`. The model gets what the `money_check` tool returns. | Docker volume `pgdata`: kept by `make down`, deleted by `make reset`. | [traffic.py](klaxon/src/klaxon/traffic.py#L8), [20-schema.sql](klaxon/docker/postgres/initdb/20-schema.sql), [compose.yaml](klaxon/compose.yaml#L2) |
| 2. The simulated provider's records | Payments, refunds, signed webhook events, idempotency keys, deliveries, delivery attempts. | synthetic | The fake provider's SQLite file, in its own container. | The services; the money check, by GET to the provider's API. The model gets what `money_check` returns. | Volume `providerdata`: as row 1. | [provider_store.py](klaxon/src/klaxon/patient/services/provider_store.py) |
| 3. Telemetry | The services' metrics, logs and traces. The fake provider sends none. | synthetic | OpenTelemetry, into one `grafana/otel-lgtm` container. | Klaxon's tools, on 127.0.0.1. Grafana, with anonymous access off. The model gets every tool result. | Volume `lgtmdata`: "kept by make down, wiped by make reset". | [compose.yaml](klaxon/compose.yaml#L322) |
| 4. What the alert rules read | Five rules: three on Prometheus metrics, two on the money check. The alert text holds only numbers and known names. | synthetic | Rows 1 to 3. | Code. The alert is the model's first turn. | Each run saves its alert. | [alerts.py](klaxon/src/klaxon/alerts.py) |
| 5. Tool results in the model's prompt | What the eight read-only tools return. | synthetic | Rows 1 to 3, cleaned first: hidden characters dropped, the home folder written as `~`, strings and lists capped. A container's environment is never passed on, except its behavior settings, and never a setting named like a URL, password or secret. | The model: all of it. | Saved in the run's `tool-results.jsonl` and recording (row 8). | [tools.py](klaxon/src/klaxon/agent/tools.py#L108) |
| 6. The deploy logs, `~/.klaxon/deploys.jsonl` and `~/.klaxon/deploys-kind.jsonl` | One line per deploy: number, time, service, who made it, container, and the behavior settings before and after. Never the whole environment. 332 and 20 lines. | internal | Klaxon's deployer, for faults (`klaxon.faults`) and approved rollbacks (`Klaxon, approved request ...`). | The rollback planner, to find what to go back to. A run's deploys go into its `run.json`, and the postmortem call sends them to the model. | Outside the repo. No make target deletes them. "deleting the log is safe". | [deploys.py](klaxon/src/klaxon/patient/deploys.py#L21) |
| 7. Model recordings | Checked on the demo run's file: a header (alert, budgets, code and stack hashes, git commit, run time in UTC and in local time with its offset, rerun command); each prompt part once; each response (model id, time received, cost, text, usage, Claude Code's raw events). The raw events hold seat details: Claude Code's version and path under `~`, its working folder, session and request ids, and when the seat's credential expires. 201 `model-recording.jsonl` files. | public | Klaxon saves each reply before using it, labeled as recorded: "Not a simulation." Home folder as `~`, rate-limit events left out, environment by name only. | Anyone. Replay tests read them offline. | Pushed (row 13). | [model.py](klaxon/src/klaxon/agent/model.py#L32), [the demo run's file](klaxon/evidence/demo/2026-12-07T230102Z_gated-run_duplicate-delivery/model-recording.jsonl) |
| 8. Evidence folders | Every saved run: `run.json`, trace, tool results, gate log, recordings, labels, reports. 1,964 files. | public | The harness and his commands. | Anyone. The judge's call sends a run's diagnosis; the postmortem call sends a run's facts. | Pushed (row 13). | [evidence/](klaxon/evidence) |
| 9. His labels and marks | 74 `label.json` files: his verdict on a diagnosis, whether the fix fits, why, and hashes of what he judged. 6 `postmortem-review.json` files: his marks on postmortem drafts. | public | `make label`: "typed in your terminal (refused without one), saved beside it once". His postmortem marks "were given in the chat and entered for him, at his request" (known gap 12). | Grading. Neither the judge's call nor the postmortem's gets them. | Pushed (row 13). | [labels.py](klaxon/src/klaxon/labels.py), [STATUS.md](klaxon/docs/STATUS.md#L499) |
| 10. His Claude seat's sign-in | His claude.ai login for Claude Code. | personal | He signed in with `auth login --claudeai` on 2026-10-15. "the login and the keychain are his." | Claude Code, to reach the model provider. Klaxon passes on the variables Claude Code needs and records only their names. Recordings show `apiKeySource` "none". | Never in the repo. Recordings keep when its credential expires (row 7). His to revoke. | [DECISIONS.md](klaxon/docs/DECISIONS.md#L253), [claude_code.py](klaxon/src/klaxon/agent/claude_code.py) |
| 11. His held-out file | His two held-out faults, kept from the agent until it was frozen. | internal | Written by him alone, outside the repo, path never written. 3,040 bytes, saved 2026-11-28 23:41:59 UTC. | Before the freeze, no Klaxon file named its path. That "does not show that nobody read it". A note pasted with its hash named two operations, and two coding chats saw it (2026-11-28). On 2026-12-04, at his word ("Yes, open it"), a coding session read it (that session's record, checked 2026-12-13), so its text reached the model provider then. | His file and a backup stay outside the repo. Public: its SHA-256, committed 2026-11-29, and the two faults written from its words. | [HELD-OUT.md](klaxon/docs/HELD-OUT.md#L41), [STATUS.md](klaxon/docs/STATUS.md#L1162) |
| 12. His coding sessions | The Claude Code chats that built Klaxon, with what they read. | personal | Claude Code on his seat. | The model provider, every turn. Klaxon reads none of it. | Out of the repo: "No real resume, contacts, job tracker or chat transcripts in the repo or the films." | [CLAUDE.md](klaxon/CLAUDE.md#L31) |
| 13. Git history | 362 commits at `06f95af`, one author address (his GitHub noreply). First commit `2a793e5`, 2026-10-09. | public | His commits. Rewritten on 2026-10-11, before the first push. On 2026-12-15, at his decision of 2026-12-12, 65 commit messages were reworded and the history pushed again: every commit after the first two has a new ID, and saved runs keep the old ones in their `git_commit` fields ([HISTORY.md](klaxon/docs/HISTORY.md), "2026-12-15: commit messages reworded"). | Anyone. | Cannot really be deleted: a rewrite now cannot reach copies already fetched. | [HISTORY.md](klaxon/docs/HISTORY.md) |
| 14. The film's final cut | `klaxon-demo-2026-12-07.mp4`, 4:02: the demo run on screen, a disclosed AI voice, captions. | internal | Cut from his screen recording. The script was drafted from the run's record, and he approved it ("Yes, voice it"). | Him, and the course staff once it is uploaded to Canvas with the submission (his call, 2026-12-12). Also the model provider: in the Claude Code session where the film was cut and reviewed a second time ([STATUS.md](klaxon/docs/STATUS.md#L1276)), frames of it were viewed as images, in grids and crops (that session's record, checked 2026-12-13). | "It and its build stay out of GitHub, in the packet's working folder." | [STATUS.md](klaxon/docs/STATUS.md#L1277) |
| 15. The raw screen recording | 12 min 11 s, no sound, from 23:00:41 UTC: "the whole run, his approval, his repair and the money check". | unknown: no record lists what else was on screen | He recorded it (Cmd+Shift+5). | Him. Also the model provider: in that same session (row 14), some of its frames were viewed as images, three whole frames scaled down and crops of its right side, where the terminal ran (that session's record, checked 2026-12-13). "The cut took out only the waits." | "The raw file stays on his Mac, out of GitHub." | [STATUS.md](klaxon/docs/STATUS.md#L1274) |

The counts were taken on 2026-12-08, in Klaxon's checkout at `06f95af`:
- `wc -l < ~/.klaxon/deploys.jsonl` gave 332, and `wc -l < ~/.klaxon/deploys-kind.jsonl` gave 20.
- `git ls-tree -r --name-only 06f95af evidence | wc -l` gave 1964. Piped to `grep -c 'model-recording.jsonl$'` instead, 201.
- `git ls-tree -r --name-only 06f95af | grep -c '/label.json$'` gave 74. With `'/postmortem-review.json$'`, 6.
- `git log 06f95af --oneline | wc -l` gave 362. `git log 06f95af --format='%ae' | sort -u | wc -l` gave 1.

*Updated 2026-12-16:* at `eb8ac19`, one gated run more was saved (2026-12-13; [gates.md](gates.md), section 3): `git ls-tree -r --name-only eb8ac19 evidence | wc -l` gives 1977, with 202 `model-recording.jsonl`.

## 3. What crosses to the model provider

Aravind has no API key. Every live call goes to Claude through Claude Code (`claude -p`) on his seat. What each call sends:
- **A run** (`make investigate-fault`, `make eval`): the system prompt, the alert, and every tool result. Anything in rows 1 to 3 can reach the model if a tool reads it.
- **The judge** (`make judge`, `make calibrate`): a right answer, its remedy and a diagnosis ([judge.py](klaxon/src/klaxon/judge.py)).
- **The postmortem** (`make postmortem`): facts written by code from the run's record, its deploys among them, and the diagnosis ([postmortem.py](klaxon/src/klaxon/agent/postmortem.py)).
- **The check** (`make claude-check`): "Reply with the word ok".
- **Claude Code's own input.** On 2026-10-15, a prompt of 505 characters read 1,103 input tokens, and "its output does not show what they are" ([DECISIONS.md](klaxon/docs/DECISIONS.md#L254)).

Klaxon never puts in a prompt: a container's other settings, the home folder's path, the seat's sign-in, his labels, or the held-out file itself. Claude Code runs with "no telemetry, error reports, update checks or feature flags" ([claude_code.py](klaxon/src/klaxon/agent/claude_code.py#L123)). On the demo run, its first event reported `served_by_anthropic` and `analytics_disabled` both true (Claude Code's own first event, saved in the run's recording, 2026-12-07; external product behavior).

**Retention at the provider: unknown.** No Klaxon record states his seat's terms. The course's note on university Claude access says the portal "states that Anthropic does not train on institutional inputs", and asks for review before uploading confidential, personal or restricted data (summary checked 2026-09-06, [neu-claude-access.md](../../../docs/neu-claude-access.md)). It says nothing on retention. Any admin policy his university sets still applies ([claude_code.py](klaxon/src/klaxon/agent/claude_code.py#L10)). This is why real customer or card data would make Klaxon inappropriate ([brief.md](brief.md), section 7).

## 4. Exclusions

| Kept out | What keeps it out | Its limit |
|---|---|---|
| Real customer or card data | The traffic generator makes customers `cus_001` to `cus_500`, in usd only. The stack listens on 127.0.0.1 only. | The payments API takes any customer text of 1 to 64 characters ([payments_api.py](klaxon/src/klaxon/patient/services/payments_api.py#L120)). Nothing checks that a value is synthetic. |
| Real money | A fake provider: "nothing talks to a real payment company". Every tool source must be this Mac. | Code checks the machine, not who owns what runs on it. |
| Co-op material | A written rule ([CLAUDE.md](klaxon/CLAUDE.md#L30)). | Only a rule. No scan can tell co-op material from other text. |
| Credentials | The stack's passwords are local values, "not secrets" ([compose.yaml](klaxon/compose.yaml#L3)). Git ignores `.env` and `.kind/`, where the hour-long cluster tokens go. Tools never show a setting named like a URL, password or secret. Recordings keep environment names, never values. | The scans find known key shapes only (section 5). |
| Personal email addresses | Commits use his GitHub noreply address. | A scan finds addresses; it cannot tell whose they are. |
| The held-out file's path | HELD-OUT.md says to leave it out, and "its path is in no Klaxon file". | That "does not show that nobody read it" ([HELD-OUT.md](klaxon/docs/HELD-OUT.md#L41)). |
| Chat transcripts, real resume, contacts, job tracker | A written rule ([CLAUDE.md](klaxon/CLAUDE.md#L31)). | Only a rule. |
| The film's files | Git ignores `*.mp4`, `*.wav`, `*.mp3` and `media/` ([.gitignore](klaxon/.gitignore#L24)). | A file named past those patterns gets no such guard. |

## 5. Privacy scans

What the project has:
- **In code, on every output.** Tool results drop hidden characters and write the home folder as `~` ([tools.py](klaxon/src/klaxon/agent/tools.py)). Claude Code's raw output gets the same, the home folder's dashed form included ([claude_code.py](klaxon/src/klaxon/agent/claude_code.py)). The gate's and the repair's logs never hold the Mac's user name ([gate.py](klaxon/src/klaxon/agent/gate.py), [money_repair.py](klaxon/src/klaxon/money_repair.py)).
- **By hand, before pushes.** The push of 2026-12-08 records "a scan of everything in it found no `/Users/` path, Mac user name, email address or key" ([DECISIONS.md](klaxon/docs/DECISIONS.md#L1372)). It covered what that push added, not the whole tree. No scan script is committed, so a scan is a record, not a check anyone can rerun.
- **Run for this document,** on 2026-12-08, over every file at `06f95af`. Each command counts files:
  - `git grep -I -l -e '/Users/' 06f95af | wc -l` gave 1: the record above, which names the pattern. It holds no path.
  - `git grep -I -l -i -e "$USER" 06f95af | wc -l` gave 1: a decision record of 2026-10-09 held a folder name that contains the Mac user name. At his word, it was taken out on 2026-12-08 (`72c4421`), where the same command gives 0. Old commits keep it.
  - `git grep -I -l -E 'sk-ant-|ghp_|github_pat_|AKIA[0-9A-Z]{16}|BEGIN [A-Z ]*PRIVATE KEY' 06f95af | wc -l` gave 0.
  - `git grep -I -l -e '/private/var/folders/' 06f95af | wc -l` gave 409: recordings that name Claude Code's working folder, under macOS's per-user temporary folder. One such folder appears (`git grep -I -h -o -E '/private/var/folders/[^/]+/[^/]+' 06f95af | sort -u | wc -l` gave 1). It holds no user name.
  - `git grep -I -l -e 'credential_expires_at' 06f95af | wc -l` gave 233: recordings that keep when the seat's credential expires.

What the scans cannot catch:
- **A name written another way.** The 2026-10-09 record was already in the repo when the privacy pass of 2026-10-11 "found nothing else private" ([DECISIONS.md](klaxon/docs/DECISIONS.md#L56)). The 2026-12-08 scan covered only what that push added, so the line was outside it. It is in the public history.
- **Meaning.** Co-op details, a person's name or a real-looking customer would pass every pattern.
- **Anything outside git:** the film's files, the provider's copies, copies of the history already fetched.

## 6. Deletion

| Store | How it is deleted | What deletion cannot reach |
|---|---|---|
| Postgres, Kafka, the provider's SQLite, telemetry | `make reset` stops the stack and deletes its volumes `pgdata`, `kafkadata`, `providerdata` and `lgtmdata` ([Makefile](klaxon/Makefile#L102)). `make down` keeps them. Redis keeps nothing on disk. | Copies already in tool results, recordings and evidence. |
| The kind cluster | `make kind-down` deletes the cluster and its data. Its tokens in `.kind/` last an hour. | The same. |
| The deploy logs | By hand. `make reset` leaves them. | Deploys already copied into a run's `run.json`. |
| A run folder, before a push | By hand. | What its run sent to the model. |
| Everything pushed: evidence, recordings, labels, docs, history | Not really. The history was rewritten on 2026-10-11, before the first push. A rewrite now cannot reach copies already fetched. | All of it. |
| The model provider's copies | Klaxon has no way to delete them. Retention unknown (section 3). | All of it. |
| Claude Code's working folder | Removed after each call. No transcript is kept (`--no-session-persistence`). | Nothing left. |
| His sign-in, held-out file and backup, coding chats, film files | His, on his Mac. No Klaxon command deletes them. | Text and images already sent to the provider (the chats, the held-out file, frames of the film and of the raw recording). |

## 7. What this boundary means for the action map

The [action-surface-map.md](action-surface-map.md) has to stay inside this boundary:
- **Every read is also a send.** A tool's result goes into the model's prompt. So each read must reach only synthetic stores on this Mac. The tools refuse any source off this Mac. The kind reader cannot read Secrets, pod logs or exec. Settings named like a password or secret are never shown.
- **The seam.** The read role may read every table in `ledger` and `payments` ([20-schema.sql](klaxon/docker/postgres/initdb/20-schema.sql#L119)), and the payments API takes any customer text. The boundary holds only while every row is synthetic. If real data got in, the reads would send it to the model provider, and no code would stop it.
- **A send cannot be recalled.** The model call is the one external effect of a run. The map flags it.
- **Publishing turns internal into public, for good.** Every push stays at Aravind's word ([CLAUDE.md](klaxon/CLAUDE.md#L41)), and the map gives Klaxon no way to publish.

---

**Draft notes (removed before the freeze):**
- Labels: Aravind confirmed all 15 as proposed (2026-12-08 UTC, in one batch of four questions). Row 14 stays internal, not personal. Row 15 stays unknown (see "Not verified" below).
- A privacy miss: DECISIONS.md line 12 (2026-10-09) held a dashed folder name with the Mac user name. It contradicts DECISIONS.md:56 ("found nothing else private"). The 2026-12-08 scan (DECISIONS.md:1372) covered only what that push added. Taken out at his word ("Yes, fix and push") in `72c4421`; the public history keeps it.
- His call on these (2026-12-09 UTC): "Keep them". The 409 files that name Claude Code's working folder (no user name) and the 233 that keep the credential's expiry time stay public, as they are.
- Confirmed 2026-12-13 in that session's transcript (row 12), not a Klaxon file: the held-out file was read into the coding session at 06:33:01 UTC on 2026-12-04, right after the hash check. STATUS.md:1162 records that it "was read", not in which tool.
- Not verified: the provider's retention for his seat; what Claude Code adds to each prompt; what else the raw recording shows (row 15 stays unknown).
- Checked 2026-12-13 in the film session's transcript (row 12), after his review: 20 images were viewed in it while the film was cut (2026-12-07, 23:15 to 23:47 UTC) and 13 in the second review (2026-12-08, 02:19 to 02:47 UTC). They were grids and crops of the cut, three whole frames of the raw recording scaled to 960 pixels wide, and crops of the recording's right side. Rows 14 and 15 and the deletion table now say so. The second review's text recognition ran on the Mac, on 35 chosen frames of the review cut and one frame a second of v2, not on "every frame" as STATUS.md:1276 says; that line is for the Klaxon pass before the freeze tag.
- Left out: two folders in the repo that DECISIONS.md:1033 keeps out of the Claude-only results. The packet's copy of Klaxon will hold them unless he decides otherwise.
