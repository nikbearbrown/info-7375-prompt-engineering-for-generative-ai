# Frictional review

Missing or inaccessible evidence does not imply an absence of learning. This report does not assign grades or scores.

Created: 2026\-12\-20T06\:53\:40\+00\:00
Skill version: 0\.2\.0

Target kind: folder
Files seen in bounded scan: 125
Snapshot scope: Working directory; may differ from Git HEAD\.
Report for: the student

## Next steps

### P2 — clarity and traceability

- Fill in “Attempts” in the 1 entry that leaves it blank \(line 66\)\. Say what actually happened; an unsuccessful attempt counts\. (where: FRICTIONAL\.md; from: log\-rubric\-rows)
  - How you will know it worked: Rerun the audit\: log\-rubric\-rows shows Attempts 1/1\.
- Fill in “Human and AI contributions” in the 1 entry that leaves it blank \(line 66\)\. Say what actually happened; an unsuccessful attempt counts\. (where: FRICTIONAL\.md; from: log\-rubric\-rows)
  - How you will know it worked: Rerun the audit\: log\-rubric\-rows shows Human and AI contributions 1/1\.
- Fill in “Learning and uncertainty” in the 1 entry that leaves it blank \(line 66\)\. Say what actually happened; an unsuccessful attempt counts\. (where: FRICTIONAL\.md; from: log\-rubric\-rows)
  - How you will know it worked: Rerun the audit\: log\-rubric\-rows shows Learning and uncertainty 1/1\.
- Fill in “Traceable process” in the 6 entries that leave it blank \(line 5, line 10, line 15, line 19, line 26, line 32\)\. Say what actually happened; an unsuccessful attempt counts\. (where: FRICTIONAL\.md; from: log\-rubric\-rows)
  - How you will know it worked: Rerun the audit\: log\-rubric\-rows shows Traceable process 11/11\.
- Give the README an Install section with the exact commands, so someone can set the project up on a clean machine\. (where: README\.md; from: readme\-completeness)
  - How you will know it worked: Rerun the audit\: readme\-completeness lists install and usage cues\.


## Container run

Not run. Add --run to install and run the project in a fresh Linux container.

## Frictional components (GLP)

Evidence for a component is not a measure of it. No GLP score is computed.

| Component | Status | Sources checked | Note |
|---|---|---|---|
| Y1 Temporal engagement pattern | Needs course data (not in a code repository) | temporal\-engagement: No evidence in the supplied material | Needs time on task by item difficulty from the course, for example Canvas\. Commit times are not time on task\. |
| Y2 Error trajectory coherence | Evidence recorded | test\-history: No evidence in the supplied material; error\-trajectory: No evidence in the supplied material; verification\-notes: No evidence in the supplied material; log\-rubric\-rows: Reported | From tests run at each commit \(\-\-run\-history\), failed checks in VERIFICATION\.md and the friction\-and\-response rows of FRICTIONAL\.md\. Whether errors follow the concept's structure needs a reader\. |
| Y3 Cross\-context transfer | Needs course data (not in a code repository) | transfer: No evidence in the supplied material | Needs near and far transfer items given by the course\. |
| Y4 Uncertainty calibration | No evidence in this project | prediction\-log: No evidence in the supplied material; calibration: No evidence in the supplied material | From the student's own numeric predictions in PREDICTIONS\.md, or supplied quiz confidence data\. |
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
- prediction\-log (process): No evidence in the supplied material
- verification\-notes (process): No evidence in the supplied material
- contributions\-log (process): No evidence in the supplied material
- verification\-record (process): No evidence in the supplied material
- error\-trajectory (process): No evidence in the supplied material
- temporal\-engagement (process): No evidence in the supplied material
- transfer (process): No evidence in the supplied material
- calibration (process): No evidence in the supplied material
- retrieval (process): No evidence in the supplied material
- scaffolding (process): No evidence in the supplied material

## Observed facts

### purpose\-scope

- 125 regular files inventoried; caps, skips and inaccessible entries are recorded in target metadata\. (locator: STEM static intake)
  - Alternative explanation: The project may document its intended outcome outside conventional README or documentation paths\.
- Looked for a root README and setup/test cues in common documentation; did not validate the instructions\. (locator: STEM static intake)
  - Alternative explanation: The project may document its intended outcome outside conventional README or documentation paths\.
- Documentation candidate\. (locator: README\.md)
  - Alternative explanation: The project may document its intended outcome outside conventional README or documentation paths\.

### scientific\-validity

- Found 16 conventionally named artifacts\. No methodological or empirical claim verified\. (locator: STEM static intake)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/results/all\_cases\-rule\.json)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/results/audit\-rule\.json)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/results/dev\-rule\.json)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/results/g1\-hard/g1\-request\.json)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/results/g1\-hard/gate\-g1\.json)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/results/g1\-heldout/g1\-request\.json)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/results/g1\-heldout/gate\-g1\.json)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/results/hard\-claude\-raw\.txt)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.

### reproducibility

- Found 0 conventional manifests and 0 conventional lockfiles\. Did not assess dependency health or installability\. (locator: STEM static intake)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:34)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:42)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:77)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.

### verification

- Found 10 test\-path candidates and 0 CI configuration candidates\. Naming and presence do not prove coverage or execution\. (locator: STEM static intake)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/\_\_init\_\_\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/conftest\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/test\_controlled\_failure\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/test\_driver\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/test\_gate\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/test\_index\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/test\_loop\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: tests/test\_policy\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Possible test command; inspect before use\. (locator: README\.md\:34)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Possible test command; inspect before use\. (locator: README\.md\:45)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.

### documentation\-licensing

