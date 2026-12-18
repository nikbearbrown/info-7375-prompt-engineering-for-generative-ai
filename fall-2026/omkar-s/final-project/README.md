# Inbox Reply Agent — INFO 7375 Final Project

> **Status (2026-12-18): Phase 0 — skeleton only. Nothing is implemented or has run yet.**
> This README is updated as each phase lands; anything not listed under "What ran" has not run.

**Student:** Omkar Salian · **Course:** INFO 7375, Fall 2026 · **Language:** TypeScript (Node 22)

## What it is
An agent that works through a **synthetic** mailbox for a fictional persona: it reads and
classifies messages, drafts replies and calendar holds, and queues them. Nothing is "sent"
until a person approves the exact draft at a human gate; sending only writes to a local
`outbox/` folder and never leaves the machine.

## Change from the October pitch
My October pitch was a job-search agent, which is what the course mostly builds toward. When I sat down to plan the final project, I wanted to try something different instead of just extending that same idea. Claude gave me a few options, and I picked the inbox reply agent because email feels like a much more natural place to test strict boundaries—like keeping untrusted messages from triggering bad actions or sending anything before I actually approve it.

## Where the agentic parts live
| Requirement | Location |
|---|---|
| Loop (observe → decide → act → record → stop), exits, budget | _not built yet_ |
| Tools + permission policy enforced in code | _not built yet_ |
| Memory / state | _not built yet_ |
| Stop condition (not "the model said done") | _not built yet_ |
| Human gate bound to what the approver saw | _not built yet_ |

## Toolchain
- Node.js 22 LTS (developed on v22.16.0), npm 10
- git
- Pinned in `package.json` / `package-lock.json`: typescript 7.1.2, tsx 4.23.16, vitest 5.1.2,
  zod 4.6.7, prettier 3.10.3, @types/node 22.20.8
- Style: Prettier (`.prettierrc.json`: single quotes, width 100), TypeScript `strict` mode
- No LLM API key or local model: all runs use the deterministic `ScriptedModel` (fixture output)

## Commands
_To be added in Phase 2. Planned: `npm ci`, `npm test`, `npm run agent -- --mailbox fixtures/dev`._

## What ran / what did not
- Ran: nothing yet.

## Layout
```
gate/        my short-version gate answers (written before any implementation)
packet/      the ten Chapter 15 documents
src/         agent code
tests/       contract and unit tests (written before the code)
fixtures/    synthetic mailbox: dev/, heldout/ (frozen), failures/
eval/        evaluation runner and results
evidence/    raw outputs and logs, each labeled fixture / model / human
scripts/     link checker, packaging
```

See also: [FRICTIONAL.md](FRICTIONAL.md) · [SOURCES.md](SOURCES.md)
