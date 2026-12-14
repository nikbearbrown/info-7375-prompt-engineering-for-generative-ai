# 06 — Premortem

**When this was written, exactly.** Not before everything. The one premortem that
precedes its failure in the commit history is
[`../failure/PREDICTION.md`](../failure/PREDICTION.md), which was committed before
`approval/` contained any code — that is the one with a real ordering claim behind it.

This document is the premortem for everything else, and it was written **after** the
evaluation set and the fool-the-agent run had produced results and **before** the
supervised run, the reviewer's look and the decision. So P1, P3, P4, P5 and P7 below
record outcomes I already knew when I wrote the entry, and I am not going to claim
otherwise: the honest reading of those five is "failure modes I hit, written up as a
premortem shape", not "failure modes I foresaw". P2, P6 and P8 were still open when
written.

A premortem written after the failure is not a premortem. Four of these are therefore
postmortems in a premortem's clothing, and saying which four is the only thing that
makes the other four worth anything. Where a prediction was wrong, the wrongness is
marked rather than removed.

## P1 — The fingerprint covers less than it appears to

**Outcome: happened twice — once by design, once by accident, and the accident is the
finding.**

By design: the `location` omission, predicted in full before any gate code existed. Its
record is `../reports/controlled-failure.md` once the supervised run has produced it;
until that file exists the behaviour is pinned only by a unit test, and APPROVAL.md §10
says so. An earlier version of this entry said "triggered, caught by the byte digest,
recovered" when none of that had happened yet, which a read-only review (finding 1)
called the integrity finding rather than a formatting one. It was right.

By accident, and worse: `coverage_gaps` looked only at proposal items, so the top-level
field `"narrowed"` entered the file in a later commit and escaped the fingerprint with
no test failure at all. The reviewer (finding 8) recomputed the digest and showed it
unchanged. That is the same failure as the designed one, arrived at without noticing,
in the same file, a few commits later — and it falsifies
[`../failure/PREDICTION.md`](../failure/PREDICTION.md) §6.1's claim that the recovery
"addresses the class rather than the instance". Amendment A1
([`../reports/a1-predicted-effect.txt`](../reports/a1-predicted-effect.txt),
[`../reports/a1-observed.txt`](../reports/a1-observed.txt)) is the fix; the falsified
sentence is left standing.

## P2 — The approval looks like authentication and is not

**Predicted:** someone reading `approvers.txt` and `P2` concludes that the gate knows who
approved. It knows a string matched.

**Outcome: not falsified, because it cannot be falsified by running anything.** It is
stated in APPROVAL.md §2.2, in REGISTER.md §2, in this packet's action-surface map, in
the claim graph as `C16` labelled `stated-by-me`, and in the sign-off's "Not claiming".
Repeating it five times is the only control available.

## P3 — The gate gets treated as if it validated the proposal

**Predicted:** the gate's job is to bind an approval to a proposal. Nothing about it
examines whether the proposal is any good. The failure mode is a reader — including me —
seeing `GATE: APPROVED` and taking it as a statement about the postings.

**Outcome: happened, to me, in writing.** I wrote the sentence "because every proposal
has to pass the gate, no posting outside the persona's locations can reach a reviewer"
into the claim graph before putting it in the README. The checker found it had no
evidence and there was none to find. It is recorded as the removed claim `C19` in
[`../graph/graph.md`](../graph/graph.md). This is the premortem entry I am least
comfortable about, because I predicted the error and then made it anyway.

## P4 — The evaluation set is too easy

**Predicted:** cases chosen by the person who built the filter will be cases the filter
handles. A set the agent passes 7 of 7 has measured my imagination, not the agent.

**Outcome: partly falsified, which is the good direction.** Two of seven predictions were
wrong (`E3`, `E6`), and `E6` — a posting that states plainly it cannot sponsor a visa —
was proposed when I expected it to be skipped. In the separate fool-the-agent run, one of
three predictions was wrong and two of three attempts got through. The set was not easy
enough to be useless, and it was still written by me.

## P5 — The skip rate gets quoted as a safety property

**Predicted:** "the agent skips 57% of what it sees" sounds like caution and is not. A
skip rate measures how much of a chosen set the filter rejects; choose a different set
and get a different number.

**Outcome: happened in draft, caught before submission.** `reports/evalset.md` states the
denominator and the per-case codes next to the rate, and the rate is never quoted without
the number of cases. It also includes SEEDED cases, which is why the report says no number
including them describes a live board.

## P6 — The two environments agree because they are the same environment

**Predicted:** running the tests twice proves nothing if both runs are the same Python on
the same architecture reading the same files.

**Outcome: happened, and then I did it again in this very entry.** The first version of
this paragraph said the tests pass "in the cloud container and in the Linux VM on my Mac
— two architectures, two Python versions (3.14 and 3.10.12)". A read-only review on
2026-12-13 (finding 13) pointed out that no evidence file for either run existed and
that the only trace of a test run in the folder was a `cpython-313` bytecode file —
Python 3.13, which is neither version I claimed. It was right. The 3.14 figure was JS4's
macOS Python, carried over from memory into a sentence about JS5.

[`../reports/environments.txt`](../reports/environments.txt) now holds captured output
rather than remembered numbers, and the sign-off's "Checked" table rests on that file.
The environments are now three, and the third is the one that matters for the word
"macOS": x86_64 / Python 3.13.18 in the cloud container, aarch64 / Python 3.10.12 in
the Linux VM on my Mac, and arm64 / Python 3.14 in macOS's own Terminal, which I ran
myself. The three captures read 68, 61 and 63 tests, because the suite grew between
them; `reports/environments.txt` says so rather than quoting one number three times. The VM lives on a Mac and is not macOS, and the first version of this entry
would have let that pass.

This is the entry I wrote to be careful about exactly this, and it is the entry that got
it wrong. The pattern is the one in P3: stating a limit is not the same as believing it.

## P7 — The claim graph checks that files exist

**Predicted:** the cheap version of a link checker resolves a path and stops. Then a
document can cite a file that says the opposite of what the citation claims.

**Outcome: avoided, and then nearly reintroduced.** `graph/check_claims.py` and
`packet/linkcheck.py` both require a string that must occur in the target. Two of my
assertions were wrong on the first run — one named `scorer.py` where the file is
`score.py` — and the checker caught both. A checker that only resolved paths would have
passed the first of those and failed to notice the second.

## P8 — The packet is ten islands

**Predicted:** ten documents with no working links between them.

**Outcome: being tested by `python3 -m packet.linkcheck`, whose result is in
[`../reports/linkcheck.md`](../reports/linkcheck.md).** Every cross-document link carries
a string the target must contain. The count of links and the count that resolved are both
reported, and a link whose target does not say what the link says is a failure, not a
warning.

## Links out of this document

- `../failure/PREDICTION.md` — contains `The controlled failure, predicted before it is
  triggered`
- `../graph/graph.md` — contains `Claims removed`
- `../reports/evalset.md` — contains `Skip rate`
