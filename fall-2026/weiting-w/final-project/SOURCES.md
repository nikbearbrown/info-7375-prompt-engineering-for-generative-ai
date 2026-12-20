# SOURCES

## What I wrote

- `eval/my_heldout.txt` and the resulting `eval/cases/heldout_mine.json`: my own held-out
  cases, written without Claude. Claude was told not to open the file and did not.
- The October pitch, `../final-project-film/PROJECT-BRIEF.md`, which this project follows.
- Review and edits of `CONTRACT.md` and `packet/06-premortem.md` before committing them.
  > **[Weiting: list what you changed in the Claude draft, or write "accepted as drafted".]**
- The decisions at gates G1 and G2, the sign-off, and the ship / narrow / defer / stop
  decision.

## What Claude (Opus 5.5, in Claude Code) contributed

- The 37 cases in `eval/build_cases.py`, the dev/held-out split, and `eval/convert_mine.py`.
- First drafts of `CONTRACT.md` and every packet document.
- All code in `stringwatch/`, `tests/`, `eval/run_eval.py` and `packet/linkcheck.py`.
- The synthetic fixtures in `fixtures/`.
- The 15 hard cases in `eval/build_hard_cases.py`; I reviewed and approved their answers
  before any suggester ran on them (`Use → Interact` and `Boss → no fix` are my calls).
- `eval/real_project.py` and the choice of the two real projects; I asked for complete
  projects, not samples, and dropped a third that was not one.

## Accepted, modified, rejected

> **[Weiting: fill in from your own review. Examples of the kind of line that counts:
> "Accepted the fix rule (≤2 edits, null on a tie) because…", "Rejected …", "Changed …".]**

## Reused from my own earlier work

- `packet/linkcheck.py` is a shortened version of my JS5 `packet/linkcheck.py`.
- The single `Policy` object for every read, write and request, and a budget in a config
  file with no flag to raise it, follow my JS2 `agent/policy.py` and `config/budget.json`.
- Approvals bound by a SHA-256 fingerprint follow my JS5 approval gate.

## Third-party

- Python standard library (PSF License). `pytest` (MIT) for tests only.
- Anthropic Messages API, only with `--suggester claude`, under Anthropic's API terms.
- Real projects, fetched at run time and not included here: Chop Chop
  (`UnityTechnologies/open-project-1`, Apache-2.0) and Boss Room
  (`Unity-Technologies/com.unity.multiplayer.samples.coop`, Unity Companion License).
  Only file names, line numbers and string names from them appear in
  `eval/results/real-project.json`.
- Unity file formats (`.controller`, `TagManager.asset`, `.shader`, `.inputactions`) are
  described from Unity's documentation; no Unity code or assets are included.
