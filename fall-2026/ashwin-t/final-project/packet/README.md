# The packet — ten documents

Ashwin Thankachan · INFO 7375, Prompt Engineering for Generative AI · Fall 2026

This is the index of the Chapter 15 packet for **TraceCase**. Ten documents, in the order they are
meant to be read. Each line says what the document contains and whether it exists yet.

Back to the [project README](../README.md).

---

## Status, and how to re-check it

The **Present** column below was true when this index was last edited, on **2026-12-20**. It is a
snapshot typed by a person, so it can go stale the moment somebody adds a file — and it did, which
is recorded below rather than quietly fixed. Do not trust it — re-derive it:

```bash
python3 scripts/claimcheck.py      # from the project root
```

`claimcheck` opens every link in every document, including the ones on this page, and names the ones
that do not resolve. When a document did not exist, this index linked to it anyway so the gap showed
up in a tool's output rather than being hidden by an omission. **All ten now exist**, and
`claimcheck` reports 0 broken links across the repository.

---

## The ten documents

| # | Document | What it contains | Present |
|---|---|---|---|
| 1 | [brief.md](brief.md) | The problem, who it is for, and what counts as success — the statement the rest of the packet is held against. | yes (**§1 and §6 confirmed by Ashwin 2026-12-19**, and **rewritten by him on 2026-12-20**; his words are §6.1) |
| 2 | [data-boundary.md](data-boundary.md) | Every class of data the system reads and writes, where those bytes live, how each is labelled, and the fact that no code enforces those labels. | yes |
| 3 | [action-surface-map.md](action-surface-map.md) | Everything the system can read, write or send, and the authority each needs — three read-only tools, a write surface confined to `evidence/` and `results/`, and the local and hosted model endpoints. | yes |
| 4 | [plan.md](plan.md) | The plan of operation: the steps from a run folder to an authorised action, the evidence on each edge, every stop path, every refusal path, and where the plan has not been exercised. | yes |
| 5 | [gates.md](gates.md) | The single human gate: `show` / `approve` / `release`, the three versions the fingerprint is taken over, the two 30-minute windows, and the gap the fingerprint does not cover. | yes |
| 6 | [premortem.md](premortem.md) | The failure predicted before the code existed — a person approves one thing and the system runs another — and how it would be caught. The **prediction** predates the code by 62 days; **this document does not**, and §1 and §6 say which is which. | yes (**confirmed by Ashwin 2026-12-19**, with **§2 and §5 rewritten by him on 2026-12-20**; his words are §6) |
| 7 | [evidence.md](evidence.md) | For each claim the project makes about itself: the command that demonstrates it and what that command actually printed on 2026-12-16, failures included. | yes |
| 8 | [artifact.md](artifact.md) | The thing built and how to run it, with real pasted output — what works without an API key, what works without Docker, and a dated comparison of the initial checks with the later live run. | yes |
| 9 | [audit-note.md](audit-note.md) | The adversarial read of this project: findings, Ashwin's ruling on each, the failed cases, and the Gap Account of what this kind of review could never reach — now seven gaps, not six. | yes (**complete**: six rulings and the Gap Account signed off 2026-12-19, §5) |
| 10 | [transfer-reflection.md](transfer-reflection.md) | What of this transfers to the next project, and what was specific to this one, ending in the decision. | yes (**complete**: §3 decided 2026-12-19 — **NARROW** — with §4 and §5 in Ashwin's words) |

**Updated 2026-12-19.** This paragraph read, until that date:

> **Two of the ten do not exist: 1 (brief) and 10 (transfer-reflection).** They are linked above
> anyway, so `claimcheck` reports them as broken links from this file rather than letting an
> omission hide them. Nothing in this repository pretends they are written, and no document that
> does exist should be read as standing in for one that does not.

**All ten documents now exist.** The sentence above was true when written and became false without
anyone updating it — an index that understates its own packet is the same class of error as one
that overstates it, and it was found in a documentation audit on 2026-12-19, not by a tool.

**Nothing in the packet is outstanding as of 2026-12-19.** All four judgements that were Ashwin's
to make were made that day, each in a section of its own carrying his words:

| # | Document | What was his to decide | Where his words are | Was |
|---|---|---|---|---|
| 1 | `brief.md` | §1 *The need* (framing) and §6 *What would make it inappropriate* (judgement) | §6.1, *Ashwin's confirmation, 2026-12-19* | R1 — **done** |
| 6 | `premortem.md` | §2 *Why I expected this particular failure* and §5 *Predictions I got wrong*, retrospective summaries of R2 | §6, *Ashwin's confirmation, 2026-12-19* | R2 — **done** |
| 9 | `audit-note.md` | §4, the Gap Account | §5, *Ashwin's sign-off on the Gap Account* — he accepted all six gaps and **added a seventh**, G7, on human identity and approval provenance | R3 — **done** |
| 10 | `transfer-reflection.md` | §3 **ship / narrow / defer / stop**, plus §4 and §5 | §3, §4, §5 — decided **NARROW** | R4 — **done** |

The other six documents needed nothing from him.

**Updated 2026-12-20.** This block previously listed rows 1, 6 and 9 as outstanding and struck
only row 10. It was written on 2026-12-19 between his R3 and R4 confirmations and was not revised
as R1, R2, R3, R5 and R6 landed over the following hours. The entries were accurate when typed and
stale within the day; they were found by a documentation audit, not by a tool, which is the
recurring defect this packet keeps recording about itself.

Outside the packet, what was his and is now done: `FRICTIONAL.md`'s two reflection sections
(R5, written 2026-12-19) and `SIGNOFF.md` (R6, **SIGNED — NARROW**, 2026-12-19). What is still
open is **the recording link** in `docs/RECORDING.md` and the push with the Canvas upload (R10).
The recording itself (R8) was made on **2026-12-20**, runs 3:21, and the other five of R7's six
values are measured from the file. The stranger run (R9) was performed on **2026-12-20** by Pavithra Prasad and
is written up in [../STRANGER-RUN.md](../STRANGER-RUN.md) §4 and §5. The full list with its current
state is in [docs/SUBMISSION-CHECKLIST.md](../docs/SUBMISSION-CHECKLIST.md) under *Still open*.

No document that exists should be read as standing in for a judgement that has not been made.

---

## Documents outside the packet that the packet depends on

These are not part of the ten, but every one of the ten is held against them:

| File | Why it matters |
|---|---|
| [contracts/CONTRACT.md](../contracts/CONTRACT.md) | Its header dates it 2026-12-14, before implementation, and every module is built against it. **That ordering is asserted, not proven** — the contract and the first code landed in one commit. What git *does* prove, and what it does not, is set out in [premortem.md](premortem.md) §1. |
| [docs/CONTRACT-CHANGES.md](../docs/CONTRACT-CHANGES.md) | Every amendment to the contract after v1, with the reason it was needed. **28 so far** (C-001 to C-028) — this row said "three" until 2026-12-19. |
| [eval/RUBRIC.md](../eval/RUBRIC.md) | The claim-support rubric, frozen before any run. A human scores against it; no code does. |
| [eval/README.md](../eval/README.md) | How the three numbers are computed, and the limits on quoting any of them. |
| [faults/README.md](../faults/README.md) | The 18 scenarios, the five traps, the three unanswerable cases — and the disclosure that all of it is synthetic. |
| [service/README.md](../service/README.md) | The demo service, and the table of what was actually executed against what was only written down. |

---

## Two rules this packet is written under

**Every number must be reproducible from a file.** CONTRACT.md §0.3. If a document states a count,
the file it came from is named beside it. `claimcheck` collects every "N tests" claim across all
documents and prints them together, so two documents disagreeing about the same number is visible
without anyone having to notice it by eye.

**Code decides citation validity; a person decides whether a citation supports the claim.** That
split is the project's central honesty claim (CONTRACT.md §2.2 and §5), and it applies to the packet
too: `claimcheck` can tell you a link resolves, and it cannot tell you the target says what the link
says. The second half is still a reader's job.
