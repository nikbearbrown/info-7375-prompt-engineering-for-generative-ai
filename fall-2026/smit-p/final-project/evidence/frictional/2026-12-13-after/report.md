# Frictional review

Missing or inaccessible evidence does not imply an absence of learning. This report does not assign grades or scores.

Created: 2026\-12\-14T04\:47\:58\+00\:00
Skill version: 0\.2\.0

Target kind: folder
Recorded Git revision: `4778643da20668e97ac56d9631846e7fecb2d74f`
Files seen in bounded scan: 476
Snapshot scope: Working directory; may differ from Git HEAD\.
Report for: the student

## Next steps

### P2 — clarity and traceability

- CONTRIBUTIONS\.md\: fill in the 2 blank template field\(s\), or write why one does not apply\. (where: CONTRIBUTIONS\.md; from: contributions\-log)
  - How you will know it worked: Rerun the audit\: contributions\-log shows 7 of 7 fields filled\.
- Add a LICENSE file at the top of the project, so others know how they may reuse it \(ask your instructor which licence the course expects\)\. (where: LICENSE; from: documentation\-licensing)
  - How you will know it worked: Rerun the audit\: documentation\-licensing finds a root LICENSE\.
- Fill in “Attempts” in the 10 entries that leave it blank \(line 10, line 28, line 46, line 64, line 82, line 100, line 118, line 136 …\)\. Say what actually happened; an unsuccessful attempt counts\. (where: FRICTIONAL\.md; from: log\-rubric\-rows)
  - How you will know it worked: Rerun the audit\: log\-rubric\-rows shows Attempts 10/10\.
- Fill in “Learning and uncertainty” in the 10 entries that leave it blank \(line 10, line 28, line 46, line 64, line 82, line 100, line 118, line 136 …\)\. Say what actually happened; an unsuccessful attempt counts\. (where: FRICTIONAL\.md; from: log\-rubric\-rows)
  - How you will know it worked: Rerun the audit\: log\-rubric\-rows shows Learning and uncertainty 10/10\.


## Container run

Ran in docker 28\.1\.1 with image python\:3\.12\-slim (the project's own frictional\-run\.json). Outcomes: run: not\_run, serve: passed, setup: passed, test: passed. Records: run/receipt\.json.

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
- install\-test (process): Reported
- run\-check (process): Reported
- test\-history (process): No evidence in the supplied material
- serve\-check (process): Reported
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

- 476 regular files inventoried; caps, skips and inaccessible entries are recorded in target metadata\. (locator: STEM static intake)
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
- Possible setup instructions; inspect before use\. (locator: README\.md\:43)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:44)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:46)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:49)
  - Alternative explanation: A lockfile records declared dependencies, not a compatible runtime, accessible dataset or verified reproduction\.
- Possible setup instructions; inspect before use\. (locator: README\.md\:75)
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
- Possible test command; inspect before use\. (locator: README\.md\:54)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Possible test command; inspect before use\. (locator: README\.md\:106)
  - Alternative explanation: A named test may not exercise the main claim, and CI files do not show that a run completed\.
- Possible test command; inspect before use\. (locator: README\.md\:124)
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

### install\-test

- Setup in a fresh docker 28\.1\.1 container, image python\:3\.12\-slim, digest recorded, revision 4778643da206; network on\: 1/1 command\(s\) exited 0 in 7\.6 s; outcome passed\. Sources\: README\.md\:46\. (locator: run/receipt\.json)
  - Alternative explanation: A clean container differs from the author's machine; a failure can come from undocumented prerequisites rather than the code\.
  - Alternative explanation: A completed setup shows the declared dependencies resolved in this run, not that the project works\.
  - Alternative explanation: Network access during these commands lets results depend on remote package versions available at run time\.
  - Alternative explanation: 2 credential\-like file\(s\) were not copied into the container; a project that depends on them can fail for that reason\.

### run\-check

- Test phase in a fresh docker 28\.1\.1 container, image python\:3\.12\-slim, digest recorded, revision 4778643da206; network on\: 1/1 command\(s\) ran, 1 exited 0, in 1\.3 s; outcome passed\. Failure categories\: none\. Sources\: README\.md\:54\. (locator: run/receipt\.json)
  - Alternative explanation: Tests that pass may not exercise the main path\.
  - Alternative explanation: A clean container differs from the author's machine; a failure can come from undocumented prerequisites rather than the code\.
  - Alternative explanation: Network access during these commands lets results depend on remote package versions available at run time\.

### serve\-check

- Serve command \(source README\.md\:64 \(adds \-\-host 0\.0\.0\.0 so the container port is reachable\)\) answered with HTTP status 200 at container port 8000, path /api/health, 0\.5 s after it started, in a fresh docker 28\.1\.1 container, image python\:3\.12\-slim, digest recorded, revision 4778643da206; network on; kept up 0 s more\. (locator: run/logs/serve\-1\.log)
  - Alternative explanation: An HTTP answer shows that something listened on the port, not that the application's features work\.
  - Alternative explanation: A clean container differs from the author's machine; a failure can come from undocumented prerequisites rather than the code\.

