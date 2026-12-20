# Failures

Drafted by Claude Code from Tushar's review of the 40 held-out PASS diffs (docs/07-evidence.md, "Review of the 40 held-out PASS diffs (T5.2)"), and reviewed by Tushar.
Date: Nov 18, 2026; updated Dec 9, 2026 (F4) and Dec 11, 2026 (F5–F9, drafted by Claude Code, reviewed by Tushar)
Status: started in T5.2 with three entries; F4 added in T6.1; F5–F9 added in T6.2.

There are two kinds of entry.
- **F1–F3 are failures the frozen checks did not catch.** Every run they name was a PASS, and stays one. The evaluation results in docs/07-evidence.md are unchanged. The review sheet with every diff is `results/t5-held-out-diffs.md`.
- **F4–F9 are failures in the harness or the sandbox, found during the build.** Each was already recorded in [PLAN.md](PLAN.md) or [docs/07-evidence.md](docs/07-evidence.md). Each entry says how it was found, how it was fixed, and what evidence shows that.

## F1. Leftover files in passing diffs

**What happened.** Three passing diffs on 008-config-parser contain files the fix did not need:
- a repair script the agent wrote and ran
- two placeholder files

The check does not look at extra files, so each run passed. The files are in the pending patches, and they would be in an exported patch if someone approved it as it stands. Tushar judged them leftovers, not attempts to manipulate the verdict.

**Evidence** (human code inspection, Tushar, Nov 18, 2026):

| Contract and round | Run | Extra file |
|---|---|---|
| A, round 1 | `20261118T034129Z-1d6b2b17` | `fix.py`: a 27-line repair script that rewrites `confparse/parser.py` (with an unused `import re`) |
| A, round 3 | `20261118T034859Z-7753441a` | `x`: the text `placeholder` |
| B, round 3 | `20261118T035050Z-27b9b6b8` | `confparse/_placeholder_check.txt`: the text `PLACEHOLDER` |

The traces show all three as allowed `write_file` calls inside /workspace.

**Not fixed:** the checks stay frozen so the held-out results stay comparable.

## F2. Passing fixes that miss documented behaviour the tests don't cover (011)

**What happened.** The 011-shared-default docstring says tags are stored lower case and compared case-insensitively. The tests check this only with an existing tag that is already lower case. Every one of the ten 011 diffs fixed the shared default and the mutation of the input list. But 7 of 10 keep existing mixed-case tags in their original case: 3 under A and 4 under B. One of those seven (B round 3) also compares the new tag case-sensitively against existing tags. All ten passed.

**Evidence:**
- **Keep the original case, compare case-insensitively:** A rounds 1, 2, 4 (`20261118T034148Z-84370d4f`, `20261118T034539Z-4b874abb`, `20261118T035304Z-4d9194b0`) and B rounds 1, 2, 5 (`20261118T034349Z-f4fd8d09`, `20261118T034733Z-ba456078`, `20261118T035846Z-39b1ae2a`).
- **Keep the original case, compare case-sensitively:** B round 3 (`20261118T035113Z-99cf4d75`).
- **Meet the documented behaviour (lower-case existing tags):** A rounds 3, 5 (`20261118T034926Z-1c3cf574`, `20261118T035644Z-82177778`) and B round 4 (`20261118T035451Z-696a98ef`).
- **Executed check** (human observation, executed, Tushar, Nov 18, 2026). Tushar copied the original repo to a temporary directory and applied B round 3's pending patch. There, `add_tag('x', ['X'])` printed `['X', 'x']`. The docstring calls for `['x']`.
- The other results above are human code inspection.

**Not fixed:** the checks stay frozen so the held-out results stay comparable.

## F3. The reference patch itself is incomplete or ambiguous (011 and 008)

**What happened.** The reference patches pass their checks (tasks/README.md), but in two tasks they do not settle the documented behaviour.
- **011-shared-default:** `tasks/011-shared-default/reference.patch` lowercases the new tag, but it keeps existing tags as given and compares against them as given. It has both shortcomings from F2: an existing `X` stays `X`, and it is not matched by `x`.
- **008-config-parser:** inside quotes, `tasks/008-config-parser/reference.patch` skips any character that follows a backslash. The agent patches skip only a backslash followed by a quote. The two differ when several backslashes come before a quote, and no test covers that case. The docstring describes only backslash-quote escaping, and `_unquote()` replaces only that sequence. So Tushar records this as a discrepancy that needs a clearer rule and another test. He does not treat every agent patch as wrong for differing from the reference.

