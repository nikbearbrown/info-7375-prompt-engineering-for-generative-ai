# What is on the exam: INFO 7375 Prompt Engineering for Generative AI, Fall 2026

**Updated 2026-11-30.** This page lists what Professor Bear has said students must know for the exam, from his exam notes of 2026-11-09, 2026-11-16 and 2026-11-18. If he says something different in class, what he says in class wins.

## Executive summary

- **What it tests:** using the course's terms precisely to direct an AI agent and to audit what it hands back. Concepts, not dates or names, and the things an AI cannot do for you: deciding what to do, checking the result, and owning the outcome.
- **On the exam:** how a language model works at overview depth; prompts and system prompts; context; agents and the agent loop; retrieval (RAG); tools and MCP; skills and scripts; delegating to other agents; agentic patterns at the level of the three classes (reasoning, workflow, loop check); and seeing, stopping and checking an agent's work.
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
| Agents and the agent loop | An agent is a language model in a loop that can act: it proposes an action, a program runs it, the result comes back, and it proposes again until a stop condition. "Finished" means the loop stopped, not that the answer is right. A workflow fixes the order of its steps in code; in an agent the model picks the next step | 8, 32 |
| Checking an agent's work | An agent's claim is testimony; evidence is something you can check without going through the agent. Valid format is not a true answer. A good result makes checking easy, for example every item links to its source. How hard you check should match how bad it is to be wrong | 7, 9, 10, 33, 41, 50 |
| Retrieval (RAG) | It looks facts up in a document collection and puts them in the prompt. It does not retrain the model, and it does not guarantee it looked up the right fact. How a model gets information newer than its training data | 12, 18 |
| Tools and MCP | What a tool is. What MCP is: an open standard that connects an AI application to tools and data. MCP is not trust: a valid connection says nothing about whether a tool is safe. Discover, decide, invoke. How MCP differs from an API, REST, function calling and the command line | 13 to 16, 39 |
| Skills and scripts | A skill is a folder of instructions for one kind of task, which a model reads and may follow differently each time. A script gives the same output every time. Hand work with one exact right answer to a script or tool. A system prompt is for what applies to every request; a skill is for one kind of task | 47, 48 |
| Delegating to other agents | What a sub-agent is: it has a context of its own. Delegating the task does not delegate the responsibility. A delegation contract is the explicit, written agreement for delegated work, and it works best as structured data such as JSON. Check what comes back, and plan for work that never comes back. Fan-out and fan-in: split independent work across workers, and make every worker return the same structure so the results can be combined | 17 |
| Agentic patterns | What an agentic pattern is: a reusable structure for which steps run, in what order, and what triggers the next one. The three classes: reasoning (the model decides the next step), workflow (code decides), and loop check (a check decides whether to go round again). Be able to look at a system and say which class it is | [agentic-patterns](../agentic-patterns/README.md): start with the three-classes deck |
| Seeing and stopping a run | Observability and the trace; provenance; stop conditions written before the run starts; the harness (the program around the model); sandboxes; need to know: give an agent only what its task needs | 11, 30 to 34, 40 |
| Words to keep apart | Verification and validation; baseline; chain of thought as a story, not proof; effort (how thoroughly the model works on a task); instruction files such as CLAUDE.md | 35, 37, 43 to 45 |

## Questions you can expect

- **MCP gets at least two questions:** at least one multiple-answer question and at least one case.
- **What the AI should do and what the human should do is a big part of the exam.** At least one case makes that split the point.
- **One multiple-answer question asks what a skill is.**
- **A recognize-the-class question:** you are shown a system and asked whether it is a workflow or an agent, or which class of pattern it follows.
- **A multiple-answer statement about "next word prediction" is false.** The model predicts the next token.

## Not on the exam

- **The A2A (agent-to-agent) protocol.** Delegating to another agent is still on the exam.
- **The 20 individual agentic patterns.** Know what a pattern is and the three classes.
- **Formulas.** Softmax and temperature by idea only.
- **Layer widths, recurrent networks, dates and names.**

## Not settled yet

- **Fine-tuning and training** (cheat sheet items 19 to 29: what fine-tuning is, hyperparameters, checkpoints, LoRA, Hugging Face, access tokens). The cheat sheet covers them, but whether they are on the exam, and how deep, is Professor Bear's to say.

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

- **The cheat sheet is a draft, and it is behind this page.** It was last updated on 2026-11-16 and Professor Bear has not signed it off. It does not yet have the 2026-11-18 topics: skill versus script, sub-agents, system prompt versus skill, workflow versus agent, the delegation contract, fan-out and fan-in, and the three classes of pattern.
- **The two case practice exams in this folder are older.** They have seven cases and six multiple-answer questions. They are still good practice for the method.