- Looked for conventional root license/citation files; did not establish rights, compliance or attribution\. (locator: STEM static intake)
  - Alternative explanation: A conventional filename does not establish that all materials share the same reuse terms\.
- License or citation candidate\. (locator: LICENSE)
  - Alternative explanation: A conventional filename does not establish that all materials share the same reuse terms\.

### commit\-history

- 4 verified HEAD first\-parent commit object\(s\); coverage\: complete; 1 with multiple parents\. Side branches were not traversed\. (locator: git\:HEAD\:first\-parent \-\- fall\-2026/weiting\-w/final\-project)
  - Alternative explanation: Squash merges, rebases, alternate branches or work outside Git can change the visible record\.
- Author\-date span 0\.34 h; committer\-date span 0\.34 h; 1 author/committer timestamp difference\(s\); 1 distinct UTC author calendar day\(s\); 1 author\-date cluster\(s\) separated by gaps greater than 90 minutes\. (locator: git\:HEAD\:first\-parent \-\- fall\-2026/weiting\-w/final\-project)
  - Alternative explanation: Timestamps are editable; author and committer dates are not observed work, elapsed effort or push times\.
  - Alternative explanation: Offline work, rebases and clock differences can alter these patterns\.
- Commits counted are those in the enclosing repository that touch this folder\. (locator: git\:HEAD\:first\-parent \-\- fall\-2026/weiting\-w/final\-project)
  - Alternative explanation: Work committed from another folder, or moved in from elsewhere, is not attributed to this folder\.

### readme\-completeness

- Recognized Markdown heading cues\: usage, example\. Not recognized by this heuristic\: purpose, install, test, license, AI\-use\. Cue headings with a command under them\: usage\. (locator: worktree\:README)
  - Alternative explanation: Other heading styles or information outside recognized headings can be missed\.
  - Alternative explanation: A heading cue does not establish usable instructions or completeness\.

### naming\-conventions

- 0/33 inspected Python file basenames did not match a lowercase/underscore convention\. (locator: worktree\:python\-filenames)
  - Alternative explanation: Conventions may vary; generated files and externally imposed names can be exceptions\.

### repo\-hygiene

- Inspected a bounded worktree inventory \(156 entries; within entry cap; 0 other omissions\)\. Symlinks skipped\: 0; credential\-like names skipped\: 0; common generated/cache directory names skipped\: 5; regular files at least 5,000,000 bytes\: 0; root \.gitignore observed\: yes\. (locator: worktree\:metadata)
  - Alternative explanation: Worktree observations do not establish a tracked file, a live secret, or a build artifact\.
  - Alternative explanation: Credential\-like filenames may be ordinary files; contents were not read\.

### contribution\-distribution

- 2 distinct exact author metadata value\(s\); largest bucket 3/4 first\-parent commit object\(s\); coverage\: complete\. Files, lines and co\-author trailers are not counted\. (locator: git\:HEAD\:first\-parent \-\- fall\-2026/weiting\-w/final\-project)
  - Alternative explanation: Author metadata can differ for the same person or be shared; pair work, co\-authorship and offline work are not resolved\.
  - Alternative explanation: This count is not an individual contribution, effort or authorship estimate\.
- Commits counted are those in the enclosing repository that touch this folder\. (locator: git\:HEAD\:first\-parent \-\- fall\-2026/weiting\-w/final\-project)
  - Alternative explanation: Work committed from another folder, or moved in from elsewhere, is not attributed to this folder\.

### process\-log

- Bounded log present; 4 distinct valid date\-heading cue\(s\); 0/0 distinct commit\-reference cue\(s\) uniquely matched in the inspected first\-parent history \(complete\)\. No log text retained\. (locator: worktree\:FRICTIONAL\.md)
  - Alternative explanation: Unmatched references may point to other branches, rebased history, abbreviation collisions or unavailable objects\.
  - Alternative explanation: Log cues are not proof of timing, completeness, authorship or learning\.

### log\-rubric\-rows

- 11 entries \(11 dated, 0 marked retrospective, 10 without template labels\)\. Template rows filled\: Attempts 0/1; Friction and response 1/1; Human and AI contributions 0/1; Learning and uncertainty 0/1; Traceable process 5/11\. Entries naming what was done next\: 0/1\. Commit references\: 1, 0 found in this folder's history\. No log text retained\. (locator: FRICTIONAL\.md)
  - Alternative explanation: A filled field is not necessarily a specific one; the course rubric's specific \(2\), vague \(1\), absent \(0\) judgment needs a reader\.
  - Alternative explanation: Entries without template labels can still meet the rubric; a reader has to judge them\.

### log\-commit\-consistency

- Log dates within one day of a commit to this folder\: 2/4\. Commit days within one day of a log entry\: 1/1\. Span of log dates 2026\-12\-13 to 2026\-12\-20; span of commit days 2026\-12\-20 to 2026\-12\-20\. (locator: FRICTIONAL\.md)
  - Alternative explanation: Work happens without commits, and commits happen without log\-worthy events\.
  - Alternative explanation: Commit dates are editable and use UTC here, which can shift a date by a day\.

## Model-assisted interpretations (optional; not facts)

None recorded.

## Limitations

- This is a bounded static intake, not a full source review or validation of scientific claims\.
- No target code, tests, or install instructions were executed\. An external receipt is supplied evidence, not a reproduced result\.
- Repository history describes the visible revision and recorded metadata, not the duration of work, authorship, or what a person learned\.
- Script observations and any opt\-in model interpretations are separate\. Never use this report to assign a grade or determine misconduct\.
- Grade and transfer data are not sought automatically\. Only pass separately authorized, minimized evidence; an institution's agent may have its own data processing terms\.
