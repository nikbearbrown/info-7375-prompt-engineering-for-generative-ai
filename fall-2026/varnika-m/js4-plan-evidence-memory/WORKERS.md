# WORKERS — two workers, one notes file

*Drafted by Claude Code from `state/notes.json`, its history and log, and `runs/2026-12-06T230929Z/claude/`. The premortem is mine, and it is quoted, not drafted.*

## The two workers (P3)

| | Worker A | Worker B |
|---|---|---|
| Scheme | my rule filter, FILTER.md v1.1 (JS3), on JS1's rules R1–R5 | Claude's judgment: JS1 prompt `baseline-v1`, a fresh `claude -p --tools ""` per job in an empty folder |
| Output | score, outcome, failed rules, matched skills | `MATCH` or `NOT_MATCH` with a reason, labeled "Claude judgment — opinion, not fact" |
| Writes | one note per shortlisted job, through the versioned writer | one note or status per shortlisted job, through the same writer |
| In this run | 45 notes, all `keep` (the shortlist **is** Worker A's keep list) | 45 replies, all accepted by the JS1 validator: **22 MATCH, 23 NOT_MATCH**. 45 calls in 75.6 s on the S9 clock (limit: 60 calls, 15 minutes), $1.88 as the replies report |

The notes file went from v0 to v90: 90 accepted writes, no stale write, in a fixed order (S8 first, then S9 in shortlist order).

Worker B's calls ran 4 at a time. The clock and the call count were checked before each launch, and the notes were written afterwards in shortlist order. PLAN.md does not say how many calls may overlap. It only says S8 and S9 run one after the other, and they did.

## Are the two workers independent? Honestly: no, only partly

**What is different:**
- **The method:** keyword rules in Python, against a language model reading the whole posting.
- **What each sees:** Worker B's prompt does not include Worker A's note. B never reads the notes file, so A's verdict cannot steer B's.

**What is shared, so the two are not independent:**
1. **The same input.** Both read the same posting text (the text hash in `shortlist.json` is checked before either scores a job) and the same fictional persona.
2. **Selection.** Worker B only judges the 45 jobs Worker A kept. B can disagree in only one direction. It can never find a job that A rejected, so "22 of 45 agree" says nothing about A's 900+ rejects.
3. **A shared origin.** A's rules and B's prompt both come from my JS1 work.
4. **One model reading once.** Claude reading the same text again would not be a second opinion (PLAN.md section 5). Each job was asked once, so run-to-run variation is unknown.

**What the disagreement shows** (a keyword count by Claude Code over B's reasons, not a judgment):

| Why B says NOT_MATCH | Replies |
|---|---:|
| the posting requires a security clearance (active, Top Secret, or Full Scope Poly) | 12 |
| years of experience ("3+ years" and similar) | 7 |
| location | 1 |
| other asks (data analytics, systems languages, a tech-lead role) | 3 |

- Worker A has **no rule about clearance**. In JS3, my own labeling decision was "an *active* clearance required is N". So on clearance, Claude's NOT_MATCH agrees with my JS3 labels, and my filter does not. That is a known gap in the filter, not a second, independent finding.
- Claude is **not consistent** on the same issue: 11 of its 22 MATCH replies also mention clearance. Some of those may be postings that ask only for eligibility, but that has not been checked.
- Agreement between A and B is **not** confirmation, and disagreement does not tell which one is right. Only my judgment of a posting can.

## Premortem (written before any failure test)

*Not written yet. It will be Varnika's own prediction, saved word for word in `premortem/PREDICTION.md` with its time, and committed before T1, T1m or T2 runs.*

## The failure tests T1, T1m, T2

*Not run yet: they run only after the premortem is committed (PLAN.md section 9).*
