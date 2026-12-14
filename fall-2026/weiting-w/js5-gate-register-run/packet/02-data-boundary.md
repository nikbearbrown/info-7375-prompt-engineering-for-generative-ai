# 02 — Data boundary

The full table is [`REGISTER.md` §1](../REGISTER.md). This document is the boundary
itself: the line between what may cross into this repository and what may not, and what
the line is made of.

## What is inside

Public board responses, captured by GET against three documented endpoints, kept as the
boards returned them. A fictional persona. Derived artifacts — the corpus, the
decisions, the proposal, the reports — all recomputable from the captures. My name and
the timestamps of my own approvals.

## What is outside, and stays outside

My real résumé. My real contacts. My real application tracker. My conversation
transcripts. None of these has ever been in a capture, a commit, or a prompt sent to a
model for this assignment. The persona exists so that the filter can be exercised
against something that looks like a candidate without a real candidate being in a public
repository.

## What the boundary is actually made of

Three things, in decreasing order of strength:

1. **The absence of a fetch path.** Nothing in this folder opens a socket, so there is
   nothing to cross the boundary with. An earlier version of this paragraph added
   "JS4's budget sets `network_connections: 0` and its netguard enforces it", which a
   review on 2026-12-13 (finding 4) correctly called borrowed enforcement: no module
   in `js5-gate-register-run` imports JS4's netguard or its caps, so neither can fire
   here. The absence of a fetch path is the real boundary and it is an absence, not a
   control — a future commit that adds one meets no check.
2. **Path capabilities.** JS4's `plan/caps.py` matches path globs segment-wise, and
   `out/` is the only directory this folder writes to. Crossing it raises
   `PermissionDenied`.
3. **My own discipline.** Everything in "what stays outside" is held there by me
   deciding not to put it in. There is no check. [`REGISTER.md` §3.2](../REGISTER.md)
   lists this honestly as a rule rather than a control.

The third is the weakest and covers the most important data. That asymmetry is the
boundary's real shape, and pretending otherwise would be the easiest overclaim in this
packet.

## The direction nobody checks

The boundary is drawn around what goes *in*. What comes *out* is one markdown file of
links, which cannot carry personal data because it contains none. But the repository is
public, so everything inside the boundary is also outside it, permanently, in a history I
cannot rewrite. "Deleted" means deleted from my laptop.
[`REGISTER.md` §1.1](../REGISTER.md) says so rather than quoting a retention period I
cannot enforce.

## Links out of this document

- `../REGISTER.md` — contains `public data goes in and stays; personal data never goes
  in`
- `../../js4-plan-evidence-memory/PLAN.md` — the plan whose budget forbids network access
- `../APPROVAL.md` — contains `It has no authority outside this folder.`
