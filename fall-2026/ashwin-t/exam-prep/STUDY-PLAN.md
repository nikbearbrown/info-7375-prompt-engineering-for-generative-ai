# INFO 7375 final exam: my study plan (Mon Nov 30 → Wed Dec 2)

Built 2026-11-30 from the professor's latest files after pulling `main`:
[WHAT-IS-ON-THE-EXAM.md](../../../fall-2026-exam/WHAT-IS-ON-THE-EXAM.md), the
[professor's cheat sheet v0.5](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/CHEAT-SHEET.md),
[HOW-TO-PREPARE.md](../../../fall-2026-exam/HOW-TO-PREPARE.md),
[EXAM-GENERATOR-PROMPT.md](../../../fall-2026-exam/EXAM-GENERATOR-PROMPT.md) and the
[agentic-patterns folder](../../../agentic-patterns/README.md).
**If Professor Bear says something different in class, what he says wins.**

My own sheet is [MY-CHEAT-SHEET.md](MY-CHEAT-SHEET.md). I fill it in my own words as I finish each phase.

---

## 1. The exam in plain words

**What it tests.** Can you use the course's terms precisely to *direct* an AI agent and *audit* what it hands back? It tests concepts, not dates or names. Above all it tests what an AI can't do for you: deciding what to do, checking the result and owning the outcome.

**How it is run**
- Fully on paper with a pen or pencil. No laptop, no phone.
- You may bring **one cheat sheet you wrote yourself**. The professor's sheet is a study aid for writing yours, not something to bring in.
- 100 points:

| Part | What | Points |
|---|---|---|
| A | 5 cases × 10 pts | 50 |
| B | 10 multiple-answer questions × 5 pts | 50 |

- The duration isn't announced in the repo. Once you know it: minutes per case = (exam minutes − 10) × 0.5 ÷ 5, and minutes per MA question = (exam minutes − 10) × 0.5 ÷ 10. For example, a 90-minute exam gives 8 min per case and 4 min per MA question.

**A case has four parts.** A scenario, the instruction given to an agent, the agent's confident output (with at least one real flaw), then 5 questions:

| Q | Pts | What you write |
|---|---:|---|
| 1 | 3 | The claim that outruns its evidence, quoted, plus a case fact that proves it |
| 2 | 2 | The **exact course term** for that defect, and how it applies here |
| 3 | 2 | One check that **could prove the agent wrong**: what result supports the claim, what result defeats it |
| 4 | 2 | A rewritten instruction the agent could run without asking you anything: correction, limits, what to report |
| 5 | 1 | One or two jargon-free sentences to the decision-maker |

- Any **real** defect you justify earns credit, not just the planted one.
- No real defect with a reason caps the case at 5/10.
- Grammar and length earn nothing.

**Multiple-answer.** Each question has 5 statements, A to E. Each is true or false on its own and worth 1 point. Anywhere from 0 to 5 can be true, so don't look for a pattern.

**Guaranteed on the exam** (professor's notes, 11-18 and 11-30)
- **MCP:** at least 1 case **and** at least 1 MA question.
- **AI should / Human should:** "a big part of the exam". At least 1 case is about this split.
- **One MA question asks what a skill is.**
- **One question asks you to recognize a class.** You're shown a system: is it a workflow or an agent, or which pattern class (reasoning / workflow / loop check) does it follow?
- **CLAUDE.md and AGENTS.md:** what they're for, when they load, what they can't do, why they stay thin.
- **Fine-tuning and training** are on the exam (11-30).
- **A trap to expect:** a statement about "next **word** prediction" is false. The model predicts the next **token**.

**NOT on the exam.** Skip these. The list combines the exam page and the generator's "Do not test" list:
- The A2A protocol. Delegating to sub-agents *is* on it.
- Defining each of the 20 individual patterns. Know only what a pattern is, the 3 classes, and how to tell the class.
- Formulas (including softmax), layer widths, recurrent networks, dates, people's names.
- Chapter material the professor dropped:
  - path containment, traversal and symlink checks
  - idempotency keys and retries
  - optimistic concurrency, version checks, locks, deep copies
  - approval fingerprints, expiry, revocation, replay
  - the mechanics of diff review
  - governance packets, consent and recourse records, capstone files
  - fields or graph structure of a formal plan
  - random seeds as a topic of their own

> This means the Case 1 I gave you earlier (the log-cleanup path check) is **out of scope**. The coach will only give in-scope cases from now on.

---

## 2. Map of the sources: what each one is for

The professor links many files. This is the one table to keep open.

| Source | What it is | Use it for | Trust |
|---|---|---|---|
| [WHAT-IS-ON-THE-EXAM.md](../../../fall-2026-exam/WHAT-IS-ON-THE-EXAM.md) | Scope page, updated 11-30 | Deciding what to study | Highest in the repo (class wins) |
| [Professor's cheat sheet v0.5](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/CHEAT-SHEET.md) | 56 numbered items, each with "Go to" links | **The main thing to learn from.** Every phase below lists its item numbers | Draft, not signed off |
| [Chapters 1–15](../../../chapters/README.md) | The course text | Only when a cheat-sheet item doesn't make sense | Source |
| [agentic-patterns/three-classes.html](../../../agentic-patterns/three-classes.html) | 17-slide deck (open in a browser; ← → keys) | Phase 3: the 3 classes | Source |
| [CRITICAL-PATTERNS.md](../../../agentic-patterns/CRITICAL-PATTERNS.md) | One page: 5 practices + every pattern | Phases 3 and 5 | Draft |
| [Jargon glossary](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/GLOSSARY-jargon-midterm.md) | Each tested term in plain words | Looking up a term you can't define | Draft |
| [Course glossary](../../../glossary/GLOSSARY.md) | Every term, by chapter | Backup lookup | Source |
| [Compact exam-term list](../../../docs/exam-terms/Exam%20terms%20-%20compact%20list.md) | Core terms by theme | Final check you haven't missed a term | Being narrowed |
| [Question bank](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/INDEX.md) | Hundreds of MA questions with explanations, per chapter | MA practice per phase: **use it through [quiz.py](quiz.py)** (section 7), which hides the keys and skips off-scope questions | ⚠ Nov 8 snapshot |
| [6 MA practice exams](https://github.com/nikbearbrown/interview-bank/tree/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/practice-exams) | 20 MA questions each, with `-KEY` files | Speed practice on Tuesday | ⚠ Same caution |
| [practice-exam-01](../../../fall-2026-exam/practice-exam-01.md) / [02](../../../fall-2026-exam/practice-exam-02.md) + keys | Old format (7 cases + 6 MA) | Worked case examples; only the in-scope cases (section 5) | Historical |
| [EXAM-GENERATOR-PROMPT.md](../../../fall-2026-exam/EXAM-GENERATOR-PROMPT.md) | The practice coach (Claude plays it in our chat) | Fresh cases and MA questions, graded | Draft; grading can be wrong |
| [HOW-TO-PREPARE.md](../../../fall-2026-exam/HOW-TO-PREPARE.md) | Study method, defect checklist, term-pair list | Phase 0 and the method side of my sheet | Draft |
| Film [Spending Your Effort](https://youtu.be/Iacxb_FagOA) | Effort setting (item 45) | Phase 2 | |
| Film [Agent Decomposition: Skills vs Tools](https://youtu.be/lEHW1W9xtsI) | Skills, tools, scripts (items 47, 51) | Phase 2 | |
| [Claude Code memory docs](https://code.claude.com/docs/en/memory) | CLAUDE.md (item 43) | Phase 2, optional | Vendor docs |
| [LoRA paper](https://arxiv.org/abs/2106.09685), [QLoRA paper](https://arxiv.org/abs/2305.14314), [HF tokens](https://huggingface.co/docs/hub/security-tokens) | Items 21, 24, 27, 29 | Phase 8, overview depth only | Primary |

**Rule:** learn from the cheat-sheet item. Open the chapter only when the item doesn't click.

---

## 3. Timetable

The professor says the exam is meant to be manageable, so this plan is about 11 hours over two days. **Smart study: test first, then read only what you missed** (section 7 has the details). Each phase follows the same loop:

> 1. **Pretest, cold (10 min):** `python3 quiz.py --phase N -n 5`. Don't read anything first. A low score is fine: it tells you what to read.
> 2. **Read only what you missed (≈25%):** the cheat-sheet items behind your misses, plus the phase's guaranteed topics.
> 3. **Write (≈15%):** your lines on MY-CHEAT-SHEET, in your own words.
> 4. **Post-test (≈30%):** 5 more with `quiz.py --phase N -n 5`, then one coach `drill <topic>` for case practice.
> 5. **Log (≈10%):** for each miss, a one-line rule in ERROR-LOG.md.
>
> Before bed each night, run `python3 quiz.py --review`. Your misses come back, confident errors first.

### Monday Nov 30: foundations and the guaranteed topics (~5.5 h)

| # | Phase | Time | Cheat-sheet items | Coach drill |
|---|---|---|---|---|
| 0 | Orientation: rules, method, logs | 20 min | — | — |
| 1 | How a language model works + fluency | 40 min | 1–5, 9, 36 | `question` ×2 on tokens and temperature |
| 2 | Prompt, system prompt, context, CLAUDE.md, skills, scripts, effort | 75 min | 38, 46, 43, 45, 47, 48, 51, 53 | `drill skills`, `drill instruction files` |
| — | Break | 15 min | | |
| 3 | Agents, the agentic loop, stopping, workflow vs agent, the 3 pattern classes | 75 min | 8, 32, 34, 42, 54, 56 | `drill agent loop`, `drill workflow vs agent` |
| 4 | Tools, MCP, need-to-know, sandboxes | 60 min | 11, 13–16, 39, 40 | `drill MCP` (guaranteed case + MA) |
| — | Break | 15 min | | |
| 5 | Checking an agent's work + the AI/Human split | 75 min | 6, 7, 10, 30, 31, 33, 35, 37, 41, 44, 49, 50 | `drill human and AI split`, `drill verification` |
| — | Before bed: retest today's error log from memory | 15 min | | |

### Tuesday Dec 1: remaining topics, then a full rehearsal (~5.5 h)

| # | Phase | Time | Cheat-sheet items | Coach drill |
|---|---|---|---|---|
| 6 | Retrieval (RAG) + getting new info into a model | 40 min | 12, 18, 22 | `drill retrieval` |
| 7 | Delegating to sub-agents | 40 min | 17, 52, 55 | `drill delegation` |
| 8 | Fine-tuning and training | 60 min | 19–29 | `drill fine-tuning`, `drill held-out data` |
| — | Break | 15 min | | |
| 9 | **Full rehearsal:** type `exam`, timed, on paper, using only your sheet | ~90 min | all | `exam` |
| — | Grade it and log every miss | 45 min | | |
| 10 | Retest all errors, then 5–10 `question` items for speed | 40 min | | `question` |
| 11 | Finalize the cheat sheet: cut to 2 sides, write or print it | 30 min | | |
| — | **Stop early and sleep.** One night's sleep matters less than steady sleep, but don't trade it for cramming. | | | |

### Wednesday Dec 2: exam morning (15 min)
Read side 1 of your sheet, do one `case` and 10 term cards. Nothing new.

### Confirm with the professor or a TA before Tuesday night
1. The exam duration, so you can fill in your minutes per question.
2. Cheat-sheet rules: two-sided? handwritten or typed and printed? The exam page says only "a cheat sheet that you write yourself."

---

## 4. The phases in detail

For each phase:
- **Know:** what you must be able to say without notes.
- **Read:** where to look when you can't say it yet.
- **Practise:** where the questions are.

### Phase 0: Orientation (20 min)
- Read section 1 above. Read the [Part A routine](../../../fall-2026-exam/HOW-TO-PREPARE.md) (section 3: claim → evidence, the defect checklist, the five-part frames) and the Part B routine (section 4).
- Create your error log in [ERROR-LOG.md](ERROR-LOG.md).
- Fill **Side 1, section A–B** of MY-CHEAT-SHEET.

### Phase 1: How a language model works (40 min). Items 1–5, 9, 36
**Know**
- A model is a function with learned weights. A prompt never changes them.
- A language model predicts the next **token**, not the next word.
- An embedding is a vector that captures meaning from use. A token ID is just a label.
- A transformer has two parts. Self-attention learns context; a feed-forward part predicts. Positional encoding adds order.
- Softmax turns scores into probabilities and keeps their order. Temperature changes the *shares*, never the order, and never makes an answer more correct. No formulas.
- A program follows its rules; a model predicts likely text. Let the model generate and let ordinary code check.
- Solve-verify asymmetry; falsifiability. Fluency trap: a smooth answer makes you trust it *and* your own judgment of it.

**Read:** [chapter 1](../../../chapters/01-next-token-prediction-and-sampling.md), [chapter 2](../../../chapters/02-prompt-contracts-and-evaluation.md).

**Practise:** [question-bank 00-foundations](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/00-foundations.md) (**skip** its history and recurrent-network sections), [ch01](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/ch01-next-token-prediction-and-sampling.md), [j01 sampling and tokens](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/j01-jargon-sampling-and-tokens.md).

### Phase 2: Prompts, context, instruction files, skills, scripts (75 min). Items 38, 46, 43, 45, 47, 48, 51, 53
**Know**
- **Prompt vs system prompt.** A prompt is this turn's request. A system prompt is standing text sent with every turn. Both are *requests, not gates*.
- **Context** is everything the model sees for this request. What it doesn't see, it doesn't know. There's no memory between turns: the whole transcript is re-sent each turn. More context isn't always better.
- **CLAUDE.md / AGENTS.md** (guaranteed)
  - Standing text the harness loads at the start of *every* session. CLAUDE.md is Claude Code's file; AGENTS.md is the tool-neutral one.
  - They persist across sessions; the model's own memory doesn't.
  - They're context, not a gate. A must-hold rule goes in a permission, hook, test or protected branch.
  - Whoever can edit the file steers the agent.
  - **Keep it thin.** It's loaded every session, so it holds only what every task needs and points to other Markdown files (DESIGN.md, FIGMA.md) or skills for detail. Importing a file with `@` does *not* keep it thin.
- **Skill** (guaranteed MA)
  - A folder with `SKILL.md`. Only its name and description are always loaded; the body loads when a request matches (progressive disclosure).
  - It's not a tool, not MCP, not a system prompt, not training.
  - Use skills only from trusted sources, because a skill can run code.
- **Skill vs script.** A skill is read by a model, so it can vary from run to run. A script gives the same output every time. Exact work (arithmetic, counting, format checks) goes to a script or tool. "Match the level of specificity to the task's fragility."
- **System prompt vs skill.** Always loaded vs loaded when needed.
- **Effort** is how thoroughly the model works. It's not the model and not temperature. Higher isn't automatically better.

**Read:** cheat-sheet items listed above; films [Skills vs Tools](https://youtu.be/lEHW1W9xtsI) and [Spending Your Effort](https://youtu.be/Iacxb_FagOA). This repo's own [CLAUDE.md](../../../CLAUDE.md) is a real one-line example (`@AGENTS.md`).

**Practise:** [ch02](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/ch02-prompt-contracts-and-evaluation.md), [j02 prompt structure](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/j02-jargon-prompt-structure-and-contracts.md), [j07 prompts to Claude Code](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/j07-jargon-prompts-to-claude-code.md). There are no bank questions on skills or CLAUDE.md yet, so use the coach.

### Phase 3: Agents, the loop, patterns (75 min). Items 8, 32, 34, 42, 54, 56
**Know**
- **The agentic loop.** An agent is a language model in a loop that can act. Each turn:
  1. **Propose:** the model proposes one action, or "finish". It runs nothing.
  2. **Run:** the controller/harness checks the action is allowed and runs it.
  3. **Observe and record:** the result goes into the trace.
  4. **Feed back:** the result goes back into the context, and the loop repeats.
- **Exits:** finished, incomplete, budget exhausted. None of them proves the answer is right.
- **Three separate jobs:** the model proposes; the controller runs, records and stops; a person (or a check a person designed) judges. The controller ends the *run*; only the check closes the *task*.
- **Stop conditions** are written *before* the run. A turn budget caps turns, not time or progress. Activity is not progress.
- **Workflow vs agent.** Who picks the next step? If code does, it's a workflow; if the model does, it's an agent. Calling a model doesn't make something an agent. Start simple: one call, then a workflow, then an agent.
- **3 pattern classes** (recognize the class):
  - **workflow:** code decides
  - **reasoning:** the model decides
  - **loop check:** a check decides whether to go round again

  Learn the names in each class only as examples.

**Read:** [chapter 3](../../../chapters/03-chat-assistant-agent.md), [chapter 4](../../../chapters/04-the-agent-loop.md), [three-classes deck](../../../agentic-patterns/three-classes.html), [CRITICAL-PATTERNS.md](../../../agentic-patterns/CRITICAL-PATTERNS.md).

**Practise:** [ch03](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/ch03-chat-assistant-agent.md), [ch04](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/ch04-the-agent-loop.md), [j03 agents and tools](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/j03-jargon-agents-and-tools.md).

### Phase 4: Tools and MCP (60 min). Items 11, 13–16, 39, 40
**Know**
- **A tool** is an action or information source the harness makes available. The model only *proposes* a call; the harness checks it, runs it and returns the result.
- **MCP** is an open standard connecting a host (through a client) to servers that expose tools, resources and prompts.
  - It runs on JSON-RPC 2.0, over stdio locally or HTTP remotely.
  - Order: initialize → initialized → tools/list → tools/call (course version 2025-11-25).
  - **MCP is not trust.** It answers interoperability, not authorization. A tool's description is the server's own claim. A JSON-RPC error means the protocol failed; `isError: true` means the tool ran and reported a failure.
  - **Discover, decide, invoke:** the person decides which servers and tools are allowed; the agent picks tool, arguments and order; the host enforces.
- **MCP vs API, REST, function calling, CLI.** Servers usually wrap APIs. Function calling is how a model asks for a tool. For an agent with a shell, a CLI tool is often simpler.
- **Need to know.** Grant the smallest capability. Capability ≠ authority.
- **Sandbox.** A sandbox is a contained place to act. A path check isn't a sandbox, and a sentence asking the agent to stay in a folder is a request, not a boundary.

**Read:** [chapter 5](../../../chapters/05-tools-and-permissions.md) (skip the path-containment mechanics), [chapter 8](../../../chapters/08-mcp-from-scratch.md).

**Practise:** [ch08](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/ch08-mcp-from-scratch.md), [j05 MCP](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/j05-jargon-mcp.md), [ch05](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/ch05-tools-and-permissions.md) (skip the path/symlink questions); old practice-exam-01 **Case 4** ("Read-only", says the server).

### Phase 5: Checking an agent's work + the AI/Human split (75 min). Items 6, 7, 10, 30, 31, 33, 35, 37, 41, 44, 49, 50
**Know**
- **AI should** draft, compute, retrieve, test and challenge. **Human should** decide, check and own the result, and sign off. A gate is written *before* you ask. Delegating the task doesn't delegate the responsibility.
- **Your plan first,** then the agent's plan (Plan Mode). Compare them and investigate every difference.
- **Testimony vs evidence.** The agent's claim, including a receipt it hands back, is testimony. Evidence is something you can check without going through the agent. Asking the same kind of model to check itself gives correlated errors.
- **Format validity ≠ factual validity.** Valid JSON can hold a false answer. In the course, a validator checks shape; verification checks substance.
- **Trace and observability.** The agent sees only its context; you see only the trace you kept. "I saved the file" shows something was said, not done.
- **Provenance:** where something came from and who checked it.
- **Cost vs risk.** Match how hard you check to how bad it is to be wrong. Irreversible or external actions need a human approval.
- **Chain of thought** is a story, not proof. **Baseline:** your own version first.
- **Plausibility audit:** a first screen before verifying, not evidence.
- **Results you can verify:** every item links to its source. "Did it exist" and "does it still exist" are different questions.
- **5 practices** ([CRITICAL-PATTERNS](../../../agentic-patterns/CRITICAL-PATTERNS.md)): a testable handoff, decide the split, check the world not the report, prove the check can fail, "cannot verify" is an answer.

**Read:** [chapter 11](../../../chapters/11-tool-use-and-verification.md), [chapter 13](../../../chapters/13-evaluation-and-approval-gates.md) (skip fingerprint/expiry mechanics), [chapter 15](../../../chapters/15-supervised-capstone.md) (only the sign-off idea).

**Practise:** [ch11](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/ch11-tool-use-and-verification.md), [k02 reading agent output](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/k02-reading-agent-output.md) (skip the retry/idempotency items); old practice-exam-01 **Case 2** (approval nobody gave) and practice-exam-02 **Case 3** ("not found").

### Phase 6: Retrieval (40 min). Items 12, 18, 22
**Know**
- RAG looks passages up and puts them in the prompt. It doesn't retrain the model and doesn't guarantee the right fact.
- Relevance ≠ entailment, and a miss is silent.
- A citation claims a link to a source; it doesn't show the source supports the claim. **Check:** open the passage and confirm it says what the answer claims, for the right date, scope and people.
- New information reaches a model only through its input. None of these channels changes the weights.
- **Fine-tuning vs retrieval vs system prompt:** behavior goes in the weights, knowledge in the context. Try cheap and reversible first.

**Read:** [chapter 7](../../../chapters/07-retrieval-and-cowork.md).

**Practise:** [ch07](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/ch07-retrieval-and-cowork.md), [j04 retrieval and training](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/j04-jargon-retrieval-and-training.md); old practice-exam-02 **Case 2** (every answer cites a source).

### Phase 7: Delegating to sub-agents (40 min). Items 17, 52, 55
**Know**
- A sub-agent has its **own context**, its own system prompt and tools, and runs its own loop. It doesn't know what you discussed.
- Keep three questions apart: identity (who is it?), authorization (may it have this task?) and correctness (only evidence answers this).
- **Tool vs skill vs sub-agent vs MCP:**
  - a tool is one action whose result enters *your* context
  - a skill is instructions the same agent reads
  - a sub-agent does a whole sub-task in a separate context
  - MCP is a connection, not a context
- **Delegation contract:** written, ideally JSON. It sets the goal, what's out of scope, inputs, tools, limits and what "done" means. Status is explicit: done, partial, failed or cannot verify.
- A sub-agent's "done" is testimony. Plan for work that never comes back.
- **Fan-out / fan-in:** independent pieces only, and every worker returns the same structure.

**Read:** [chapter 12](../../../chapters/12-memory-and-multiple-agents.md) (skip locks and version checks).

**Practise:** [ch12](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/ch12-memory-and-multiple-agents.md) (skip the concurrency items), coach `drill delegation`.

### Phase 8: Fine-tuning and training (60 min). Items 19–29
**Know**
- **Five things a system can change:** weights, prompt, context, tools, settings. Only training changes the weights.
- **Fine-tuning** continues training a pretrained model on a small, targeted set. It's good for style, format and a narrow skill; it's bad for adding lots of changing facts.
- **Data splits:** train, validation, held-out. Held-out data is touched once, at the end. A lower training loss shows only that the objective fell on the examples it was shown. Prediction ≠ intervention.
- **Hyperparameters:** learning rate (the most important), batch size, epochs, and so on. Tune on validation data, never the test set, and keep every trial.
- **A progress bar is completion, not progress.** Watch training *and* validation loss. Overfitting is when validation loss turns up while training loss keeps falling.
- **Checkpoints:** the best is often not the last.
- **LoRA** trains small adapter matrices on frozen weights. **Quantization** uses fewer bits and is lossy. **QLoRA** is LoRA on a 4-bit base. Overview depth only.
- **Hugging Face:** the Hub hosts models and data; the `hf` CLI does chores, not training.
- **An access token is a password:** never in chat, code or a screenshot.

**Read:** [chapter 9](../../../chapters/09-training-and-configuration.md), [lesson 9](../../../lessons/09-training-and-configuration/docs/en.md).

**Practise:** [ch09](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/ch09-training-and-configuration.md); old practice-exam-02 **Case 1** (perfect router) and **Case 5** (tutor effect). Items 21–29 have no bank questions yet, so use the coach.

### Phase 9–11: Rehearse, retest, finalize
- **Phase 9:** type `exam` to the coach. Answer on **paper**, timed, with only your sheet, then type your answers in. The coach grades each case row by row.
- **Phase 10:** retest every error-log row; then use the [MA practice exams](https://github.com/nikbearbrown/interview-bank/tree/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/practice-exams) for speed. Skip questions on the NOT list.
- **Phase 11:** cut MY-CHEAT-SHEET to two sides. Keep only the lines you actually needed in the rehearsal.

---

## 5. The old practice exams: which cases are still in scope

These are old format (7 cases). Use the in-scope cases as worked examples: read the key *after* trying the case.

| Exam | Case | Planted flaw | In scope? |
|---|---|---|---|
| 01 | 1 Stable labels | Repeatability ≠ correctness (temperature) | ✅ Phase 1 |
| 01 | 2 The approval nobody gave | Simulated human approval in the narration; trace vs testimony | ✅ Phase 5 |
| 01 | 3 The path check | String-prefix containment | ❌ skip |
| 01 | 4 "Read-only", says the server | MCP annotation is the server's claim, not enforced | ✅ Phase 4 (MCP) |
| 01 | 5 The valid plan | Plan graph acyclic but missing dependencies | ❌ skip (formal plan structure) |
| 01 | 6 The version check | Check-then-act race | ❌ skip (concurrency) |
| 01 | 7 Under the threshold | Aggregate rate hides one severe harm | ⚠ optional (cost vs risk idea only) |
| 02 | 1 The perfect router | Tested on training data: overfitting / no held-out set | ✅ Phase 8 |
| 02 | 2 Every answer cites a source | Validator checks shape, not support | ✅ Phase 6 |
| 02 | 3 "Not found" means not found | Empty lookup turned into a fact; non-independent recheck | ✅ Phase 5 |
| 02 | 4 Only two files | Agent's claim vs its own diff stat (scope creep) | ⚠ the claim-vs-evidence idea only; diff mechanics are off |
| 02 | 5 The tutor effect | Association ≠ intervention | ✅ Phase 8 |
| 02 | 6 Retries are safe | Idempotency | ❌ skip |
| 02 | 7 The approved proposal | Approval not bound to content | ❌ skip (fingerprints) |

---

## 6. Using the coach in this chat
Commands: `case`, `question`, `drill <topic>`, `topics`, `hint`, `another`, `exam`.
- Any reply to an open item counts as your attempt. For MA questions, send the letters you think are true, e.g. `BD`.
- The coach's grading can be wrong. If it conflicts with the cheat sheet or glossary, they win; take the conflict to the professor.
- To move through this plan, say **`start phase N`**. I'll give a 5-minute walkthrough, you write your cheat-sheet lines, I check them, then the drill.

---

## 7. Smart study with the question bank (`quiz.py`)

**What the bank is.** 767 multiple-answer questions in the professor's [question bank](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/INDEX.md): about 36 per chapter, plus jargon sets. Each has its key and a "Why" for every statement. The 6 MA practice exams reuse these same questions; for example, exam-01 question 1 is `MA-found.22`. A copy is saved in [bank/](bank/), so it works offline.

**The catch.** In the files, the key sits right under each question, so reading them shows you the answers before you try. [quiz.py](quiz.py) fixes that:
- It shows one question, hides the key until you answer, and scores you statement by statement.
- It explains each statement with the professor's own "Why".
- It logs misses to `QUIZ-MISSES.md`.
- It brings misses back first, confident errors before the rest.
- It **skips 116 questions on topics ruled off the exam**: path checks, retries, concurrency, fingerprints, diff mechanics, governance records, plan graphs, top-p and seeds. That leaves **651 in scope**. `python3 quiz.py --excluded` lists every skipped question and why. If the professor puts a topic back, tell me and I'll un-skip it.

Run it in a terminal from this folder:

```bash
cd fall-2026/ashwin-t/exam-prep
```

```bash
python3 quiz.py --stats
```

| Command | Use |
|---|---|
| `python3 quiz.py --phase 3 -n 5` | Pretest or post-test for a phase |
| `python3 quiz.py --topic MCP` | One topic across all chapters (MCP has 31; try `workflow`, `CLAUDE.md`, `fine-tun`, `held-out`) |
| `python3 quiz.py --review` | Only your misses, confident errors first. Run this every night. |
| `python3 quiz.py --mock` | 10 mixed questions, timed, like Part B |
| `python3 quiz.py --stats` | Progress per phase |

To answer, type the letters you think are **true** (e.g. `BDE`), `-` for none, `s` to skip, `q` to quit. Progress is saved between sessions.

**Don't try to do all 651.** At about 2 minutes each, that's 20+ hours. Do the ~80 below and finish with `--review`:

| Phase | In bank | Do | Notes |
|---|---:|---:|---|
| 1 LM basics | 68 | 8 | |
| 2 Prompts, CLAUDE.md, skills | 61 | 10 | Also `--topic "CLAUDE.md"` |
| 3 Loop, workflow vs agent | 79 | 12 | Also `--topic workflow` (the recognize-the-class question) |
| 4 Tools, MCP | 73 | 12 | Also `--topic MCP` (guaranteed) |
| 5 Checking, AI/Human split | 219 | 15 | Largest pool, so do the guaranteed split first |
| 6 Retrieval | 46 | 8 | |
| 7 Delegation | 23 | 6 | |
| 8 Training, fine-tuning | 34 | 8 | Also `--topic held-out` |

**Gap: the bank is a Nov 8 snapshot,** older than the professor's newest topics. It has only **2 skill questions**, none on effort, few on sub-agents and delegation contracts, and none on "keep CLAUDE.md thin" or the three pattern classes. Those are **guaranteed**, so cover them with the coach in our chat: `drill skills`, `drill instruction files`, `drill pattern classes`, `drill delegation`, `drill effort`.
