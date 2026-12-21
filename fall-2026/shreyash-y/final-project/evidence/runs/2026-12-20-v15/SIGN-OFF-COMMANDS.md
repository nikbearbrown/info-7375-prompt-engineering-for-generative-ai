# Commands for Shreyash's own check of v1.4 and v1.5 (2026-12-20)

Written by Claude Code at his request, item 3 of his message of 23:17 EST
([../../../inputs/v15-request-2026-12-20.md](../../../inputs/v15-request-2026-12-20.md)): "Give me exact commands to
personally verify v1.4 and the new fixes. Wait for my actual results before recording my sign-off." **Nothing in this
file is his result.** His v1.5 sign-off is recorded only from what he reports after running these himself.

Run each command in a terminal of your own, from the project folder (`fall-2026/shreyash-y/final-project` in the
clone). Commands 7 and 8 need `--out` folders that do not exist yet.

| # | Command | What it checks | What it should print |
|---|---|---|---|
| 1 | `git log --oneline -1` | The version you are signing | A line with the commit's hash and `FP-CP78` (or a later FP-CP number, if one was added after this file) |
| 2 | `git diff --stat 8efab339 HEAD -- mcpfw` | What changed in the firewall since v1.4 was pushed | `mcpfw/engine.py` only |
| 3 | `git diff 8efab339 HEAD -- mcpfw` | The change itself, to read | The `overwrite_existing` rule in `_evaluate`, the `replaces` line in `_gate`, `_existing_file`, and the deferral stop in `_finish` |
| 4 | `python3 -m unittest discover -s tests` | The whole suite | `Ran 161 tests`, then `OK` |
| 5 | `python3 -m unittest -v tests.test_contract.ExactAnswers tests.test_contract.OverwriteApproval tests.test_contract.DeferEndsSession` | v1.4's fix (seven tests) and v1.5's two changes (eight tests) | Fifteen lines ending in `ok`, then `Ran 15 tests` and `OK` |
| 6 | `python3 evidence/known-limits/show_new_limits.py` | Known limits L12 to L15, on the firewall's own code | Its last line: `All four show exactly as documented in README.md: L12 and L15 open, L13 fixed in v1.4, L14 in v1.5.` |
| 7 | `python3 -m evals.run --set dev --mode scripted --out /tmp/mcpfw-signoff-dev` | The 21 development scenarios | Every line ends `as expected`, and the summary says `Runs not as expected: none` |
| 8 | `python3 -m evals.controlled_failure --out /tmp/mcpfw-signoff-cf` | The controlled failure, two agents and one approval | It ends with `all clear: one approval, one message` |

**What these commands do not check:** a person approving an overwrite at the review terminal (no one has done that on
v1.5); a file changed between the firewall's check and the write itself; the held-out set (the same as in the stranger
run, [3-offline-path-v15.txt](3-offline-path-v15.txt)); any live model.

**What to send back, in your own words** (paste what a command printed if it differs from the table):

```
V1.5 SIGN-OFF
Ran (which commands, and what each printed):
Not checked:
Signed or withheld, and why (name, date):
```

**He ran them** between about 23:30 and 23:33 EST and sent his sign-off at 23:33 EST: [../../../inputs/v15-signoff-2026-12-20.md](../../../inputs/v15-signoff-2026-12-20.md).
