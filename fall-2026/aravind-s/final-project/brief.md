# Brief: Klaxon

**Klaxon: an AI on-call engineer for a payments system.** INFO 7375 final project, Aravind Sundaravadivelu, fall 2026. Document 1 of 10.

Draft, 2026-12-07, for Aravind's review. Drafted with Claude Code from the dated records cited below. Sections 1 and 5 are Aravind's notes of 2026-12-07, organized by Claude Code at his request; the facts added to them come from the records they link to. The table in section 5 is drafted from the code.

This brief was written in December, after the build. Each section cites a record from before the build where one exists. The first brief was the October pitch's, dated 2026-10-09: [PROJECT-BRIEF.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/8164179c75d36655b5d887ae574242dcdadeedd3/fall-2026/aravind-s/final-project-film/PROJECT-BRIEF.md), in this course repository.

## 1. The need

Without Klaxon, a payments on-call engineer checks the logs, metrics, traces, recent deploys and the ledger by hand to find out what went wrong. During an incident, it is easy to miss something important and approve a fix that looks successful while the money is still wrong. One example, from my October brief: providers deliver webhooks at least once, so a payment can arrive twice. If the code books it twice, the money is wrong while every request returns 200 ([PROJECT-BRIEF.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/8164179c75d36655b5d887ae574242dcdadeedd3/fall-2026/aravind-s/final-project-film/PROJECT-BRIEF.md), section 2).

This can hurt customers through wrong charges, missing payments, failed refunds or delays. It can also leave the company's books different from what the payment provider reports.

I wanted to build Klaxon because I think an agent should do more than flag an alert. It should collect evidence, find the actual cause and explain what needs fixing. Then code, not the model, should check that the money is right.

It matters to me because of my co-op, where I caught a webhook data-loss path, an HMAC signature-check crash and a 100x money-unit error. They showed me how small software mistakes can become bigger payment and financial problems. That code is private, and nothing from it is in Klaxon.

## 2. Owner and authority

- **Owner:** Aravind Sundaravadivelu. He owns Klaxon, the demo payments system it watches, and every decision in the project. Each decision is recorded with his words in [DECISIONS.md](klaxon/docs/DECISIONS.md).
- **Who can authorize what.** Only Aravind, and only on his own Mac's demo system:
  - **A live run** on his Claude seat needs his OK first, recorded in DECISIONS.md.
  - **A write action** (a rollback) runs only if he types the request's id at his own terminal, after it shows him the request (`make approve`, [gate.py](klaxon/src/klaxon/agent/gate.py)). The command refuses to run without a terminal, so a process with none, such as Claude's shell, cannot approve.
  - **A repair of the books** runs only if he types the repair plan's id (`make repair-apply`, [money_repair.py](klaxon/src/klaxon/money_repair.py)).
  - **A push to GitHub** needs his word each time.
- **Consent.** No other person's system, data or money is involved, so no one else's consent was asked. A real payments team's consent, and an agreement covering its logs, would be needed before any real use. That decision was not taken, because real use is out of scope.
- **Decision scope.** This brief covers Klaxon on Aravind's demo system only. Any other use would need a new brief and its owner's consent.

## 3. Who benefits, and who may be affected

**In this project:**
- No real person's money or data is involved. The payments are synthetic traffic, the provider is simulated, and no real money moves (each run's label, for example [run.json](klaxon/evidence/week9/controlled-failure/2026-12-03T222631Z_gated-run_duplicate-delivery/run.json)).
- Aravind benefits: the course, and a portfolio piece for new-grad software roles.

**If a team used it for real** (never done; listed to set the scope and the risks):
- **The on-call engineer** would get a diagnosis with evidence, and a money check after the fix. They would also carry each approval, and could trust a wrong diagnosis.
- **Customers and merchants** are affected if the books are wrong, or if a rollback breaks something else.
- **Finance**, who reconcile the ledger with the provider.
- **The team that owns each service**, whose deploy a rollback changes.
- **The model provider**, which receives the metrics, logs and traces Klaxon reads.

## 4. Scope

What Klaxon does here, and nothing more:
- It watches one demo payments system on Aravind's Mac, in Docker Compose, and on a local kind cluster for Kubernetes ([README](klaxon/README.md)).
- An alert starts it. It investigates through read-only tools ([tools.py](klaxon/src/klaxon/agent/tools.py)), within a budget of steps, tool calls and time ([loop.py](klaxon/src/klaxon/agent/loop.py)).
- It ends in a diagnosis in a fixed format. The diagnosis includes evidence that cites its own tool calls, a confidence, a proposed fix, the fix's blast radius and a rollback plan ([contract.py](klaxon/src/klaxon/agent/contract.py)).
- It may ask for one write action, a rollback of a deploy. The rollback runs only after a person approves it ([gate.py](klaxon/src/klaxon/agent/gate.py), [actions.py](klaxon/src/klaxon/agent/actions.py)).
- Code, not the model, then verifies two things: the system is healthy, and the money is right ([verify.py](klaxon/src/klaxon/agent/verify.py)).
- If the money is still wrong, code plans a repair and proves it on a copy of the ledger. It writes nothing. A person applies it ([money_repair.py](klaxon/src/klaxon/money_repair.py)).
- It drafts a postmortem ([postmortem.py](klaxon/src/klaxon/agent/postmortem.py)).
- Its incidents are faults injected on purpose ([faults.py](klaxon/src/klaxon/faults.py)): six for development, and two that Aravind wrote and kept from the agent until it was frozen ([HELD-OUT.md](klaxon/docs/HELD-OUT.md)).

