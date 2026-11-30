# What is on the exam: INFO 7375 Prompt Engineering for Generative AI, Fall 2026

**Updated 2026-11-30.** This page lists what Professor Bear has said students must know for the exam, from his exam notes of 2026-11-09, 2026-11-16 and 2026-11-18. If he says something different in class, what he says in class wins.

## Executive summary

- **What it tests:** using the course's terms precisely to direct an AI agent and to audit what it hands back. Concepts, not dates or names, and the things an AI cannot do for you: deciding what to do, checking the result, and owning the outcome.
- **On the exam:** how a language model works at overview depth; fine-tuning and training; prompts and system prompts; context; agents and the agent loop; retrieval (RAG); tools and MCP; skills and scripts; delegating to other agents; instruction files (CLAUDE.md and AGENTS.md); agentic patterns at the level of the three classes (reasoning, workflow, loop check); and seeing, stopping and checking an agent's work.
- **Not on the exam:** the A2A (agent-to-agent) protocol, the 20 individual agentic patterns, formulas, layer widths, recurrent networks, and dates or names.
- **Format:** 100 points. Five cases at 10 points each, and ten multiple-answer questions at 5 points each. You may bring a cheat sheet that you write yourself. The format, the scoring and how to practise are in the [README](README.md).
- **One page of the terms:** the [cheat sheet](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/CHEAT-SHEET.md). It is a study aid for writing your own sheet, not the sheet you bring in.

## Topic by topic

The item numbers are the cheat sheet's.

| Topic | What to know | Cheat sheet |
|---|---|---|
| How a language model works | A model predicts the next **token**, not the next word. Tokens and embeddings. The transformer's two parts, at overview depth. Softmax turns scores into probabilities and temperature changes how spread out they are: know the idea, not the formula. A program does exactly what its rules say; a language model predicts likely text | 1 to 5 |
| Fluency | A fluent answer is not a correct one. The more smoothly an output reads, the more you trust it and your own judgment of it | 9, 36 |
| Prompt, system prompt and context | A prompt is the request for this turn; a system prompt is standing text that applies to every request. Context is everything the model sees for this request, and what it does not see it does not know | 38, 46 |
| Who does what | AI can draft, compute, retrieve, test and challenge. The human decides, checks and owns the result, and signs off. State your goal and write your own plan before you ask the agent for its plan | 6, 49 |
| Agents and the agentic loop | An agent is a language model in a loop that can act. One turn: the model proposes an action, the program around it runs it and records the result, the result goes back to the model, and it proposes again, until an exit (laid out step by step below). "Finished" means the loop stopped, not that the answer is right. A workflow fixes the order of its steps in code; in an agent the model picks the next step | 8, 32, 54 |
| Checking an agent's work | An agent's claim is testimony; evidence is something you can check without going through the agent. Valid format is not a true answer. A good result makes checking easy, for example every item links to its source. How hard you check should match how bad it is to be wrong | 7, 9, 10, 33, 41, 50 |
| Retrieval (RAG) | It looks facts up in a document collection and puts them in the prompt. It does not retrain the model, and it does not guarantee it looked up the right fact. How a model gets information newer than its training data | 12, 18 |
| Tools and MCP | What a tool is. What MCP is: an open standard that connects an AI application to tools and data. MCP is not trust: a valid connection says nothing about whether a tool is safe. Discover, decide, invoke. How MCP differs from an API, REST, function calling and the command line | 13 to 16, 39 |
| Skills and scripts | A skill is a folder of instructions for one kind of task, which a model reads and may follow differently each time. A script gives the same output every time. Hand work with one exact right answer to a script or tool. A system prompt is for what applies to every request; a skill is for one kind of task | 47, 48, 51, 53 |
| Delegating to other agents | What a sub-agent is: it has a context of its own. Delegating the task does not delegate the responsibility. A delegation contract is the explicit, written agreement for delegated work, and it works best as structured data such as JSON. Check what comes back, and plan for work that never comes back. Fan-out and fan-in: split independent work across workers, and make every worker return the same structure so the results can be combined | 17, 52, 55 |
| Agentic patterns | What an agentic pattern is: a reusable structure for which steps run, in what order, and what triggers the next one. The three classes: reasoning (the model decides the next step), workflow (code decides), and loop check (a check decides whether to go round again). Be able to look at a system and say which class it is. The patterns in each class are listed below | 56; [agentic-patterns](../agentic-patterns/README.md): start with the three-classes deck |
| Fine-tuning and training | On the exam (Professor Bear, 2026-11-30). The five things a system can change, and that only training changes the weights. What fine-tuning is, and when to use fine-tuning, retrieval or a system prompt: behavior goes in the weights, knowledge in the context. Held-out data, and what a lower training loss does and does not show. Hyperparameters, tuned on validation data and never the test set. A progress bar is completion, not progress; overfitting. Checkpoints. LoRA and quantization at overview depth. An access token is a password | 19 to 29 |
| Seeing and stopping a run | Observability and the trace; provenance; stop conditions written before the run starts; the harness (the program around the model); sandboxes; need to know: give an agent only what its task needs | 11, 30 to 34, 40 |
| Instruction files: CLAUDE.md and AGENTS.md | An instruction file is standing text that the program around the model loads into the context at the start of every session: how to work in this project, what never to do, and which check to run. CLAUDE.md is the file Claude Code reads; AGENTS.md is the tool-neutral file other coding agents read. They carry over between sessions, which the model's own memory does not. They are context, a request, not a gate: a rule that must hold is enforced outside the model. Whoever can edit the file steers the agent. Keep the file thin, because it is loaded every session: it holds what every task needs and points to other Markdown files (a DESIGN.md, a FIGMA.md, an UNREAL.md) or skills for the detail of a particular kind of task | 43 |
| Words to keep apart | Verification and validation; baseline; chain of thought as a story, not proof; effort (how thoroughly the model works on a task) | 35, 37, 44, 45 |

