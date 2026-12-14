# Audit predictions: options for Mayank (drafted by Claude Code, 2026-12-10)

Ch15 L193-209. Before the reviewer (Claude Opus 5.5, read-only) sees the frozen packet, predict **3 specific findings**:
- each with an artifact location and a reason;
- each forbidding something, so it can turn out wrong;
- at least one naming **two** artifacts (a seam);
- each marked as one you expect to be **genuine** or a **false positive**.

Pick 3 by number; you may reword any. These were drafted by Claude Code, which built the packet, so they share its blind spots. The Gap Account will say so.

1. **Seam: CLAIMS.md row 3 vs `fresh.py`.** The reviewer will say "every approved posting was live and unchanged" is weaker than it sounds, because the builder and the check share `html_to_text`/`norm`, so a normalization bug is invisible to both. *Expect: genuine* (already listed as a residual gap; it may still flag it).
2. **APPROVAL.md §2 vs `execute.py`.** The reviewer will flag that the predicate's cheap checks (used, expired, revoked) run only after 62 network requests. *Expect: genuine but minor* (already in audit-note item 9).
3. **Seam: REGISTER.md §3 vs `decisions/`.** The reviewer will say the approver check binds a name string, and that `recorded_by: "(terminal)"` is self-declared, so the record cannot show Mayank, rather than someone at his keyboard, approved. *Expect: genuine, acknowledged* (Ch13 says no code binds the person).
4. **EVAL_SET.json.** The reviewer will say the evaluation set is too small and too easy: E1, E2 and E5 would be skipped by other rules anyway, and rule 5 never fired on a real posting. *Expect: genuine.*
5. **APPROVAL.md §5 rule 5.** The reviewer will say deferring every unqualified "we sponsor visas" is over-cautious and would hold good postings. *Expect: false positive* (it is a deliberate choice for an F-1 holder, with a reason in §5 and REGISTER §6).
6. **Seam: pre-mortem.md vs the CP1 commit.** The reviewer will say most of the pre-mortem was compiled after the run, so it is not a real pre-mortem. *Expect: genuine, defended in part* (PM1 was locked; the page labels the rest honestly).
7. **packet/data-boundary.md.** The reviewer will say board terms of use were never re-read for JS5. *Expect: genuine, acknowledged* (REGISTER §7 lists it).

Reply like: "1 genuine, 3 genuine, 5 FP".