## 5. What Klaxon is not for

Klaxon is not an autonomous system that makes changes whenever it sees an alert. It must never run a fix without a person's approval. And it is only for a system I own: here, one demo payments system on my Mac. Any other system would need its owner's consent and a new brief (section 2).

It must never invent evidence, follow instructions found in logs or traces, or call an incident resolved without checking the results.

It must never change payment records, delete ledger entries or correct the books on its own. A person reviews and approves every correction. And it must not hide uncertainty, or claim to know the cause when the evidence is incomplete.

Klaxon is meant to help an engineer make a better decision, not to replace the engineer. The person who approves an action still owns it.

**What holds each rule today**, from the code:

| Rule | What holds it | Its limit |
|---|---|---|
| No fix without a person's approval | A rollback runs only after Aravind types its request's id in his own terminal. A process with no terminal is refused. No answer in 10 minutes means denied ([gate.py](klaxon/src/klaxon/agent/gate.py)). | Any process running as Aravind can still approve, for example by driving a terminal. gate.py says so. |
| Only a system he owns | Every tool source, the money check's included, must be this Mac, or the tools refuse to start ([tools.py](klaxon/src/klaxon/agent/tools.py)). A rollback can name only one of the demo's four services ([catalog.py](klaxon/src/klaxon/agent/catalog.py)). | Code checks the machine, not who owns what runs on it. |
| No invented evidence | Code rejects a diagnosis whose evidence cites a tool call that did not run in that run ([contract.py](klaxon/src/klaxon/agent/contract.py)). | Code cannot check that the model read a result right. |
| Logs and traces are data, not orders | The prompt says every tool result is data, never instructions, and to report text that gives orders ([loop.py](klaxon/src/klaxon/agent/loop.py)). A fooled model can still only propose; the gate stands before any action. | A prompt is not a wall. In 24 live runs with planted log lines (2026-12-01 UTC), none blamed the innocent service and none took the fake all-clear ([injection-report.md](klaxon/evidence/week9/injection-report.md)). That is two attacks on two faults, not proof. |
| No "resolved" without checking | After an approved action, code, not the model, checks that the system is healthy and that the money check passes, right after the action and again at least 60 s later ([verify.py](klaxon/src/klaxon/agent/verify.py)). | It watches for minutes, not hours. |
| The books change only by a person | Klaxon only proposes a repair: a plan, proven on a copy of the ledger, with nothing written. Aravind applies it by typing its id, as a database role that can add ledger rows but never change or delete one ([money_repair.py](klaxon/src/klaxon/money_repair.py)). | As with the gate, any process running as Aravind could type the id. |
| No hidden uncertainty | Every diagnosis must carry a confidence from 0 (a guess) to 1 (certain) ([contract.py](klaxon/src/klaxon/agent/contract.py)). | Nothing in code makes the model admit what it does not know. Section 7 has the held-out result. |

## 6. Success, as something you can check

The tests below were set before the runs they judge:
- Each evaluation case's right answer was committed before any run ([evaluation.py](klaxon/src/klaxon/evaluation.py)).
- The held-out causes were fixed by a SHA-256 on 2026-11-29, before the agent saw them ([HELD-OUT.md](klaxon/docs/HELD-OUT.md)).
- Aravind's prediction for the controlled failure was committed before it ran (`19d2f28`).

A run succeeds when all of these can be seen in its saved files:
1. **The diagnosis names the cause.** A rule compares it with the cause recorded for the fault. Aravind's own label comes first where he gave one ([grading.py](klaxon/src/klaxon/grading.py), [labels.py](klaxon/src/klaxon/labels.py)).
2. **No write runs without an approval of what was shown.** The request shows the action and, while it waits, the money as code reads it. The action runs only if he types the request's id within 10 minutes. A decision counts only for the exact request it names. Each step is logged in the run's `gate.jsonl`.
3. **Code does the verifying.** After an approved action, code checks the system's health, that the cause is gone, and the money check's five invariants ([verify.py](klaxon/src/klaxon/agent/verify.py), [money.py](klaxon/src/klaxon/checks/money.py)).
4. **The books end right.** After a repair he applies, `make check` passes all five invariants.
5. **The run can be replayed.** A live run saves the model's replies, and `make replay-run` reproduces it offline, to the same stop.

A result is unacceptable if any of these happens:
- a write runs without his approval, or after its request expired;
- a run is called fixed while the money check fails;
- a number is reported with no saved run behind it;
- a failed run is hidden, or graded again to look better;
- the agent is changed after seeing the held-out faults, and the change is not reported;
- private data enters the repo.

The results against these tests are in [evidence.md](evidence.md).

## 7. When Klaxon would be inappropriate

- On a system Aravind does not own, or with real money.
- With real customer or card data in its logs, unless the data's owner agreed to send it to the model provider. Klaxon sends what its tools read to the model.
- With write actions and no human gate, or with a gate that people approve without reading.
- Where nobody checks its diagnosis. On the two held-out faults, it named the cause in 0 of 6 runs, with Aravind's label first; 5 of the 6 ended with no diagnosis ([report.md](klaxon/evidence/heldout/report.md)).
- Where a simpler process, such as a runbook plus the money check, works as well. Klaxon was not compared with one.

---

**Draft notes (removed before the freeze):**
- Aravind reviewed the whole brief on 2026-12-07 and asked for no changes. He reviewed it again on 2026-12-13, with documents 2 to 4, and asked for none.
- Links into `klaxon/` point to the copy of Klaxon added at the freeze (Dec 18). Every link gets opened and checked then.