## The agentic loop, laid out

An agent is a language model in a loop that can act. The agentic loop is that loop. One turn has four steps:

1. **Propose.** The model reads its context and proposes one next action: a tool call with its arguments, or "finish" with an answer. The model only asks; it runs nothing. (The chapter calls whatever proposes the *policy*.)
2. **Run.** The program around the model checks that the action is allowed and runs it. (The chapter calls this program the *controller*; common usage also says *harness*.)
3. **Observe and record.** The result of the action, the *observation*, is written to the *trace*: the turn, the action and what came back.
4. **Feed back and repeat.** The observation goes back into the model's context, and the model proposes again.

The loop repeats until an **exit**. Every exit is a decision someone wrote down before the run:

| Exit | What it records | What it does not show |
|---|---|---|
| Finished | A finish action arrived, carrying whatever answer it carried | That the answer follows from anything observed, or that the task is done |
| Incomplete | The model had no next action before the budget was spent | That the task is done, or that it is impossible |
| Budget exhausted | Every turn that was allowed has been used | That the work was finished, or that the model had nothing more to propose |

Three jobs stay separate: something **proposes** (the model); something **runs, records and stops** (the controller); and someone else **judges** whether the result is right (a person, or a check a person designed). So "done" hides two different stops: the controller ends the *run*, and only the check closes the *task*. A stopped loop is not a right answer.

Also know: the unit of the budget (turns, tool calls, tokens or time are different limits); activity is not progress, because a longer trace is only more recorded activity; and a loop earns its place only when the next action depends on what the last one found, so ask first whether the task needs a loop at all. There is more than one agent loop, so when one is described, read its steps: who proposes, who runs, what comes back to the model (in some loops the result is fed back, in others it is only recorded), who holds the stop, the unit of the budget, and the exits. A system that can search, read files or run code is acting; one that only returns text is not, even with the same model.

Read it in [chapter 4](../chapters/04-the-agent-loop.md). It is item 8 on the cheat sheet.

## Agentic patterns, laid out

*On the exam: what a pattern is, the three classes, and telling which class a system belongs to. The individual patterns are listed so you can recognize the classes; you will not be asked to define each one.*

An agentic pattern is a reusable structure for an agent's work: which steps run, in what order, and what decides the next one. It is a rule about the steps, not a prompt template. Every pattern sits on top of the agentic loop above, and the patterns fall into three classes. The classes are three answers to one question: **who or what decides the next step?**

| Class | What decides the next step | Good at | Weak at |
|---|---|---|---|
| **Workflow patterns** | The code. The steps and their order are fixed in code; a model may do some of the steps but never chooses them | Predictable, cheap to run, easy to test step by step | Handles only the cases its builder planned for |
| **Reasoning patterns** | The model. Each time round the loop it reads what it has and picks the next step or tool | Can change course when a result surprises it | Harder to predict and to test; every result it reads uses up context |
| **Loop patterns (loop checks)** | A check. A step repeats until a real check passes, then stops | Keeps a long run honest: the work is not done until the check says so | Fails when the check cannot fail, or when the maker is also the checker |