### readme\-completeness

- Recognized Markdown heading cues\: purpose, install, usage, example, test, AI\-use\. Not recognized by this heuristic\: license\. Cue headings with a command under them\: install, usage, example, test\. (locator: worktree\:README)
  - Alternative explanation: Other heading styles or information outside recognized headings can be missed\.
  - Alternative explanation: A heading cue does not establish usable instructions or completeness\.

### naming\-conventions

- 0/45 inspected Python file basenames did not match a lowercase/underscore convention\. (locator: worktree\:python\-filenames)
  - Alternative explanation: Conventions may vary; generated files and externally imposed names can be exceptions\.

### repo\-hygiene

- Inspected a bounded worktree inventory \(540 entries; within entry cap; 0 other omissions\)\. Symlinks skipped\: 0; credential\-like names skipped\: 5; common generated/cache directory names skipped\: 5; regular files at least 5,000,000 bytes\: 14; root \.gitignore observed\: yes\. (locator: worktree\:metadata)
  - Alternative explanation: Worktree observations do not establish a tracked file, a live secret, or a build artifact\.
  - Alternative explanation: Credential\-like filenames may be ordinary files; contents were not read\.

### contribution\-distribution

- 1 distinct exact author metadata value\(s\); largest bucket 21/21 first\-parent commit object\(s\); coverage\: complete\. Files, lines and co\-author trailers are not counted\. (locator: git\:HEAD\:first\-parent)
  - Alternative explanation: Author metadata can differ for the same person or be shared; pair work, co\-authorship and offline work are not resolved\.
  - Alternative explanation: This count is not an individual contribution, effort or authorship estimate\.

### process\-log

- Bounded log present; 0 distinct valid date\-heading cue\(s\); 3/3 distinct commit\-reference cue\(s\) uniquely matched in the inspected first\-parent history \(complete\)\. No log text retained\. (locator: worktree\:FRICTIONAL\.md)
  - Alternative explanation: Unmatched references may point to other branches, rebased history, abbreviation collisions or unavailable objects\.
  - Alternative explanation: Log cues are not proof of timing, completeness, authorship or learning\.

### log\-rubric\-rows

- 10 entries \(10 dated, 9 marked retrospective, 0 without template labels\)\. Template rows filled\: Attempts 0/10; Friction and response 10/10; Human and AI contributions 10/10; Learning and uncertainty 0/10; Traceable process 10/10\. Entries naming what was done next\: 10/10\. Commit references\: 20, 20 found in this folder's history\. No log text retained\. (locator: FRICTIONAL\.md)
  - Alternative explanation: A filled field is not necessarily a specific one; the course rubric's specific \(2\), vague \(1\), absent \(0\) judgment needs a reader\.
  - Alternative explanation: Entries without template labels can still meet the rubric; a reader has to judge them\.

### log\-commit\-consistency

- Log dates within one day of a commit to this folder\: 3/3\. Commit days within one day of a log entry\: 3/3\. Span of log dates 2026\-12\-07 to 2026\-12\-13; span of commit days 2026\-12\-07 to 2026\-12\-13\. (locator: FRICTIONAL\.md)
  - Alternative explanation: Work happens without commits, and commits happen without log\-worthy events\.
  - Alternative explanation: Commit dates are editable and use UTC here, which can shift a date by a day\.

### prediction\-log

- No filled prediction found \(no expected result, confidence or after\-run notes\)\. (locator: PREDICTIONS\.md)
  - Alternative explanation: Predictions may be written elsewhere, for example inside FRICTIONAL\.md\.

### verification\-notes

- 11 of 11 template fields filled; checks that failed and the revision that followed\: filled; environment and exact commands\: filled; acceptance criteria fixed before checking\: filled; who or what did the checking\: filled; candidate commit found in this folder's history\. No text retained\. (locator: VERIFICATION\.md)
  - Alternative explanation: A filled field is not necessarily accurate or specific; a reader judges that\.
  - Alternative explanation: The file describes the work; it does not show that checks or contributions happened as described\.

### contributions\-log

- 5 of 7 template fields filled; model named\: yes; accepted, changed or rejected decisions\: filled\. No text retained\. (locator: CONTRIBUTIONS\.md)
  - Alternative explanation: A filled field is not necessarily accurate or specific; a reader judges that\.
  - Alternative explanation: The file describes the work; it does not show that checks or contributions happened as described\.

## Model-assisted interpretations (optional; not facts)

None recorded.

## Limitations

- This is a bounded static intake, not a full source review or validation of scientific claims\.
- Project commands ran only inside an isolated Linux container, never on this computer \(see run/receipt\.json\)\. A clean container is not the author's machine; a failure there can come from undocumented prerequisites\.
- Repository history describes the visible revision and recorded metadata, not the duration of work, authorship, or what a person learned\.
- Script observations and any opt\-in model interpretations are separate\. Never use this report to assign a grade or determine misconduct\.
- Grade and transfer data are not sought automatically\. Only pass separately authorized, minimized evidence; an institution's agent may have its own data processing terms\.
