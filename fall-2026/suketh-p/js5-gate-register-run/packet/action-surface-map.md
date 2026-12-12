# Action-surface map · Job-Search Agent 5

*Claude Code drafted this map on 2026-12-11 from the code and the logs it links to, after the run: it was first committed at 17:07:36 EST (`450749ec`), and Chapter 15 asks for it before Claude executes anything.*

JS1 compared three surfaces through which Claude acted on a posting: a chat, a file read and an agent ([JS1 README](https://github.com/sukethrp/info-7375-prompt-engineering-for-generative-ai/blob/99a744371efeab8688ee120cdab3bac0144c7c48/fall-2026/suketh-p/js1-contract-and-watch/README.md)). In JS5's run the agent made no model call. It acted only through the commands below; the gate's rules are in [gates.md](gates.md), and what the data may be is in [data-boundary.md](data-boundary.md). In each table the command is the capability, and "Allowed only when" is the authority.

## What it reads

The persona, the memory files and saved run evidence ([jobwatch/policy.py](../jobwatch/policy.py)), plus the saved files each offline step names on its command line. In JS5 every such file was inside this folder, as the command lines in the logs show. Claude Code's packet checks also import the course's reference validator, `lessons/15-supervised-capstone/code/main.py`, from the course repository outside this folder ([the log](../evidence/packet/2026-12-11-packet-checks-after-review.txt)).

## Actions that reach the network

| Action | Command | Reach | Allowed only when | In JS5 |
|---|---|---|---|---|
| Read the three boards' listings | `python3 -B -m jobwatch run --run-id ID` | HTTPS GET to the three configured board addresses | the student approved the run ID beforehand (Claude Code runs it only then; the code does not check this approval); JS2's budgets, which allowed 4 requests where the student approved 3 (R3 made 3); no PAUSE file | R3 ([log](../evidence/live/2026-12-11-R3-live-1.txt)) |
| Read one Greenhouse posting at its own address | `python3 -B -m jobwatch.lookup run --run-id ID --approve ID:N` | HTTPS GET `https://boards-api.greenhouse.io/v1/boards/{anthropic\|databricks}/jobs/{id}`, only the planned addresses, at most N of them | the student approved the run ID and cap beforehand. The code checks only that `--approve`, as typed by whoever runs the command (Claude Code, for R4 to R6), names this run and covers the plan; every planned address matches the rule; no address appears twice; no PAUSE file | R4, R5, R6 ([jobwatch/lookup.py](../jobwatch/lookup.py)) |

Both commands are refused before any request when the project holds a PAUSE file (`tests/test_lookup.py` and `tests/test_cli.py`, commits `02a13c08` and `b4566bbd`). Neither follows a redirect: `http.client` returns a 3xx answer unchanged ([jobwatch/net.py](../jobwatch/net.py)).

## Actions on files

| Action | Command | Writes | Allowed only when |
|---|---|---|---|
| Save a run's answers and trace | the two commands above | `runs/ID/` only | always, inside that run's folder |
| Replace the memory file | `python3 -B -m jobwatch run --run-id ID --approve-state ID:state/state.json` | `state/state.json` | the student's approval names the run and the file. Not given in JS5, so R3 ended "incomplete" |
| Plan lookups | `python3 -B -m jobwatch.lookup plan` or `plan-batch` | `runs/ID/plan.json` | offline |
| Screen with the student's filter | `python3 -B -m jobwatch.js3 screen` | `audit/` | offline |
| Set labels beside verdicts | `python3 -B -m jobwatch.evalscore` | `eval/results.json`, `eval/RESULTS.md` | offline |
| Build the queue and a proposal | `python3 -B -m jobwatch.propose queue` or `proposal` | `proposals/` | offline |
| Save a decision and run the gate | `python3 -B -m jobwatch.decide`: the student typed the three decisions; Claude Code ran it once with `--check` and no decision. It records the approver as the student's name unless `--approver` says otherwise, and cannot tell who typed it | `proposals/decisions/`, once per decision ID; `proposals/decisions.jsonl`; `approved/P-ID.md`, once, only on APPROVED | the gate's rules ([gates.md](gates.md)) |
| Compare a recheck with a proposal | `python3 -B -m jobwatch.recheck` | `proposals/rechecks/`, once per run and proposal | offline |

In JS5 every step that wrote these files ran with the network blocked (`sandbox-exec ... (deny network*)`), as its log's command line shows, except the student's three decisions, typed in the student's terminal. The read-only checks ran without it: the lookup checks, the claim and packet checks, and two inline comparisons. None of them imports `jobwatch/net.py`.

## External or irreversible effects

- The live requests reach the boards' servers. They only read, but a request once sent cannot be taken back. Each needed the student's approval beforehand.
- The gate writes an approved list once and never edits it. No code withdraws it: its rollback line says to mark it superseded by hand and keep its decision receipt ([approved/P-2026-12-11-2.md](../approved/P-2026-12-11-2.md)).
- Nothing is sent to an employer or a person: the agent has no command that sends.
- Pushing this folder to GitHub publishes it, outside the agent. That is the student's step.

## What the agent may never do

REGISTER.md's never list: "It may never follow redirects or links embedded in postings, scrape outside the allow-list, log in, use credentials or cookies, submit a form, apply, email, message, or collect another person’s data." ([REGISTER.md](../REGISTER.md#never-list)). Where the code holds to it:

- [jobwatch/policy.py](../jobwatch/policy.py): "Requests: HTTPS GET only, only to the exact configured board endpoints, on two hosts", and, for a live run, writes only inside that run's folder.
- [jobwatch/lookup.py](../jobwatch/lookup.py): the lookup rule, checked for every planned address before the first request.
- [jobwatch/net.py](../jobwatch/net.py): the only module that opens a connection, and it sends GET only.

## Inherited, and not run in JS5

Three inherited commands start Claude Code (`claude -p`): `python3 -m jobwatch.js3 draft-claims` and `python3 -m jobwatch.js3 flip` (JS3) and `python3 -m jobwatch.host_session` (JS3, Chapter 8). None of them is among the commands JS5's logs record, and `transcripts/` holds no transcript, only the folder `transcripts/scripts/`.
