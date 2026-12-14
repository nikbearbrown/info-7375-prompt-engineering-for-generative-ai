# APPROVAL — JS5 approval gate

Written 2026-12-12, before any gate code (C1). This file says what a person approves and when the
gate must refuse to act on that approval. `check_order.py` checks that the commit adding this file
and `REGISTER.md` is an ancestor of the first commit under `gate/`.

The two fields at the end stay `PENDING` until Isaac fills them in by hand (charter N2: the agent
never fills Cleared by or the fingerprint it would be approving).

## Proposal

Run the JS4 shortlist pipeline once, supervised, on Isaac's real list of company boards, and let it
write a shortlist that Isaac reads. The gate stands between "a shortlist exists" and "the shortlist
is used": it only lets a run go on when the exact set of postings Isaac looked at is the set the
run is about to use.

## Scope

- Boards: the company boards listed in the JS4 run configuration at the time of approval.
- Actions allowed: fetch public job-board pages, judge postings, write the shortlist and run notes
  inside this repository.
- Actions never allowed, even with approval: everything in `REGISTER.md` `## Never`.
- One approval covers one shortlist (one fingerprint) for one run. A different run, a different
  board list or a different action is out of scope.

## Expiry

An approval expires 72 hours after the time written next to the approved fingerprint. Postings
close and change; an older approval no longer says anything about what is on the boards.

## Predicate

The gate approves only when all of these hold:

1. An approved fingerprint is written below (not `PENDING`) and Cleared by names a person.
2. The fingerprint recomputed from the shortlist the run will use equals the approved fingerprint.
3. The approval has not expired.
4. The requested action and boards are inside Scope.

## Fingerprint rule

SHA-256 over the shortlist's postings, each reduced to board, posting id, URL, title, location and
the SHA-256 of the posting text after HTML removal; postings sorted by (board, posting id), one
JSON object per line, UTF-8, no extra whitespace. Changing any one of those fields in any posting,
adding a posting or removing one changes the fingerprint.

## Outcomes

- **approve**: every line of the Predicate holds; the run may go on.
- **refuse**: the recomputed fingerprint differs from the approved one (a posting was edited, added
  or removed), the approval has expired, or the action is outside Scope. The run stops and says
  which line failed.
- **defer**: no decision exists yet — Cleared by or Approved fingerprint is still `PENDING`. The
  run waits; nothing is used and nothing is refused.
- **escalate**: the gate cannot decide by itself — the shortlist cannot be read, the fingerprint
  cannot be computed, or this file is malformed. The run stops and asks Isaac.

## Attention budget

Isaac reviews at most 20 shortlisted postings per approval and spends at most 15 minutes on one
approval. A shortlist longer than that is not approved as is; it is narrowed first.

## Pending fingerprint

76a6d9d0c68ce0eb63aa341a1d2895db75065a47fe96abdadc2ceca0d14dd820

## Cleared by

Isaac

## Approved fingerprint

76a6d9d0c68ce0eb63aa341a1d2895db75065a47fe96abdadc2ceca0d14dd820
