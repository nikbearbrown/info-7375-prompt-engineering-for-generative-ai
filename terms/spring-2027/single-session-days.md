# Spring 2027 · The six one-session days

**Summary.** In spring 2027, six course weeks get one 100-minute class day instead of two: weeks 1, 2 and 6 (because of Martin Luther King Jr. Day, Presidents Day and the first day of term), weeks 13 and 14 (two course weeks share the week of Apr 12), and week 15 (Patriots Day). Each of those days must fit a 100-minute lecture and a 100-minute lab into one meeting. The plans below are defaults. Each keeps the lab's prediction, the deck slides that carry the lab's claim, and the lab steps that produce the record. The rest of the deck goes with the chapter reading, and the last lab step becomes practice after class. Slide numbers are the order in each week's deck. Change any of it; the [schedule](README.md) and Canvas are unaffected.

Drafted by Claude on 2026-12-11 for the instructor to edit. No plan has been timed in a real room.

## Week 1 · Wed Jan 13 · Randomness and first prompts

The first class of the term, so ten minutes go to starting the course.

| Minutes | What | From |
| --- | --- | --- |
| 0–10 | Course start: what the course builds, Claude Code on the Northeastern account (no API key), the course repository, Canvas for every date | — |
| 10–15 | Write the prediction: in four fresh conversations, how many will call posting 8189374 RELEVANT, and does agreement make it right? | Lab: predict |
| 15–40 | Lecture: slides 2, 3, 7, 10, 21, 24, 26, 27, 30, 33 | [Deck](<../../decks/Chapter 1 · Next-token prediction and sampling.html>) |
| 40–90 | Lab steps 1–4: your own labels first, four fresh conversations for each posting, the tally | [Run sheet](../../labs/01-randomness-and-first-prompts.md) |
| 90–100 | Lab step 6: three lines on what the tally shows, what it does not, and which check would settle it | Run sheet |

**After class:** lab step 5 (the lesson's sampler at temperatures 0.5 and 2.0); slides 4–6, 8–9, 11–20, 22–23, 25, 28–29 and 31–32, with Chapter 1. Most of Part one, what a language model does, moves to the reading.

## Week 2 · Wed Jan 20 · Prompt contracts and evaluation

| Minutes | What | From |
| --- | --- | --- |
| 0–5 | Write the prediction: how many of the five sample responses pass the validator, and does a valid-JSON response that says something false pass? | Lab: predict |
| 5–30 | Lecture: slides 2, 3, 8, 9, 11, 14, 18, 19, 21, 23, 27 | [Deck](<../../decks/Chapter 2 · Prompt contracts and evaluation.html>) |
| 30–95 | Lab steps 1–4: the labelling rule and ten hand labels before any prompt runs, the validator on the five samples, the baseline contract on the five development postings, one change and a rerun | [Run sheet](../../labs/02-prompt-contracts-and-evaluation.md) |
| 95–100 | Write which prompt you will take to the held-out postings, and why, before you see them | — |

**After class:** lab step 5 (both prompts on the five held-out postings, format pass and agreement reported separately); slides 4–7, 10, 12–13, 15–17, 20, 22, 24–26, with Chapter 2.

## Week 6 · Wed Feb 17 · Claude Code and evidence-based diff review

Job-Search Agent 2 is due at the end of this week.

| Minutes | What | From |
| --- | --- | --- |
| 0–5 | Write the prediction: if the location mode goes from soft to hard, which of the seven kept postings drop out, and would Aarav miss any? | Lab: predict |
| 5–30 | Lecture: slides 2, 3, 6, 8, 9, 12, 19, 22, 24, 28 | [Deck](<../../decks/Chapter 6 · Claude Code and diff review.html>) |
| 30–95 | Lab steps 1–5: issue and scope first, the smallest change from Claude Code, the recomputed kept list, `review()` on the real change set, the regression list and the decision | [Run sheet](../../labs/06-claude-code-and-diff-review.md) |
| 95–100 | Record the decision (accept, revise or reject) and its reason | Run sheet |

**After class:** slides 4–5, 7, 10–11, 13–18, 20–21, 23, 25–27, with Chapter 6. The lab fits whole because it has five short steps.

## Week 13 · Mon Apr 12 · Evaluation and human approval gates

Weeks 13 and 14 share this calendar week, one day each.

| Minutes | What | From |
| --- | --- | --- |
| 0–5 | Write the prediction: after a second posting joins the keep list, does the old approval still count, and does one with a blank approver? | Lab: predict |
| 5–30 | Lecture: slides 2, 3, 5, 9, 11, 14, 17, 19, 21, 25, 28 | [Deck](<../../decks/Chapter 13 · Evaluation and approval gates.html>) |
| 30–90 | Lab steps 1–4: the approval predicate first, the fingerprint and the recorded decision, the changed keep list, the blank approver | [Run sheet](../../labs/13-evaluation-and-approval-gates.md) |
| 90–100 | Write what made the old yes stop counting, in one sentence a reviewer could check | — |

**After class:** lab step 5 (expiry and a single-use decision id, with an expired and a replayed decision); slides 4, 6–8, 10, 12–13, 15–16, 18, 20, 22–24, 26–27, with Chapter 13.

## Week 14 · Wed Apr 14 · Team governance and applied ethics

| Minutes | What | From |
| --- | --- | --- |
| 0–5 | Write the prediction: what status does `assess()` give each of the four register entries? | Lab: predict |
| 5–30 | Lecture: slides 2, 3, 5, 7, 11, 13, 14, 17, 20, 21, 24, 27 | [Deck](<../../decks/Chapter 14 · Governance and ethics.html>) |
| 30–90 | Lab steps 1–3: the base entry in plain words, the four entries through `assess()`, the two watches that differ only in retention and write authority | [Run sheet](../../labs/14-team-governance-and-ethics.md) |
| 90–100 | Lab step 4: one person outside Aarav the watch could affect, and how they could challenge it | Run sheet |

**After class:** slides 4, 6, 8–10, 12, 15–16, 18–19, 22–23, 25–26, with Chapter 14.

## Week 15 · Wed Apr 21 · Supervised agentic capstone

The last class. Job-Search Agent 5 is due ten days after it, on May 1, in finals week; see [instructor decisions](../../docs/instructor-decisions.md).

| Minutes | What | From |
| --- | --- | --- |
| 0–5 | Write the prediction: what the validator says for the complete packet, without evidence.md, and with filler in its place, and which of the three a human reviewer would fail | Lab: predict |
| 5–25 | Lecture: slides 2, 3, 9, 10, 12, 17, 20, 21, 23, 27 | [Deck](<../../decks/Chapter 15 · Supervised capstone.html>) |
| 25–85 | Lab steps 1–4: the reviewer's rubric first, the packet from your lab records, the validator three ways, one expected failure on purpose | [Run sheet](../../labs/15-supervised-capstone.md) |
| 85–100 | Lab step 5: review a classmate's packet with your rubric and write the decision | Run sheet |

**After class:** slides 4–8, 11, 13–16, 18–19, 22, 24–26, with Chapter 15. Step 5 stays in class because it needs a classmate in the room.
