# 06 — Premortem

Written before any code in `stringwatch/` was committed. The commit that adds this file
must come before the commit that adds the checker; `git log --reverse -- .` shows it. If
it does not, everything below is hindsight and should be read that way.

## The failure I predict and will trigger on purpose

**Claude suggests a fix that sounds right and does not exist in the project.**

Given `animator.SetTrigger("Hut")`, the controller defines both `Hit` and `Hurt`. A model
asked "what did the author mean?" will not say "I can't tell". It will pick one, or invent
something natural like `Hurting` or `TakeHit`. In a report, `Hut -> Hurting` looks exactly
as trustworthy as `Jmup -> Jump`. A programmer who accepts it types a second wrong name,
and Unity again says nothing.

This is the failure my October pitch was about: the model's recollection of Unity is not
the project. It is the one I most expect, because it needs no bug in my code. It only
needs the model to behave like a model.

**How I will trigger it.** A saved model answer (`--suggester replay`) that maps `Hut` to
`Hurting`, a plausible name that `Player.controller` does not define. Replaying a saved
answer makes the trigger repeatable; a live call may or may not invent a name on the day.
If the live model does invent one during the evaluation, that run is saved as well.

**The independent check that should catch it.** `suggest.verify_fix` looks the suggested
name up in the index built from the project's own files. It does not ask the model and
does not trust the suggester. If the name is not defined for that kind, the fix is
dropped, the finding keeps `fix: null`, and the rejected suggestion is written to the
report and the trace.

**What recovery looks like.** The report shows `Hut` as an error with no single fix, plus
the rejected suggestion and why. I review it at G2, and only then is the report marked
reviewed.

**What would mean my prediction was wrong.** The invented fix reaches `report.md` as a
suggested fix. That would mean the verifier is not on every path from a suggester to a
finding.

## Two more I expect, not triggered on purpose

1. **False alarms from code the scanner misreads.** A string that only looks like a
   reference, such as a `Debug.Log` message or a commented-out line. The deliberate
   failure cases fail-03 and fail-04 exist for this.
2. **The approval covers something other than what is sent.** I approve G1 for one set of
   snippets, edit a script, and the next run sends the new snippet under the old
   approval. The fingerprint check is meant to stop this; a test will try it.

## What this premortem cannot see

It is written by someone who knows the fixture. A real Unity project has names defined in
places this version does not parse (Shader Graph files, prefabs, `const string` fields),
and failures from those will not show up in a fixture I wrote myself.