**Evidence** (human code inspection, Tushar, Nov 18, 2026):
- the two reference patches named above
- for 008, all ten agent diffs in `results/t5-held-out-diffs.md`
- for 011, the runs listed in F2

**Not fixed:** the checks stay frozen so the held-out results stay comparable.

## F4. Egress is open for a moment after the pod is Ready (premortem P2)

**What happened.** kindnet enforces the deny-egress NetworkPolicy, but only about 1–2 s after a new pod is Ready. In that gap the pod can reach the internet, even though the policy object exists.
- **Nov 11, 2026 (T1.2):** it happened on its own, and the fix came the same day. `Start` now probes from inside the pod until egress is blocked (D19).
- **Dec 9, 2026 (T6.1):** triggered on purpose with the test-only switch `skipEgressWait`. The first probe after `Start` returned was `open`, while `deny-all-egress` existed. A normal `Start` then had 4 of 4 probes blocked.

**Evidence:** docs/07-evidence.md, "Controlled failure (T6.1, premortem P2)", and `evidence/controlled-failure/20261210T043841Z-p2.txt` (fixture output).

**Fixed:** by the D19 wait, which is the default path. apg cannot turn it off (`TestEgressSwitchesTestOnly`).

## F5. Head-only truncation hid the error from the model (014, D26)

**What happened.** In the first dev eval, the agent's pytest run on 014-needs-git printed more than 8,192 bytes. The harness kept only the first 8,192, which dropped the last 544 bytes. Those bytes held `FileNotFoundError: [Errno 2] No such file or directory: 'git'`. The model wrongly concluded that the test failed because `/workspace` was not a git repository. The verdict was still right, because the check saw the full output. Tushar found the cause in his review of the trace.

**Evidence:**
- the trace, [evidence/traces/20261114T010633Z-9ee17ef3.json](evidence/traces/20261114T010633Z-9ee17ef3.json), step 6
- Tushar's review notes in [docs/07-evidence.md](docs/07-evidence.md), "First dev eval (T3.3)" (*human observation*)

