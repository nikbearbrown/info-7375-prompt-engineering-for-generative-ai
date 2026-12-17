# Transfer reflection: Klaxon

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026. Document 10 of 10.

In Aravind's words, written on 2026-12-16. The evidence line under each part is the record's.

## 1. What I'll hand to an agent more readily

I would hand off implementation work once I have made the main design decisions and defined what the code and tests should accomplish. An agent can help turn those decisions into working code, write supporting tests, and handle repetitive implementation tasks. This lets me spend more time checking the results and deciding whether they actually meet the requirements.

- Evidence: [SOURCES.md](SOURCES.md), sections 2 and 3, on who did what. One example: on 2026-10-19 he chose the rollback as the one write action and `make approve` in his own terminal ([DECISIONS.md](klaxon/docs/DECISIONS.md#L406), lines 406 and 407; recorded in `89f0695` at 09:34 UTC), and the gate's code came 27 minutes later (`85cf80c`, 10:01 UTC: "the approval gate, the rollback action, and the deploy log").

## 2. What I'll keep practicing

I want to keep improving at evaluating technical decisions using evidence instead of relying on an agent's confidence or explanation. I practiced this by making predictions before the runs, labeling 74 diagnoses, reviewing the evidence behind the results, and evaluating the reviewer's nine findings. I want to continue getting better at identifying what the evidence actually supports and where I should reject or question a conclusion.

- Evidence: his two predictions, each committed before its run: [`19d2f28`](klaxon/evidence/week9/controlled-failure/prediction.md) and [`75ec1f7`](klaxon/evidence/demo/prediction.md); the 74 `label.json` files ([gates.md](gates.md), section 3); his verdicts on the review's nine findings ([audit-note.md](audit-note.md), section 2); his own checks of 2026-12-16 ([audit-note.md](audit-note.md), section 8).

## 3. One decision I kept, and why it stays mine

I kept the decision that an agent can recommend a rollback or repair but cannot apply it without my approval. These actions can change the system and affect the financial records, so I need to inspect the evidence and understand the proposed change before authorizing it. I am accountable for that decision, not the agent.

- Evidence: [brief.md](brief.md), section 5: "It must never run a fix without a person's approval"; the project's rule that only Aravind approves ([DECISIONS.md](klaxon/docs/DECISIONS.md#L619), line 619); the gate ([gate.py](klaxon/src/klaxon/agent/gate.py)); 12 of the 13 rollbacks approved by him, by typing the request's id at a terminal before it expired, and two of the three repair plans applied by him the same way ([gates.md](gates.md), sections 2 and 3; [SOURCES.md](SOURCES.md), section 2). The other approval and repair, on 2026-12-13, were typed by a script the coding agent ran, at his request, to film a run for a video ([gates.md](gates.md), section 3).

## 4. Ship, narrow, defer, or stop

**Criteria I chose:** Expected benefit, data exposure, consequences of actions, strength of evidence, reversibility, review effort, consent, maintenance requirements, and unresolved risks.

**Ship:** The evidence supports keeping Klaxon available for the limited demonstration described in the project brief: one synthetic payments system running locally, with human approval required before a repair or rollback.

**Narrow:** Keep its use limited to that demonstration. Do not use it to operate real payment systems, handle customer data, or make operational decisions without independent human checks.

**Defer:** Any expansion beyond the demonstration should wait until the held-out diagnosis problem is addressed, the incorrect verification headlines are corrected, the approval gate's identity limitations are addressed, and an independent comparison with a runbook is completed.

**Stop:** Stop any proposed use where the system is not owned or authorized by the operator, where real money or customer data could be affected without adequate safeguards, where human approval is absent, or where a simpler runbook and money check provide the same benefit with less risk.

**My decision:** Narrow. The project demonstrates useful investigation, repair verification, and human-controlled action in a synthetic environment, but the current evidence does not support broader operational use. The 0-of-6 held-out result and the cases where verification passed while the money was wrong are important limitations.

**Conditions, owner, review date:** I am responsible for maintaining the current limits and deciding whether to expand the project. Any expansion requires stronger held-out results, corrected verification behavior, better approval identity assurance, and an independent runbook comparison. Review again before any proposed change in scope; no expansion date is currently set.

**What would change it:** Consistent results on independently held-out faults, evidence that incorrect money states cannot be presented as successfully verified, stronger approval identity controls, successful independent setup, and evidence that Klaxon provides value beyond a simpler runbook-based process.

**What this packet does not establish:** It does not establish that Klaxon is safe for production, reliable on unseen faults, suitable for real payments or customer data, better than a runbook, or capable of proving who submitted an approval. It also does not establish that the system will work on a clean machine or in another environment.

- Evidence: [audit-note.md](audit-note.md), section 5, rows 2, 4, 5, 15 and 16, section 3.3 (verification "passed" with the money still wrong, 8 of 12 at the check of 2026-12-08; 9 of 13 at `eb8ac19`), and sections 7 and 8; [brief.md](brief.md), sections 4, 5 and 7; [evidence.md](evidence.md), section 8 (the six held-out runs) and section 9 (its limits, the missing comparison with a runbook among them).

---

**Draft notes (removed before the freeze):**
- His text as he sent it on 2026-12-16, word for word, under his standing word of that day ("do what's best for the project"), except: the title and the heading levels, set to the packet's pattern; and in section 4's last line, "on every clean machine or environment" made "on a clean machine or in another environment", since no run so far was on a clean machine ([audit-note.md](audit-note.md), sections 7 and 8). The title, the two lines under it and the evidence lines are the record's.
- Links into `klaxon/` point to the copy of Klaxon added at the freeze (Dec 18). Each target exists at `eb8ac19`.
