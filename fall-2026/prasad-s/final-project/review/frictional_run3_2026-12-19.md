# Frictional review

Missing or inaccessible evidence does not imply an absence of learning. This report does not assign grades or scores.

Created: 2026\-12\-20T00\:21\:50\+00\:00
Skill version: 0\.2\.0

Target kind: folder
Files seen in bounded scan: 375
Snapshot scope: Working directory; may differ from Git HEAD\.
Report for: the student

## Next steps

### P2 — clarity and traceability

- CONTRIBUTIONS\.md\: fill in the 7 blank template field\(s\), or write why one does not apply\. (where: CONTRIBUTIONS\.md; from: contributions\-log)
  - How you will know it worked: Rerun the audit\: contributions\-log shows 7 of 7 fields filled\.
- Add a LICENSE file at the top of the project, so others know how they may reuse it \(ask your instructor which licence the course expects\)\. (where: LICENSE; from: documentation\-licensing)
  - How you will know it worked: Rerun the audit\: documentation\-licensing finds a root LICENSE\.
- Fill in the after\-run section for 15 prediction\(s\)\: what actually happened and how it differed\. (where: PREDICTIONS\.md; from: prediction\-log)
  - How you will know it worked: Rerun the audit\: after\-run notes filled in 23 of 23\.
- Under “Checks that failed and subsequent revision”, record a check that failed and what you changed, or say that none failed and which checks you ran\. (where: VERIFICATION\.md; from: verification\-notes)
  - How you will know it worked: Rerun the audit\: verification\-notes shows that field filled\.
- VERIFICATION\.md\: fill in the 11 blank template field\(s\), or write why one does not apply\. (where: VERIFICATION\.md; from: verification\-notes)
  - How you will know it worked: Rerun the audit\: verification\-notes shows 11 of 11 fields filled\.


## Container run

Not run. Add --run to install and run the project in a fresh Linux container.

## Frictional components (GLP)

Evidence for a component is not a measure of it. No GLP score is computed.

| Component | Status | Sources checked | Note |
|---|---|---|---|
| Y1 Temporal engagement pattern | Needs course data (not in a code repository) | temporal\-engagement: No evidence in the supplied material | Needs time on task by item difficulty from the course, for example Canvas\. Commit times are not time on task\. |
| Y2 Error trajectory coherence | Evidence recorded | test\-history: No evidence in the supplied material; error\-trajectory: No evidence in the supplied material; verification\-notes: Reported; log\-rubric\-rows: Reported | From tests run at each commit \(\-\-run\-history\), failed checks in VERIFICATION\.md and the friction\-and\-response rows of FRICTIONAL\.md\. Whether errors follow the concept's structure needs a reader\. |
| Y3 Cross\-context transfer | Needs course data (not in a code repository) | transfer: No evidence in the supplied material | Needs near and far transfer items given by the course\. |
| Y4 Uncertainty calibration | Evidence recorded | prediction\-log: Reported; calibration: No evidence in the supplied material | From the student's own numeric predictions in PREDICTIONS\.md, or supplied quiz confidence data\. |
| Y5 Social knowledge texture | Evidence recorded | log\-rubric\-rows: Reported; process\-log: Reported; log\-commit\-consistency: Reported | FRICTIONAL\.md shows where texture can appear\. Coding personal encounter, below\-surface engagement, productive uncertainty and change over time is a reader's interpretation, recorded separately\. |
| Y6 Retrieval strength decay | Needs course data (not in a code repository) | retrieval: No evidence in the supplied material | Needs spaced retrieval quizzes from the course\. |
| Y7 Scaffolding response curve | Needs course data (not in a code repository) | scaffolding: No evidence in the supplied material | Needs hint\-level experiments from the course\. |

## Dimension status

- purpose\-scope (artifact): Reported
- outside\-in\-workflow (artifact): Not assessed
- scientific\-validity (artifact): Reported
- data\-evaluation (artifact): Not assessed
- reproducibility (artifact): Reported
- correctness (artifact): Not assessed
- architecture (artifact): Not assessed
- verification (artifact): Reported
- safety\-security (artifact): Not assessed
- documentation\-licensing (artifact): Reported
- commit\-history (process): Reported
- push\-timeline (process): No evidence in the supplied material
- install\-test (process): No evidence in the supplied material
- run\-check (process): No evidence in the supplied material
- test\-history (process): No evidence in the supplied material
- serve\-check (process): No evidence in the supplied material
- readme\-completeness (process): Reported
- naming\-conventions (process): Reported
- repo\-hygiene (process): Reported
- template\-delta (process): No evidence in the supplied material
- contribution\-distribution (process): Reported
- process\-log (process): Reported
- log\-rubric\-rows (process): Reported
- log\-commit\-consistency (process): Reported
- prediction\-log (process): Reported
- verification\-notes (process): Reported
- contributions\-log (process): Reported
- verification\-record (process): No evidence in the supplied material
- error\-trajectory (process): No evidence in the supplied material
- temporal\-engagement (process): No evidence in the supplied material
- transfer (process): No evidence in the supplied material
- calibration (process): No evidence in the supplied material
- retrieval (process): No evidence in the supplied material
- scaffolding (process): No evidence in the supplied material

