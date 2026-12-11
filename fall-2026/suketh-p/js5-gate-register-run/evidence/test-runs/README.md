# Test runs, in order

Each new piece of JS5 code had its tests committed first, with a saved run showing them fail (RED). The code came next, with a saved run showing the whole suite pass (GREEN). Times are EST on 2026-12-10. The lookup logs write their times in UTC: `2026-12-11T02:38:44Z` is 21:38:44 EST on Dec 10. They were first saved under `2026-12-11-*` names and renamed in `e799f3ff`.

| Log | What ran | When | Commit | Result |
|---|---|---|---|---|
| [2026-12-10-lookup-RED.txt](2026-12-10-lookup-RED.txt) | `tests/test_lookup.py`, before `jobwatch/lookup.py` existed | 21:38:44 | `7cb8c370` | fails: the module does not exist |
| [2026-12-10-lookup-GREEN.txt](2026-12-10-lookup-GREEN.txt) | whole suite, Python 3.12.7 | 21:40:55 | `5d98a1ae` | 398 tests OK |
| [2026-12-10-lookup-safety-RED.txt](2026-12-10-lookup-safety-RED.txt) | `tests/test_lookup.py` with five new safety tests, before their code | 21:42:02 | `b18e1ff4` | 4 failures, 3 errors |
| [2026-12-10-lookup-safety-GREEN.txt](2026-12-10-lookup-safety-GREEN.txt) | whole suite, Python 3.12.7 | 21:42:35 | `aa9cbbaa` | 403 tests OK |
| [2026-12-10-postingfacts-RED.txt](2026-12-10-postingfacts-RED.txt) | `tests/test_postingfacts.py` (38 tests), before `jobwatch/postingfacts.py` existed | 22:05:16 | `08740c9d` | fails: the module does not exist |
| [2026-12-10-postingfacts-GREEN.txt](2026-12-10-postingfacts-GREEN.txt) | the 38 reader tests, then the whole suite on Python 3.12.7, 3.10.19, 3.13.3 and 3.14.6 | 22:06:43 | `7e88e3f2` | 38 OK; 441 OK on each version |
| [2026-12-10-postingfacts-mutation.txt](2026-12-10-postingfacts-mutation.txt) | [mutate_postingfacts.py](mutate_postingfacts.py): each phrase in the readers' patterns removed in turn, tests rerun | 22:10:21 | code at `7e88e3f2` | every removal makes a test fail |

## Two things the history shows

**Code written ahead of its tests was taken out.**
- `jobwatch/lookup.py`: three checks (duplicate URLs, the run-ID pattern, the path guard) were written before their tests. They were removed before `5d98a1ae`, then added back test-first in `b18e1ff4` and `aa9cbbaa`.
- `jobwatch/postingfacts.py`: twice before any of its code was committed, Claude Code found that its draft held phrases no test needed. A run of the mutation script found the second set. Each time the draft was deleted, tests for those phrases were added, the RED run was repeated, and the test commit was amended. The final module was then written against the full test file.

**`08740c9d` shows two times.** Git gives its author time as 21:59:45, when the reader tests were first committed, and its commit time as 22:05:17, after the second amendment. The saved RED run is the last one, at 22:05:16.
