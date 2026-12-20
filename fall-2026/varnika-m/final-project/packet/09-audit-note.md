# 09 — Audit note

*Section 1 was written by Claude Code and committed **before** the review ran; git shows the order. Sections 2–6 are
written after it. Varnika wrote no predictions for this review. If she adds any later, they come after the critique and
must say so.*

## 1. Predictions before the critique (Claude Code's, about 15:35)

The review is one read-only Claude call on a frozen copy of the commit that adds this section ([../review/](../review/)).
Before it runs, Claude Code predicts what it will find. Two of the predictions are **seams**: two files that each look
fine alone but disagree with each other.

- **P1 (seam): POLICY.md against the gate's own writes.** [../POLICY.md](../POLICY.md), copied from JS2, says that "every
  network request and file read or write goes through `agent/tools.py`". But `final/gate.py`, `final/propose.py` and
  `js5/` write decision files, apply-later lists and the gate log with ordinary Python. No code policy covers those
  writes. [03-action-surface-map.md](03-action-surface-map.md) admits this. The README's row "Tools + permission policy
  in code ... writes only new files in `jobs/`" does not say that it covers only the loop. Expected: **genuine**, a
  claim to narrow.
- **P2 (seam): CONTRACT.md against 05-gates.md on the live fetch.** [../CONTRACT.md](../CONTRACT.md) lists "one live
  fetch per step that needs fresh data (APPROVAL.md v1.2)" under "Unchanged from JS5". [05-gates.md](05-gates.md) G3
  says today's fetch ran without the per-fetch yes that v1.2 asks for. Expected: **genuine**. It is disclosed in 05 and
  SOURCES, but CONTRACT reads as if the rule held.
- **P3: the S1 redraw (eval/PLAN.md, Amendment 2).** The one S1 item was drawn after the other 16 labels existed. The
  reviewer may call this peeking. Expected: a **false positive** on the order, because the redraw used the fixed seed and
  the rule written before any label, so the labels that existed could not change which posting was drawn. Expected: **genuine** on the
  size: one S1 item, so the held-out H2 result rests on a single posting.

Not predicted on purpose: anything in the gate's A1a/A1b code. The tests cover it, but Claude Code also wrote those
tests, so it has no independent view of them.

## 2. The review

*(Written after the review.)*

## 3. Findings and judgments

*(Written after the review.)*

## 4. Failed cases and corrections

*(Written after the review.)*

## 5. Gap Account

*(Written after the review.)*

## 6. Sign-off

*(Written after the review.)*