## Observed facts

### purpose\-scope

- 375 regular files inventoried; caps, skips and inaccessible entries are recorded in target metadata\. (locator: STEM static intake)
  - Alternative explanation: The project may document its intended outcome outside conventional README or documentation paths\.
- Looked for a root README and setup/test cues in common documentation; did not validate the instructions\. (locator: STEM static intake)
  - Alternative explanation: The project may document its intended outcome outside conventional README or documentation paths\.
- Documentation candidate\. (locator: README\.md)
  - Alternative explanation: The project may document its intended outcome outside conventional README or documentation paths\.

### scientific\-validity

- Found 0 conventionally named artifacts\. No methodological or empirical claim verified\. (locator: STEM static intake)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.

### reproducibility

- Found 0 conventional manifests and 0 conventional lockfiles\. Did not assess dependency health or installability\. (locator: STEM static intake)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:15)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:20)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:46)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:48)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:59)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.

### verification

- Found 68 test\-path candidates and 0 CI configuration candidates\. Naming and presence do not prove coverage or execution\. (locator: STEM static intake)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/expected/claims\_cases\.md)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/expected/eval\_final\_cases\.md)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/expected/eval\_set\.md)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/expected/gate\_cases\.md)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/expected/harness\_cases\.md)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/expected/label\_final\_cases\.md)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/expected/mcp\_gate\_cases\.md)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/expected/packet\_cases\.md)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Possible test command; inspect before use\. (locator: README\.md\:15)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Possible test command; inspect before use\. (locator: README\.md\:343)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.

### documentation\-licensing

- Looked for conventional root license/citation files; did not establish rights, compliance or attribution\. (locator: STEM static intake)
  - Alternative explanation: A conventional filename does not establish that all materials share the same reuse terms\.
- No root LICENSE, LICENCE, or COPYING filename in the scanned inventory\. (locator: \.)
  - Alternative explanation: A conventional filename does not establish that all materials share the same reuse terms\.

### commit\-history

- 87 verified HEAD first\-parent commit object\(s\); coverage\: complete; 0 with multiple parents\. Side branches were not traversed\. (locator: git\:HEAD\:first\-parent \-\- fall\-2026/prasad\-s/final\-project)
  - Alternative explanation: Squash merges, rebases, alternate branches or work outside Git can change the visible record\.
- Author\-date span 168\.57 h; committer\-date span 168\.57 h; 0 author/committer timestamp difference\(s\); 8 distinct UTC author calendar day\(s\); 12 author\-date cluster\(s\) separated by gaps greater than 90 minutes\. (locator: git\:HEAD\:first\-parent \-\- fall\-2026/prasad\-s/final\-project)
  - Alternative explanation: Timestamps are editable; author and committer dates are not observed work, elapsed effort or push times\.
  - Alternative explanation: Offline work, rebases and clock differences can alter these patterns\.
- Commits counted are those in the enclosing repository that touch this folder\. (locator: git\:HEAD\:first\-parent \-\- fall\-2026/prasad\-s/final\-project)
  - Alternative explanation: Work committed from another folder, or moved in from elsewhere, is not attributed to this folder\.

### readme\-completeness

- Recognized Markdown heading cues\: purpose, install, usage, example, test, license, AI\-use\. Not recognized by this heuristic\: none\. Cue headings with a command under them\: install, usage, example, test\. (locator: worktree\:README)
  - Alternative explanation: Other heading styles or information outside recognized headings can be missed\.
  - Alternative explanation: A heading cue does not establish usable instructions or completeness\.

### naming\-conventions

- 2/104 inspected Python file basenames did not match a lowercase/underscore convention\. (locator: worktree\:python\-filenames)
  - Alternative explanation: Conventions may vary; generated files and externally imposed names can be exceptions\.

### repo\-hygiene

- Inspected a bounded worktree inventory \(406 entries; within entry cap; 0 other omissions\)\. Symlinks skipped\: 0; credential\-like names skipped\: 0; common generated/cache directory names skipped\: 0; regular files at least 5,000,000 bytes\: 0; root \.gitignore observed\: yes\. (locator: worktree\:metadata)
  - Alternative explanation: Worktree observations do not establish a tracked file, a live secret, or a build artifact\.
  - Alternative explanation: Credential\-like filenames may be ordinary files; contents were not read\.

