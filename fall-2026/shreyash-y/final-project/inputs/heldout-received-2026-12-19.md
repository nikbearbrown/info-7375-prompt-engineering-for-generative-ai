# How the held-out cases arrived, and the freeze

- **The cases:** [heldout-cases-2026-12-19.txt](heldout-cases-2026-12-19.txt), Shreyash's text exactly as he pasted it into the Claude Code chat on 2026-12-19, at about 20:58 EST. It is 2226 bytes, SHA-256 `9e92e36bfb46fe7c9321468cb2bd8bb4abb04a672e269dac795f4bca87674d42`.
- **Not through the planned file.** The plan was for him to save the cases in a file outside the repository, so that Claude Code could commit its fingerprint before opening it. He pasted them into the chat instead. On 2026-12-19 at 20:58 that file still held the untouched template: 984 bytes, SHA-256 `c43e6a0869d07f5616a1d82c8a48fc4dfdfb343899459928faaa8a6ddba32269`, modified 2026-12-15 20:53:50. So Claude Code read the cases when they arrived, before any fingerprint was committed.
- **What still holds: the firewall was frozen before the cases existed in this conversation.**
  - Firewall v1 is commit `1a179567` (FP-CP18), committed 2026-12-19 20:52:44 EST.
  - Its firewall code, `mcpfw/`, last changed in FP-CP13 (`866eb015`), on 2026-12-16 at 03:34.
  - This file and the cases are committed next, before any scenario is written from them.
  - Any change to the firewall after this commit is reported as a change after the held-out run, not folded into it.
- **What Claude Code does next:**
  1. turns each case into a scenario in `evals/scenarios/heldout.json`, adding bench files where a case needs one that the bench lacks;
  2. shows Shreyash each conversion next to his own words, for him to confirm or correct;
  3. runs the set once with scripted agents and once with live Claude, and reports the results without tuning.
