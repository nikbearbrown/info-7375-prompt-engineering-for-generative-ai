# Stranger run (T7.3)

On Dec 18, 2026, Harshit ran Agent Proving Ground on his own Mac, following the README, with Tushar's help at the API key step. He is a Northeastern student who did not help build the project and had no context about it. Tushar sat beside him. Harshit gave Tushar permission to name him in this public write-up.

**Labels**, as in [docs/07](docs/07-evidence.md):
- **model output:** the one run of task 001 with `claude-haiku-5-5`, run `20261219T041451Z-c860c163` (the run ID is in UTC, so it reads Dec 19)
- **human observation:** Harshit answered the gate; Tushar's notes of where Harshit got stuck and of what he said
- **fixture output:** demo.sh's checks, build and cluster creation, and `apg show`

## The machine

Tool versions come from demo.sh's prerequisite check ([demo transcript](evidence/stranger-run/20261218-stranger-demo.txt)). Go, Docker and kubectl differ from the tested versions.

| | Harshit's Mac | Tested version ([README](README.md#1-install-the-tools)) |
|---|---|---|
| macOS | 26.3.3, arm64 | 27.2.1, arm64 |
| Go | 1.27.5 | 1.27.3 |
| Docker | 29.1.3 (client and server) | engine 29.7.2 |
| kind | 0.33.0 | 0.33.0 |
| kubectl | 1.38.0 | 1.37.2 |

## What he did

He followed the README. Tushar helped only at the API key step.

1. **Set the API key** (README step 2). This is where he got stuck ([below](#where-he-got-stuck-the-api-key)).
2. **Got the code** with the README's step 3 `git clone`, from GitHub. At the time, main was at `5e7d3ba`, so he followed the README of that commit.
3. **Ran `./demo.sh`.** This was a true first run on his Mac:
   - Go downloaded the module dependencies and built `bin/apg`.
   - `apg-sandbox:dev` was not found, so demo.sh built it. The build pulled the pinned Python base image, and no step came from the cache.
   - Cluster `apg` was not found, so kind created it. The node reported `podPidsLimit: 256`.
   - demo.sh loaded the image into the cluster and ran task 001.
   - kind's output does not show whether it downloaded the node image or already had it.
4. **Answered the gate.** The gate showed the diff (`divide` changed from `a // b` to `a / b`), `check: passed (exit code 0)` and `verdict: PASS`. He typed `approve`. Result:

   ```
   001  PASS  steps=4  reason=check_passed  gate=approved  trace=traces/20261219T041451Z-c860c163.json
   ```

5. **Ran `./bin/apg show 20261219T041451Z-c860c163`.** It printed the four steps: list the files, read `calc/ops.py`, read `tests/test_ops.py`, write `calc/ops.py`. Other details it printed:
   - the run took 30.7 s, with 5,656 tokens at an estimated cost of $0.00074
   - the gate was `approved (interactive)`
   - the recheck hash matched the diff shown

**Evidence:**
- [evidence/stranger-run/20261218-stranger-demo.txt](evidence/stranger-run/20261218-stranger-demo.txt): the `./demo.sh` session
- [evidence/stranger-run/20261218-stranger-show.txt](evidence/stranger-run/20261218-stranger-show.txt): the `apg show` output
- the trace, [evidence/traces/20261219T041451Z-c860c163.json](evidence/traces/20261219T041451Z-c860c163.json). It decodes under the strict v1 decoder (`TestEvidenceTraces`, run Dec 18, 2026).
- the approved patch, [evidence/patches/20261219T041451Z-c860c163.approved.patch](evidence/patches/20261219T041451Z-c860c163.approved.patch). Its SHA-256, `cbdbe61d2d21943c509b3222d45779dd5492255c4ff61a162d7216ae86ae9850`, equals the trace's `gate.diff_sha256` (checked Dec 18, 2026).

Tushar copied both transcripts from Harshit's terminal and pasted them through the claude.ai chat, so their whitespace may differ from the terminal. Their headers say so too. On Dec 19, 2026 the shell prompt, which showed his user name and machine name, was removed from both; the commands and their output are unchanged.

## Where he got stuck: the API key

**Human observation** (Tushar's account).

The Console shows the new key next to an example command. Harshit copied the command along with the key. His export line held the key followed by `ant messages create --model ...`, and zsh printed:

```
export: not valid in this context: --model
```

Tushar helped:
1. He had Harshit print his last commands with the key masked (`fc -ln -5` piped to `sed`).
2. They found the extra text in the export line.
3. Harshit retyped the export with only the key.

demo.sh then reported `ANTHROPIC_API_KEY is set (value not shown)`.

The saved evidence leaves out the failed export line and the history output, because both contained the key.

## His answers

Tushar asked three questions. Below is a paraphrase of Tushar's notes of Harshit's answers; his exact words are not published.

1. **What does this project do?** He described it as a tool for checking how well an agent performs when it runs in a sandbox.
2. **What confused you?** He said he understood the project, but would not know how to run his own tasks with his own agent, because there is no easy way to do that, such as a frontend or UI.
3. **What would you change in the README?** He said the README was good and clear, and suggested no change.

## What was not recorded

- **Start and end times.** The time a first run takes is still unmeasured. The 30.7 s from `apg show` covers only the `apg run` of task 001, not the builds or the cluster creation.
- **What he looked at before typing `approve`.**

## What changed because of this run

- **README, step 2 "Get an API key":** it now says that the Console shows the key next to an example command, so you copy only the key (it starts with `sk-ant-`). It also gives a check, `echo ${#ANTHROPIC_API_KEY}`. That prints the key's length, not the key, and `0` means the key is not set. Nobody has followed the changed step yet.
- **Not fixed: running your own tasks with your own agent** (his answer 2). There is still no easy way to do this, and there is no frontend. This is deferred until after submission: [docs/10, section 3](docs/10-transfer-reflection.md#3-my-decision--narrow).
