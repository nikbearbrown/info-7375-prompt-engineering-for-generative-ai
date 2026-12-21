# STRANGER-RUN — who ran the README, and what changed

Varnika M · Final project · 2026-12-20. *Written by Claude Code. Every run below was made by Claude Code, not by
Varnika and not by a stranger.*

## Who it was

**No stranger ran this project.** Asked about 14:50 in Claude Code's question dialog, Varnika answered "No, clean clone
myself": nobody who did not help build it was available before the deadline. The brief allows this case: "If you cannot
find anyone, say so and describe how you tested from a clean clone yourself."

What follows is the clean-clone test: seven runs. **Claude Code ran them, not Varnika.** Claude Code wrote the README, so this test
shows that the commands work. It cannot show whether a person who has never seen the project can follow the README.
That is the part a stranger would have tested. Varnika's own run is the last section, and it is still empty.

## What was done

Every run was on Varnika's Mac (macOS 26.6, Apple silicon), in a temporary folder outside the repository, with a clean
environment: `env -i PATH=/usr/bin:/bin HOME=<empty folder>`. So there was no API key, no shell profile, and no `claude`
CLI on the PATH. The commands were the README's, copied as written, run from `final-project/`.

| # | Eastern time | What was tested | Result | Raw output |
|---|---|---|---|---|
| 1 | 15:22–15:23 | `git clone --depth 1` of commit `ac93bc87` (from the local repository; the folder is not on GitHub until Varnika pushes), Python 3.9.6, **with `http_proxy`/`https_proxy` set to a dead local port** so that any network call would fail | **2 of 156 tests errored.** Every other command ran; the claims check gave 12 of 14 | [1-clone-ac93bc87-py3.9-proxy-set.txt](evidence/stranger-run/1-clone-ac93bc87-py3.9-proxy-set.txt) |
| 2 | 15:24 | the same clone, without the proxy variables | 156 tests OK; controlled failure as predicted (13 s); evaluation; claims 13 of 14 (C14: links to this file, 09, 10 and `review/`, not yet written); `check_run` SUPPORTED; `gate show`, `gate status`; `trail`: nothing to audit; **`git status` empty afterwards** | [2-clone-ac93bc87-py3.9.txt](evidence/stranger-run/2-clone-ac93bc87-py3.9.txt) |
| 3 | 15:25 | **the folder alone**, as the Canvas zip will hold it (`git archive` of `final-project/` only, no sibling assignments), Python 3.9.6 | everything ran; the claims check also found the 3 links that leave the folder missing | [3-folder-alone-ac93bc87-py3.9.txt](evidence/stranger-run/3-folder-alone-ac93bc87-py3.9.txt) |
| 4 | 15:26–15:27 | the clone of run 2, **Python 3.12.14** (Homebrew) | **2 of 156 tests errored** (a different two): `OSError: [Errno 9] Bad file descriptor` in `agent/tools.py` | [4-clone-ac93bc87-py3.12.txt](evidence/stranger-run/4-clone-ac93bc87-py3.12.txt) |
| 5 | 15:30–15:31 | a new clone of commit `4d36b209` (after the changes below), Python 3.9.6 and then 3.12.14 | on both: 158 tests OK; the same controlled-failure outcome; the same evaluation; claims 13 of 14 (C14 as in run 2); `check_run` SUPPORTED; **`git status` empty after each** | [5-clone-4d36b209-py3.9-and-3.12.txt](evidence/stranger-run/5-clone-4d36b209-py3.9-and-3.12.txt) |
| 6 | 15:32 | the three proxy cases, in the clone of run 5 | see change 2 below | [6-proxy-cases-4d36b209-py3.9.txt](evidence/stranger-run/6-proxy-cases-4d36b209-py3.9.txt) |
| 7 | 15:56–15:57 | **the final code** (later commits change only documents and add this run's output): a new clone of commit `58974e6f` (after the review fixes), Python 3.9.6 and 3.12.14; then the folder alone (`git archive`), Python 3.9.6 | on all three: **166 tests OK**; the controlled failure's outcome as its README states (step 2 now fails T3 and T6); the evaluation; **claims 16 of 16**; `check_run` SUPPORTED; `gate status`; `trail`: nothing to audit. **`git status` empty** after each clone run. Alone, the 3 outside links do not resolve, as expected | [7-clone-58974e6f-py3.9-and-3.12-and-folder-alone.txt](evidence/stranger-run/7-clone-58974e6f-py3.9-and-3.12-and-folder-alone.txt) |

## Where it got stuck, and what changed

1. **Python 3.12: a real bug in the agent's network tool (run 4).** JS2's transport called `sock.settimeout` after
   Python 3.12 had already closed the socket at the end of the body. On 3.12 every live fetch would have raised an
   error. Today's live fetch ran on 3.9.6, where it does not happen. **Changed:** a failing test first (`b0d43d04`),
   then a one-line guard (`4d36b209`). The README now says which versions were tested.
   [FINDINGS.md](FINDINGS.md) F9.
2. **`http_proxy` in the shell (run 1).** Two JS2 tests talk to a small server on `127.0.0.1` through Python's default
   opener, and that opener sent them to the proxy. The agent itself ignores proxies on purpose (JS2's
   `test_a_proxy_in_the_environment_is_not_used` passed in run 1). **Changed:** the README says to set
   `no_proxy=127.0.0.1,localhost` when `http_proxy` is set. With that setting the two tests pass; `https_proxy` alone
   does not affect them (re-checked at 15:32 in the clone of run 5:
   [6-proxy-cases-4d36b209-py3.9.txt](evidence/stranger-run/6-proxy-cases-4d36b209-py3.9.txt)). The tests themselves
   were not changed. *The first try of that re-check was wrong: the shell loop passed both variables as one word, so
   `no_proxy` was never set and the test failed. That output was overwritten by the corrected run; the mistake was
   Claude Code's script, not the project.*
3. **Links that leave the folder (run 3).** The README said that links starting with `../` point to "Varnika's earlier
   assignments". They do not: the only three point to `../final-project-film/`. **Changed:** the README sentence, and
   claim C14 now counts links inside the folder separately from these three, so the claims check means the same thing
   in the repository and in the zip.
4. **Output files.** The README did not say which commands rewrite files. **Changed:** it now names them. Runs 2 and 5
   show that they rewrite them with the same content: `git status` was empty afterwards.

## What this does not show

- **A person following the README.** Every run was made by the agent that wrote it.
- **Another machine.** One Mac, one user account. Not tested: Linux, Windows, an Intel Mac, any Python other than
  3.9.6 and 3.12.14.
- **The clone URL in the README.** The runs cloned the local repository. The GitHub clone can only be tried after
  Varnika pushes.
- **The live commands.** Runs 1–7 made no fetch, no `decide` and no `apply`. The live fetch of the day was the
  one at 15:04, run by Claude Code; Varnika did not watch it ([packet/07-evidence.md](packet/07-evidence.md), C).

## Varnika's own clean-clone run

*(To be filled in by Varnika, if she runs it. Suggested: after pushing, in a new terminal window.)*

```bash
cd /tmp && git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git v-check
cd v-check/fall-2026/varnika-m/final-project
python3 -m unittest discover -s tests -t .
python3 -m final.controlled_failure
python3 -m final.evaluate 2026-12-20T200432Z
python3 -m final.claims
git status --short          # expect no output
```

- Date and time:
- Where I got stuck:
- What I changed:
