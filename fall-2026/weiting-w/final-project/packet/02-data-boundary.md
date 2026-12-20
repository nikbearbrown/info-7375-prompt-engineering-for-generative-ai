# 02 — Data boundary

Labels follow the course policy: public, synthetic, internal, personal, unknown.

| source / file | label | read or written | retention and deletion |
|---|---|---|---|
| `fixtures/base_project/`, `fixtures/demo_project/` | synthetic, written for this project | read | kept in the repository |
| `eval/cases/*.json` (37 cases written with Claude) | synthetic | read by `eval/run_eval.py` | kept; never edited to make a case pass (CONTRACT.md §10) |
| `eval/my_heldout.txt`, `eval/cases/heldout_mine.json` | synthetic, written by me alone | read | kept; Claude was told not to open `my_heldout.txt` |
| a user's Unity project | internal to that user | read only: `.cs`, `.controller`, `.shader`, `.inputactions`, `TagManager.asset` | never copied or kept by the tool, except the lines quoted in `out/` |
| `out/report.*`, `out/trace.jsonl`, `out/g*-*.json` | same label as the project they came from | written | the user's to delete; `out/` is in `.gitignore` |
| lines sent to Claude (`--suggester claude` only) | same label as the project | sent to `api.anthropic.com` after G1 | kept by Anthropic under its API terms; not controlled by this tool |
| script paths and counts sent to Claude (`--driver claude` only) | same label as the project | sent each step; no code | kept by Anthropic under its API terms |
| `ANTHROPIC_API_KEY` | secret | read from the environment | never written to any file or log |
| `evidence/` | synthetic: produced from the fixtures | written once, kept | kept as the record |

**What leaves the machine.** Only in `claude` mode, only after G1, and only what G1
showed: for each unresolved name, its kind, the name, the one line of code, and the names
the project defines for that kind. File paths are not sent with the code. With `--driver claude`, the
driver is sent relative script paths and counts, never code
(`test_the_driver_is_sent_no_code`).

**Personal data.** None. No persona and no real person appear in the fixtures or cases.
My own game's code is not in this repository.

## Links out of this document

- `../stringwatch/claude.py` -- contains `The exact data that would leave the machine. G1 fingerprints this list.`
- `../.gitignore` -- contains `out/`
