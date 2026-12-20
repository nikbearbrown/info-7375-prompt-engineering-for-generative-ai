# Frictional review

Missing or inaccessible evidence does not imply an absence of learning. This report does not assign grades or scores.

Created: 2026\-12\-14T04\:43\:59\+00\:00
Skill version: 0\.2\.0

Target kind: folder
Recorded Git revision: `4778643da20668e97ac56d9631846e7fecb2d74f`
Files seen in bounded scan: 472
Snapshot scope: Working directory; may differ from Git HEAD\.
Report for: the student

## Next steps

### P1 — core evidence missing or failing

- Add dated entries using the course template \(date, what you tried and expected, what happened, what you did next, who contributed what, what you understand now, evidence\)\. (where: FRICTIONAL\.md; from: log\-rubric\-rows)
  - How you will know it worked: Rerun the audit\: log\-rubric\-rows counts at least one dated entry\.

### P2 — clarity and traceability

- Add a LICENSE file at the top of the project, so others know how they may reuse it \(ask your instructor which licence the course expects\)\. (where: LICENSE; from: documentation\-licensing)
  - How you will know it worked: Rerun the audit\: documentation\-licensing finds a root LICENSE\.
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
| Y5 Social knowledge texture | Evidence recorded | log\-rubric\-rows: Reported; process\-log: Reported; log\-commit\-consistency: No evidence in the supplied material | FRICTIONAL\.md shows where texture can appear\. Coding personal encounter, below\-surface engagement, productive uncertainty and change over time is a reader's interpretation, recorded separately\. |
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
- log\-commit\-consistency (process): No evidence in the supplied material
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

- 472 regular files inventoried; caps, skips and inaccessible entries are recorded in target metadata\. (locator: STEM static intake)
  - Alternative explanation: The project may document its intended outcome outside conventional README or documentation paths\.
- Looked for a root README and setup/test cues in common documentation; did not validate the instructions\. (locator: STEM static intake)
  - Alternative explanation: The project may document its intended outcome outside conventional README or documentation paths\.
- Documentation candidate\. (locator: README\.md)
  - Alternative explanation: The project may document its intended outcome outside conventional README or documentation paths\.

### scientific\-validity

- Found 9 conventionally named artifacts\. No methodological or empirical claim verified\. (locator: STEM static intake)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: backend/data/airports\.csv)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/dev/results/2026\-12\-10T1700Z\.json)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/dev/results/2026\-12\-10T1700Z\.md)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/dev/results/2026\-12\-10T1710Z\.json)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/dev/results/2026\-12\-10T1710Z\.md)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/heldout/results/2026\-12\-10T1714Z\.json)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/heldout/results/2026\-12\-10T1714Z\.md)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.
- Potential scientific or reproducibility artifact\. (locator: eval/heldout/results/post\-fix\-check\-bos\-lisbon\-rules\-2026\-12\-10T1723Z\.json)
  - Alternative explanation: A result file may be illustrative or stale, and relevant methods may live outside the project\.

### reproducibility

- Found 4 conventional manifests and 1 conventional lockfiles\. Did not assess dependency health or installability\. (locator: STEM static intake)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Manifest candidate\. (locator: backend/Dockerfile)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Manifest candidate\. (locator: backend/requirements\.txt)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Manifest candidate\. (locator: frontend/Dockerfile)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Manifest candidate\. (locator: frontend/package\.json)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Lockfile candidate\. (locator: frontend/package\-lock\.json)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:44)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:53)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:61)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.

### verification

- Found 6 test\-path candidates and 1 CI configuration candidates\. Naming and presence do not prove coverage or execution\. (locator: STEM static intake)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: backend/tests/\.gitkeep)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: backend/tests/mcp\_stubs\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: backend/tests/test\_acceptance\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: backend/tests/test\_backend\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: backend/tests/test\_mcp\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Test\-path candidate\. (locator: backend/tests/test\_placeholder\.py)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- CI configuration candidate, not a run receipt\. (locator: \.github/workflows/ci\.yml)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Possible test command; inspect before use\. (locator: README\.md\:47)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Possible test command; inspect before use\. (locator: README\.md\:92)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Possible test command; inspect before use\. (locator: README\.md\:110)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.

### documentation\-licensing

- Looked for conventional root license/citation files; did not establish rights, compliance or attribution\. (locator: STEM static intake)
  - Alternative explanation: A conventional filename does not establish that all materials share the same reuse terms\.