**The five workflow patterns** (from Anthropic's "Building effective agents"):

| Pattern | What it does | Use it when |
|---|---|---|
| Prompt chaining | Fixed steps; each step's output feeds the next, with checks between | The task splits cleanly into known steps |
| Routing | Sort the input, then send it down a specialized path | Different kinds of input need different handling |
| Parallelization | Run pieces at once: split the work, or ask several times and vote | The pieces are independent, or one answer is not trustworthy enough |
| Orchestrator-workers | One model breaks the task up, hands the pieces to workers and combines the results | You cannot know the subtasks in advance |
| Evaluator-optimizer | One model drafts, another judges against criteria, repeat | There is a clear standard to judge against |

**The five reasoning patterns** (from *Design of Agentic Systems*, chapter 3):

| Pattern | How it runs | Typical failure |
|---|---|---|
| ReAct | Think, act with a tool, observe, think again | The context fills up on long tasks |
| Plan-and-Execute | Write the whole plan, then carry it out | Keeps following a plan that has gone stale |
| ReWOO | Plan every tool call first, then run them all at once | Cannot change course when a result surprises it |
| Reflection | Do the work, grade it against a rubric, revise | Grades itself too kindly, unless the rubric can be checked from outside |
| Tree-of-Thoughts | Try several lines of reasoning, score them, prune | Cost grows fast with every branch |

**The loop patterns** (the instructor's grouping of the Forward Future Loop Library). A loop is a prompt, plus a real check, plus a stop rule:

| Pattern | Shape | Fails when |
|---|---|---|
| Measure, change one thing | Baseline, one change, re-measure, keep only if better | The benchmark shifts between runs |
| Burn down a worklist | Scan, fix the top item, rerun the same scan | The agent "wins" by hiding findings or narrowing the scan |
| Change with proof | Reproduce the problem, make the smallest change, attach proof | The only proof is the agent saying so |
| Maker is not the checker | One builds; a different reviewer checks against fixed criteria | The reviewer is the same model in a different prompt |
| Evidence ledger | Every claim gets evidence for and against, then a verdict | Missing evidence is treated as disproof |
| Replay until clean | Rerun from a truly clean start until it passes | Leftover state makes it look fine |
| Plan before building | Question the plan until independent readers would build the same thing | Requirements are invented to force agreement |
| Standing watch | On a schedule: look, do one bounded thing or nothing, leave a record | It has more authority than intended |
| Audit, gate and handoff | Inspect read-only, give a verdict with evidence, hand control to a person | A "go" is read as permission to act |

(A tenth group, controlled experiments, is for studying agents, not for doing work.)

Three rules hold across all of them: start with the simplest design that works (one model call, then a workflow, then an agent); using a model does not make something an agent, because a workflow can call a model at every step and the code still decides what happens next; and every loop needs a check that can fail, run by someone other than the maker.

The decks are in [agentic-patterns](../agentic-patterns/README.md): start with the three-classes deck, then the one-page [CRITICAL-PATTERNS.md](../agentic-patterns/CRITICAL-PATTERNS.md). It is item 56 on the cheat sheet.

## Questions you can expect

- **MCP gets at least two questions:** at least one multiple-answer question and at least one case.
- **What the AI should do and what the human should do is a big part of the exam.** At least one case makes that split the point.
- **One multiple-answer question asks what a skill is.**
- **Know what CLAUDE.md and AGENTS.md are** (Professor Bear, 2026-11-30): what they are for, when they are loaded, and what they cannot do. Know that they should be fairly thin, and that they point to other Markdown files or skills for the detail a particular task needs.
- **A recognize-the-class question:** you are shown a system and asked whether it is a workflow or an agent, or which class of pattern it follows.
- **A multiple-answer statement about "next word prediction" is false.** The model predicts the next token.

## Not on the exam

- **The A2A (agent-to-agent) protocol.** Delegating to another agent is still on the exam.
- **The 20 individual agentic patterns.** Know what a pattern is and the three classes.
- **Formulas.** Softmax and temperature by idea only.
- **Layer widths, recurrent networks, dates and names.**

## Where to study

| What | Where |
|---|---|
| The terms on one page | [Cheat sheet](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/CHEAT-SHEET.md) |
| Every term, by chapter | [Course glossary](../glossary/GLOSSARY.md) |
| Each tested term in plain words | [Jargon glossary](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/GLOSSARY-jargon-midterm.md) |
| The core terms, by theme | [Exam terms: the compact list](../docs/exam-terms/Exam%20terms%20-%20compact%20list.md) |
| Agentic patterns: the one-page list and the decks | [agentic-patterns](../agentic-patterns/README.md) |
| Format, scoring and the two case practice exams | [README](README.md) |
| A study plan | [How to prepare](HOW-TO-PREPARE.md) |
| Multiple-answer practice | [Six practice exams](https://github.com/nikbearbrown/interview-bank/tree/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/practice-exams) and the [question bank](https://github.com/nikbearbrown/interview-bank/blob/main/info-7375-prompt-engineering-for-generative-ai/ma-exams/question-bank/INDEX.md) |

## Two things to know about the study material

- **The cheat sheet is a draft.** Version 0.4 (2026-11-30) covers every topic on this page, including the 2026-11-18 ones in its items 51 to 56. Professor Bear has not signed it off.
- **The two case practice exams in this folder are older.** They have seven cases and six multiple-answer questions. They are still good practice for the method.
