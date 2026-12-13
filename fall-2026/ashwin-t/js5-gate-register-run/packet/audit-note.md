# Audit note and Gap Account

## 1. My prediction of what a reviewer will find (written before any review)

My own words, typed in chat on 2026-12-13 shortly before 14:24 ET (the time of the commit that added this text) and pasted verbatim by Claude Code. Committed
before the reviewer was asked anything.

I expect the reviewer to identify:

* Conflicting location fields passing the filter.
* Missing enforcement of explicit sponsorship restrictions.
* Overly restrictive filtering of Engineer II positions.
* Limited recovery testing, since the controlled failure covers only one simulated 404 scenario.

## 2. The review

Claude (`claude-opus-5-5`, a fresh headless call with read-only tools) reviewed a copy of this folder at commit
`11ab4839`, without this file, on 2026-12-13 19:24:59–19:28:26 UTC. Its 15 findings, F1–F15, are saved unchanged
in [review/2026-12-13-claude-review/reply.md](../review/2026-12-13-claude-review/reply.md), with the prompt and
command. No classmate or TA reviewed this folder.

## 3. My rulings on each finding

To come (my words).