### contribution\-distribution

- 1 distinct exact author metadata value\(s\); largest bucket 87/87 first\-parent commit object\(s\); coverage\: complete\. Files, lines and co\-author trailers are not counted\. (locator: git\:HEAD\:first\-parent \-\- fall\-2026/prasad\-s/final\-project)
  - Alternative explanation: Author metadata can differ for the same person or be shared; pair work, co\-authorship and offline work are not resolved\.
  - Alternative explanation: This count is not an individual contribution, effort or authorship estimate\.
- Commits counted are those in the enclosing repository that touch this folder\. (locator: git\:HEAD\:first\-parent \-\- fall\-2026/prasad\-s/final\-project)
  - Alternative explanation: Work committed from another folder, or moved in from elsewhere, is not attributed to this folder\.

### process\-log

- Bounded log present; 3 distinct valid date\-heading cue\(s\); 2/3 distinct commit\-reference cue\(s\) uniquely matched in the inspected first\-parent history \(complete\)\. No log text retained\. (locator: worktree\:FRICTIONAL\.md)
  - Alternative explanation: Unmatched references may point to other branches, rebased history, abbreviation collisions or unavailable objects\.
  - Alternative explanation: Log cues are not proof of timing, completeness, authorship or learning\.

### log\-rubric\-rows

- 9 entries \(9 dated, 1 marked retrospective, 0 without template labels\)\. Template rows filled\: Attempts 9/9; Friction and response 9/9; Human and AI contributions 9/9; Learning and uncertainty 9/9; Traceable process 9/9\. Entries naming what was done next\: 9/9\. Commit references\: 3, 2 found in this folder's history\. No log text retained\. (locator: FRICTIONAL\.md)
  - Alternative explanation: A filled field is not necessarily a specific one; the course rubric's specific \(2\), vague \(1\), absent \(0\) judgment needs a reader\.
  - Alternative explanation: Entries without template labels can still meet the rubric; a reader has to judge them\.

### log\-commit\-consistency

- Log dates within one day of a commit to this folder\: 9/9\. Commit days within one day of a log entry\: 8/8\. Span of log dates 2026\-12\-11 to 2026\-12\-19; span of commit days 2026\-12\-12 to 2026\-12\-20\. (locator: FRICTIONAL\.md)
  - Alternative explanation: Work happens without commits, and commits happen without log\-worthy events\.
  - Alternative explanation: Commit dates are editable and use UTC here, which can shift a date by a day\.

### prediction\-log

- 23 prediction\(s\)\. Confidence stated in 23 \(23 as a number\)\. After\-run notes filled in 8\. Outcome marked \(held\: yes, partly, no\) in 8\. For 7 prediction\(s\) with a numeric confidence and a yes/no outcome\: mean confidence 0\.74, share that held 0\.86, mean squared error 0\.114 \(0 is perfect\), confidence minus share held \-0\.12 \(positive means more confident than right\)\. (locator: PREDICTIONS\.md)
  - Alternative explanation: A few predictions are too few to measure calibration; these numbers are descriptive\.
  - Alternative explanation: Students choose which predictions to write down, and outcome marks are their own\.

### verification\-notes

- 0 of 11 template fields filled; checks that failed and the revision that followed\: blank; environment and exact commands\: blank; acceptance criteria fixed before checking\: blank; who or what did the checking\: blank\. No text retained\. (locator: VERIFICATION\.md)
  - Alternative explanation: A filled field is not necessarily accurate or specific; a reader judges that\.
  - Alternative explanation: The file describes the work; it does not show that checks or contributions happened as described\.

### contributions\-log

- 0 of 7 template fields filled; model named\: no; accepted, changed or rejected decisions\: blank\. No text retained\. (locator: CONTRIBUTIONS\.md)
  - Alternative explanation: A filled field is not necessarily accurate or specific; a reader judges that\.
  - Alternative explanation: The file describes the work; it does not show that checks or contributions happened as described\.

## Model-assisted interpretations (optional; not facts)

None recorded.

## Limitations

- This is a bounded static intake, not a full source review or validation of scientific claims\.
- No target code, tests, or install instructions were executed\. An external receipt is supplied evidence, not a reproduced result\.
- Repository history describes the visible revision and recorded metadata, not the duration of work, authorship, or what a person learned\.
- Script observations and any opt\-in model interpretations are separate\. Never use this report to assign a grade or determine misconduct\.
- Grade and transfer data are not sought automatically\. Only pass separately authorized, minimized evidence; an institution's agent may have its own data processing terms\.
