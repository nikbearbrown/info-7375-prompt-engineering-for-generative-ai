> DRAFT by Claude Code, for Tushar's review

# 06 Premortem

**Provenance.** This page was assembled on 2026-12-09, after the run. Only the rows marked **pre-build** were written down before the build (`ee1a32ae` and `b3da3ac6`, both before `ba68c179`). The others are labeled with when they became known, so nothing below pretends to have been predicted.

| Failure | When written | Detection | Owner | Response | Residual risk |
|---|---|---|---|---|---|
| **G5 misses a "without employer sponsorship" requirement** (the controlled failure) | **pre-build**: [APPROVAL.md §5](../APPROVAL.md#my-separate-saved-data-challenges) | Independent check vs frozen labels | Me (labels); Claude Code (check) | Triggered: G5 passed 7/7 and the check caught 7/7 ([CONTROLLED-FAILURE.md](../evidence/controlled-failure/CONTROLLED-FAILURE.md)). Recovered under review ([RECOVERY-REVIEW.md](../RECOVERY-REVIEW.md)) | Development-set fix, untested on new text |
| **Stale state**: an old "live" is read as current | **pre-build**: [APPROVAL.md §1](../APPROVAL.md#evidence-dates-and-approval-expiry) | Dated-snapshot wording in every output; newer-evidence re-check before the write | Gate | All live-packet observations are dated 2026-12-04 | No fresh observation was made in JS5 |
| **Duplicate action**: one yes used twice | **pre-build**: [APPROVAL.md §2 item 9](../APPROVAL.md#2-when-the-agent-can-proceed) | Lock and claim; create-once | Gate | C21 refused; I3 wrote once | Tested on one machine only |
| **Injection**: posting text treated as an instruction | JS4: [PLAN §9](../../js4-plan-evidence-memory/PLAN.md#9-injection-is-data) | No instruction consumer; JS5 has no model at runtime | — | Not re-tested in JS5 | — |
| **Privacy exposure**: home paths in shared files | **pre-build** in part: REGISTER.md at `b3da3ac6` named JS2 evidence and one JS3 `out/` summary | `git grep` | Me | 2026-12-09: 28 tracked JS2/JS3/JS4 files found ([REGISTER-REVIEW G3](../REGISTER-REVIEW.md#g3-tracked-files-with-a-home-path-that-the-register-does-not-list)). They are left unedited because they are already submitted ([REGISTER.md](../REGISTER.md#data)) | The home path stays in those files and in git history |
| **Misleading success**: the scorer counts the wrong thing | Found in the first attempt (`7983e94b`), not predicted | Post-run reading of `results.json` | Claude Code found it; I decided ([AMENDMENT-1 §2](../APPROVAL-AMENDMENT-1.md#2-fix-the-c21-scorer-and-rerun-it-separately)) | C21 rerun was separate; 15/16 kept as scored | Other scorer rules were not independently checked |
| **Wrong value typed at the prompt** | **Not predicted.** Observed 2026-12-09 | Exact-match rule | Gate | Recorded as later; nothing written ([LIVE-RUN.md](../evidence/live-run/LIVE-RUN.md#what-f724adeb-is)) | The prompt shows several 64-hex values |

This page links into the audit at [09 Audit note](09-audit-note.md). The controlled failure is the premortem row that was actually demonstrated.