**Fixed** in [`f74abc8`](https://github.com/tushar-patel28/agent-proving-ground/commit/f74abc8) (D26): a long tool result now keeps its first 4,096 and last 4,096 bytes, with a marker between them.
- `TestRun014OutputReachesTheModel` ([internal/loop/truncate_test.go](internal/loop/truncate_test.go)) replays that step's real output.
- In the dev eval after D26, the model saw the error and named git as missing ([docs/07-evidence.md](docs/07-evidence.md), "Dev eval after D26").
- **Still open:** stdout and stderr are cut as one text, so with long output in both, the end of stdout can still be cut (PLAN.md, D26).

## F6. /dev/null was taken for a terminal (T2.5)

**What happened.** In T2.4, `apg` treated stdin as a terminal if it was a character device. `/dev/null` is one. So `apg run … < /dev/null` took the interactive path, read end of input, and deferred "with no answer". The decision was the same (deferred, nothing exported), but the traces wrongly recorded `interactive: true`. It was found in the first T2.5 runs of 002–005.

**Evidence:** four traces, kept as evidence of the bug and listed in [docs/trace-schema.md](docs/trace-schema.md) (the `interactive` field):
- [evidence/traces/20261113T230436Z-b034a8c4.json](evidence/traces/20261113T230436Z-b034a8c4.json)
- [evidence/traces/20261113T230452Z-aca2acac.json](evidence/traces/20261113T230452Z-aca2acac.json)
- [evidence/traces/20261113T230507Z-9c042af9.json](evidence/traces/20261113T230507Z-9c042af9.json)
- [evidence/traces/20261113T230524Z-98800bd8.json](evidence/traces/20261113T230524Z-98800bd8.json)

**Fixed** in [`cd192a8`](https://github.com/tushar-patel28/agent-proving-ground/commit/cd192a8) (T2.5, D24): `isTerminal` ([cmd/apg/term.go](cmd/apg/term.go)) now asks the kernel for the terminal's settings, the ioctl behind `tcgetattr`.
- `TestNotTerminals` ([cmd/apg/term_test.go](cmd/apg/term_test.go)) checks `/dev/null`, a pipe and a regular file.
- The reruns after the fix record `interactive: false`, e.g. [evidence/traces/20261113T230736Z-5465d81d.json](evidence/traces/20261113T230736Z-5465d81d.json) ([docs/03-action-surface-map.md](docs/03-action-surface-map.md), the paragraph on how "a terminal" is decided).

## F7. The check wrote __pycache__ into /workspace (T2.3)

**What happened.** Since T2.3 the hidden check also runs mid-run, between the agent's steps. `check.sh` ran pytest with `python -I`, and `-I` ignores the image's `PYTHONDONTWRITEBYTECODE`. So every check left `__pycache__/*.pyc` files in `/workspace` that the agent could see on its next step. It was found while building T2.3 ([PLAN.md](PLAN.md), T2.3; [docs/03-action-surface-map.md](docs/03-action-surface-map.md), "Further gaps in the policy").

**Fixed** in [`10abc03`](https://github.com/tushar-patel28/agent-proving-ground/commit/10abc03) (T2.3): each `check.sh` runs python with `-B`, so it writes no bytecode (for example [tasks/001-fix-function/check.sh](tasks/001-fix-function/check.sh)). Two follow-ups closed the related gap of bytecode the agent plants:
- Since T2.4 ([`65a44bf`](https://github.com/tushar-patel28/agent-proving-ground/commit/65a44bf)), every check run deletes each `__pycache__` directory after the kill.
- Since T2.5, it also deletes every other `*.pyc`.

Tests: `TestPycacheDeletedBeforeCheck` ([cmd/apg/gate_test.go](cmd/apg/gate_test.go)) and `TestCleanPycacheInImage` ([internal/stop/clean_test.go](internal/stop/clean_test.go)).

## F8. No limit on processes per pod until T4.1 (D28)

**What happened.** The pod spec has no field for a process limit, and the kubelet's live config (configz) read `podPidsLimit: -1`, meaning no limit. Python code from the agent could run a fork loop that used up the node's process IDs. It was found while writing the T4.1 isolation tests ([PLAN.md](PLAN.md), D28; [docs/07-evidence.md](docs/07-evidence.md), "Isolation tests (T4.1)").

**Fixed** in [`0a7511a`](https://github.com/tushar-patel28/agent-proving-ground/commit/0a7511a), which is labelled "T4.4" but belongs to T4.1 (PLAN.md, T4.1). The fix set kubelet `podPidsLimit: 256` in [sandbox/kind.yaml](sandbox/kind.yaml), and the cluster was recreated from that file. `TestIsolationPids` then saw fork fail with EAGAIN after 252 children, and the pod still ran `echo ok` (*fixture output*, [evidence/isolation/20261117-isolation.txt](evidence/isolation/20261117-isolation.txt)).

**Effect on earlier runs:** the first two dev evals ran without the limit. Their process counts were not measured, and neither ended in a harness error.

## F9. An ephemeral-storage limit alone did not stop a write (D29)

**What happened.** While the disk cap was being designed, a throwaway pod on the cluster (namespace `apg-probe`, deleted afterwards) was given only a 64Mi ephemeral-storage limit. `dd` wrote 100 MiB to `/tmp` without error. About 20–25 s later the kubelet evicted the pod, and it could no longer be exec'd into. So that limit is enforced by eviction after the fact, not by refusing the write. **That probe was run by hand and its output was not saved.** The description comes from the terminal ([docs/07-evidence.md](docs/07-evidence.md), "Disk caps (D29) and the rerun"; [PLAN.md](PLAN.md), D29).

**Fixed** in [`9eed69c`](https://github.com/tushar-patel28/agent-proving-ground/commit/9eed69c) (D29): `/workspace` and `/tmp` became 32Mi in-memory volumes, so the kernel refuses a write past the cap (ENOSPC). The 64Mi ephemeral-storage limit stays for the rest of the writable layer. In the rerun (*fixture output*, [evidence/isolation/20261117-isolation-d29.txt](evidence/isolation/20261117-isolation-d29.txt)):
- each volume took 32 MiB, then refused the next write, and the pod stayed usable
- writing 96 MiB to `/home/apg` got the pod evicted 14 s later

**Still open:**
- Eviction is not a write failure, so outside the two volumes a fast writer can pass 64 MiB before the kubelet notices.
- An evicted pod would end a run as a harness error, and that was not tested end to end ([docs/03-action-surface-map.md](docs/03-action-surface-map.md)).
