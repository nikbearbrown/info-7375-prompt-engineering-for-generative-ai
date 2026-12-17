# Final Project — Action-Surface Map

Date: December 16, 2026
Author: Swathi Baba Eswarappa

## 1. What the system can READ

| What | Where | Authority needed | Notes |
|---|---|---|---|
| DOL slim dataset | Owner-configured data directory | Explicitly allowed read path and matching dataset SHA-256 | Read-only |
| Employer names and posting titles | Authorized development, held-out or fixture input file | Owner selects execution mode; input hash must match the relevant manifest | Only one evaluation split per run |
| Reference labels | Separate evaluation directory outside the agent workspace | Evaluation scorer only, after pre-gate results are saved and sealed | Never accessible to the agent loop or Claude |
| Saved Claude responses | Approved replay fixture directory | Explicit replay mode and validated fixture identity | Read-only; no live model request |
| Synthetic failure fixtures | Committed fixture directory | Explicit test or demo mode | Separate from real reference evaluation |
| Run state and pending proposals | runs/<run_id>/ | Valid run ID and permitted read path | Required for controlled resume and human review |

## 2. What the system can WRITE

| What | Where | Authority needed | Notes |
|---|---|---|---|
| Run state | runs/<run_id>/state/ | Code-enforced write policy | Versioned state; budget preserved across resume |
| Pre-gate classifications and evidence | runs/<run_id>/evidence/ | Authorized run and validated output path | Append-only; sealed results cannot be overwritten |
| Human-review proposals | runs/<run_id>/review/ | Uncertain employer or occupational classification | Each proposal has a SHA-256 fingerprint |
| Gate receipts | runs/<run_id>/receipts/ | Explicit owner decision matching the reviewed proposal | Persistent receipts for APPROVE, REFUSE and DEFER |
| Run logs and stop records | runs/<run_id>/logs/ | Code-enforced write policy | Record tool calls, errors, checks and stop reasons |
| Evaluation results | Separate evaluation-results/<run_id>/ directory | Authorized separate scorer | Must not modify source labels or pre-gate predictions |

All output paths must be validated in code.

Writes outside the approved output root, path traversal
and attempts to overwrite sealed results must be refused.

The runs/ and evaluation-results/ directories are outside
the Git repository by default. Only screened and approved
evidence, following PLAN.md Section 6 and DATA-BOUNDARY.md,
may be copied into the repository for submission.

## 3. What the system can SEND

| What | To whom | Authority needed | Notes |
|---|---|---|---|
| Employer name, posting title and bounded candidate filing evidence | Claude via claude -p | Owner-authorized live-model mode, approved data fields, data permissions and available budget | Only permitted external transmission |

Claude receives no reference labels, private notes,
personal applicant information, credentials or unnecessary
source data.

The model receives at most 10 candidate entities and
30 newest Certified filings per entity, as specified
in PLAN.md.

The model is used for structured classification only.
It must not be allowed to access the filesystem, execute
shell commands or call external tools on behalf of the agent.

The launcher runs claude -p from an isolated empty
temporary directory with tools disabled, without previous
session context or evaluation-related memory.

The execution environment must enforce access restrictions
rather than relying only on the working directory or
prompt instructions.

A pre-flight test using synthetic test files must confirm
that prohibited file reads, shell execution and external
tool calls are blocked.

The launcher must refuse live execution if these
restrictions cannot be established and verified.

Replay mode does not make external model requests.

## 4. What the system must NEVER do

- Submit job applications.
- Send emails or contact employers.
- Claim that historical filings establish current
  sponsorship availability or individual visa eligibility.
- Modify the frozen dataset, reference labels, selection
  files or completed evaluation results.
- Access held-out labels during development or inference.
- Send reference labels to Claude in any execution mode.
- Use unapproved network destinations or external tools.
- Execute arbitrary commands returned by Claude.
- Write outside the explicitly allowed output directories.
- Create or approve a human-review decision automatically.
- Release an uncertain proposal as human-approved without
  a valid receipt bound to its fingerprint.
- Change pre-gate classifications based on human decisions.
- Reset budgets by pausing or resuming a run.

## 5. Who can do what

Only the owner can:

- Select the execution mode and authorize input data.
- Authorize live model requests.
- Start, pause or resume a run.
- Approve, refuse or defer a review proposal.
- Authorize the final held-out evaluation and separate
  scoring process.
- Approve the final release of evaluation artifacts.

The system alone can:

- Read approved input files and retrieve candidate filings.
- Request a bounded structured model classification.
- Verify filing evidence independently.
- Record pre-gate classifications, evidence and run state.
- Add uncertain cases to the human-review queue.
- Enforce permission boundaries and budget limits.
- Refuse prohibited actions.
- Stop automatically when a defined stop condition occurs.

Human approval authorizes only the reviewed local evidence
proposal. It does not authorize job applications, external
communication or claims of current visa eligibility.

## 6. Enforcement

The action-surface map will be enforced by a Python
permission-policy module adapted from JS4.

The policy will validate operations, file paths,
execution mode, dataset identity and remaining budget
before tool execution.

The human gate will reuse the JS5 fingerprint and
approval-lifecycle patterns, with persistent receipts
added for refusals and deferrals.

The evaluator and model launcher will have separate
access boundaries. These boundaries must be tested
rather than relying only on prompt instructions.