- No root LICENSE, LICENCE, or COPYING filename in the scanned inventory\. (locator: \.)
  - Alternative explanation: A conventional filename does not establish that all materials share the same reuse terms\.

### commit\-history

- 21 verified HEAD first\-parent commit object\(s\); coverage\: complete; 0 with multiple parents\. Side branches were not traversed\. (locator: git\:HEAD\:first\-parent)
  - Alternative explanation: Squash merges, rebases, alternate branches or work outside Git can change the visible record\.
- Author\-date span 143\.05 h; committer\-date span 143\.05 h; 0 author/committer timestamp difference\(s\); 3 distinct UTC author calendar day\(s\); 3 author\-date cluster\(s\) separated by gaps greater than 90 minutes\. (locator: git\:HEAD\:first\-parent)
  - Alternative explanation: Timestamps are editable; author and committer dates are not observed work, elapsed effort or push times\.
  - Alternative explanation: Offline work, rebases and clock differences can alter these patterns\.

### readme\-completeness

- Recognized Markdown heading cues\: install, usage\. Not recognized by this heuristic\: purpose, example, test, license, AI\-use\. Cue headings with a command under them\: usage\. (locator: worktree\:README)
  - Alternative explanation: Other heading styles or information outside recognized headings can be missed\.
  - Alternative explanation: A heading cue does not establish usable instructions or completeness\.

### naming\-conventions

- 0/45 inspected Python file basenames did not match a lowercase/underscore convention\. (locator: worktree\:python\-filenames)
  - Alternative explanation: Conventions may vary; generated files and externally imposed names can be exceptions\.

### repo\-hygiene

- Inspected a bounded worktree inventory \(536 entries; within entry cap; 0 other omissions\)\. Symlinks skipped\: 0; credential\-like names skipped\: 5; common generated/cache directory names skipped\: 5; regular files at least 5,000,000 bytes\: 14; root \.gitignore observed\: yes\. (locator: worktree\:metadata)
  - Alternative explanation: Worktree observations do not establish a tracked file, a live secret, or a build artifact\.
  - Alternative explanation: Credential\-like filenames may be ordinary files; contents were not read\.

### contribution\-distribution

- 1 distinct exact author metadata value\(s\); largest bucket 21/21 first\-parent commit object\(s\); coverage\: complete\. Files, lines and co\-author trailers are not counted\. (locator: git\:HEAD\:first\-parent)
  - Alternative explanation: Author metadata can differ for the same person or be shared; pair work, co\-authorship and offline work are not resolved\.
  - Alternative explanation: This count is not an individual contribution, effort or authorship estimate\.

### process\-log

- Bounded log present; 0 distinct valid date\-heading cue\(s\); 0/0 distinct commit\-reference cue\(s\) uniquely matched in the inspected first\-parent history \(complete\)\. No log text retained\. (locator: worktree\:FRICTIONAL\.md)
  - Alternative explanation: Unmatched references may point to other branches, rebased history, abbreviation collisions or unavailable objects\.
  - Alternative explanation: Log cues are not proof of timing, completeness, authorship or learning\.

### log\-rubric\-rows

- 0 entries \(0 dated, 0 marked retrospective, 0 without template labels\)\. Template rows filled\: Attempts 0/0; Friction and response 0/0; Human and AI contributions 0/0; Learning and uncertainty 0/0; Traceable process 0/0\. Entries naming what was done next\: 0/0\. Commit references\: 0, 0 found in this folder's history\. No log text retained\. (locator: FRICTIONAL\.md)
  - Alternative explanation: A filled field is not necessarily a specific one; the course rubric's specific \(2\), vague \(1\), absent \(0\) judgment needs a reader\.
  - Alternative explanation: Entries without template labels can still meet the rubric; a reader has to judge them\.

## Model-assisted interpretations (optional; not facts)

None recorded.

## Limitations

- This is a bounded static intake, not a full source review or validation of scientific claims\.
- No target code, tests, or install instructions were executed\. An external receipt is supplied evidence, not a reproduced result\.
- Repository history describes the visible revision and recorded metadata, not the duration of work, authorship, or what a person learned\.
- Script observations and any opt\-in model interpretations are separate\. Never use this report to assign a grade or determine misconduct\.
- Grade and transfer data are not sought automatically\. Only pass separately authorized, minimized evidence; an institution's agent may have its own data processing terms\.
