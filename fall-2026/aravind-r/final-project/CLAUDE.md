# Readback — agent instructions (INFO 7375 final project, Aravind Ravi)

## What this is
Readback stress-tests the rubric a PM writes to grade an AI feature, before anyone trusts an LLM judge with it.
Input: any rubric (pass/fail clauses) + any set of AI outputs. Two judges grade every output on every clause.
Where they disagree, Readback works out which clause's wording caused it, shows the PM how each judge read
that clause, and asks ONE clarifying question with a proposed clause edit. Nothing is written to a new rubric
version until the PM approves the exact card they saw (approval bound to the card's SHA-256; mismatch refused).
The tool is generic. The evidence covers one feature only: AMI meeting recaps. Never claim more than that.

## Data (_source/ is a read-only snapshot; copy with provenance, never edit)
10 AMI Meeting Corpus meetings (CC BY 4.0): transcript.txt + summary.txt (human-annotated decisions).
Constructed PRD, system prompt, rubric-v0.md (C1–C5). run_feature.py. 10 recaps from 2026-10-14, claude-opus-5-5.
Film docs: EVAL-PLAN.md (planned eval, incl. planted-ambiguity variants), DESIGN.md, CLAIMS.md (ES2010b/C4 example).
Split: dev = ES2010b, ES2007a, IS1003c, IS1005c; held-out = ES2006d, ES2008c, ES2011b, ES2013d, IS1004d, IS1009d.
Held-out is scored exactly once, after I approve; code must refuse a second held-out scoring.

## Generic input format (so anyone can use it)
rubric.md (clauses with ids), items.jsonl (id, output, optional input/context refs), optional labels.csv (human labels),
and a context policy saying which clause's judge may see which context files.

## Toolchain
Python 3.9 standard library only (3.9-compatible syntax), unittest, no pip installs without asking.
Judge providers: fixture (deterministic; tests, demo, stranger run), claude-cli (`claude -p`, tools disabled, empty cwd,
like run_feature.py; my live runs), anthropic (urllib, key from env, optional). Never print, log or commit secrets.

## Rules enforced in code
- Context policy: a judge may read only the context its clause is allowed. AMI rule: only the C1 judge sees summary.txt.
  Any other read is refused with an exception and a policy.deny ledger entry.
- Writes only under out/. A new rubric version only via the gate after a hash match. rubric-v0.md and _source/ are never modified.
- Stop conditions: every clause at or above the agreement threshold; judge-call budget exhausted; revision-round cap reached;
  PM refuses or defers; a question is ready and needs a human. Never stop because a model said it is done.
- Independent check (no model): any quote a judge cites must exist verbatim (whitespace-normalised) in the source it cites.
  Otherwise the verdict is quarantined, rerun once, and shown to me.

## UI
Local, Python stdlib server + one HTML file, vanilla JS, no build step. Must show HOW TO USE it on first load:
1 load a rubric, 2 load outputs (or pick the AMI demo), 3 run, 4 answer Readback's question at the gate.
Screens: clause × item agreement heatmap with click-through evidence; loop timeline with budget and stop reason;
gate card; held-out v0 vs v1. Modes: demo (recorded run, labelled RECORDED + date, no login), fixture, live.
The UI reads the ledger and posts gate decisions only. It cannot call judges or write a rubric.

## How we work
- Read-only until I say "go". Stop at every review point; report exact commands and raw output.
- CONTRACT.md, PREMORTEM.md and tests/contract/ are mine. Don't write or edit them. If a test looks wrong, stop and tell me.
- Honesty: past tense only for what ran. Label MOCK / SEEDED / FIXTURE / RECORDED. Never invent results.
- Git: never commit or push unless I ask. No Co-Authored-By or any other trailers; verify with `git log -1 --format=%B`.
  Never touch other folders under fall-2026/.
