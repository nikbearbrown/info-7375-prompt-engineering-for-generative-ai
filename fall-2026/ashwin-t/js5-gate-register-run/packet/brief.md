# 1. Brief

**What the agent is for.** A read-only job watch for the fictional persona Supriya Sharma (entry-level software
engineer, Boston preferred, US). It reads two public Greenhouse boards (klaviyo, hubspotjobs), keeps a versioned
memory of what it has seen, applies the inherited JS3 filter, checks every claim in its report against the raw
responses, and proposes a shortlist. In JS5 the shortlist is a **proposal**: it is released only through
[the gate](gates.md), after my approval and a live recheck.

**The question for JS5** (assignment brief): would I rely on this agent for my own search tomorrow? My answer is in
[transfer-reflection](transfer-reflection.md).

**What it never does:** apply, email, message, log in, or call any host but `boards-api.greenhouse.io`
([REGISTER.md R3](../REGISTER.md), [the allow-list](../agent5/config.py)).

**History.** [JS1](../../js1-contract-and-watch/CONTRACT.md) wrote the contract and a one-board watch;
[JS2](../../js2-loop-tools-diff/GATE.md) a bounded loop and diff; [JS3](../../js3-filter-tool-score/FILTER.md) the
filter (v1.1 is used here unchanged, [FILTER.md](../FILTER.md)); [JS4](../../js4-plan-evidence-memory/PLAN.md) the
plan, evidence checks and versioned memory that JS5 copies ([README](../README.md)).
