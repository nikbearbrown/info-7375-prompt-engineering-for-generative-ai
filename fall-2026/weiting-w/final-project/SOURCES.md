# SOURCES

## What I wrote

- `eval/my_heldout.txt` and the resulting `eval/cases/heldout_mine.json`: my own held-out
  cases, written without Claude. Claude was told not to open the file and did not.
- The October pitch, `../final-project-film/PROJECT-BRIEF.md`, which this project follows.
- Review and edits of `CONTRACT.md` and `packet/06-premortem.md` before committing them.
  I asked for Shader Graph files to be parsed, since many Unity projects use them; that
  calls on an object whose type cannot be read are listed as "Calls not checked" instead
  of guessed; and that `Animator.Play` is stated as not checked. I kept the fix rule
  (unique name within 2 edits) after questioning whether it was too strict.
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

- Accepted the fix rule (one name within 2 edits, none on a tie), because at 3 edits short
  names like `Hit` and `Run` become "close" and a wrong fix is worse than none.
- Modified the first G1 request: I refused it because code comments gave the model the
  answers; comments are now removed before sending.
- Accepted the upgraded design (Claude may choose the next step) with limits I wanted: it
  cannot stop early or change the project, and the rule driver stays the default.
- Rejected a third real project that Claude proposed, because it was a sample, not a
  complete game; I kept Chop Chop and Boss Room.
- Reviewed and approved the 15 hard-case answers before any suggester ran;
  `Use → Interact` and `Boss → no fix` are my judgment calls.
- Of 21 review findings, accepted all as genuine, chose to fix 9 and document 12, and
  corrected held-out case `input-01` after checking Unity's documentation.
- Rejected loosening the 2-edit rule after the hard-case results, because that would be
  tuning to the test.
- Modified the scope: I questioned whether the first version was too simple for a final
  project, which led to adding the hard cases and the real-project evaluation.
- Decided that the API key is never written to any file or shared with Claude; it is only
  set in my own terminal.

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
