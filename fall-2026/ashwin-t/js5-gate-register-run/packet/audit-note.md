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

My words, typed in chat on 2026-12-13 shortly before 14:31 ET and pasted verbatim by Claude Code, after reading
the review. Claude Code had given me a one-line summary of each finding and one fact (F10: the change demo was
committed after the reviewed commit).

| Finding | Ruling  | Reason and decision                                                                                                                                                                                    |
| ------- | ------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| F1      | Genuine | A failed live check must invalidate the existing approval. **Fix now.**                                                                                                                                |
| F2      | Genuine | The liveness limit conflicts with my five-posting review budget. Support up to five within the request budget and defer anything unchecked. **Fix now.**                                               |
| F3      | Genuine | Explicit sponsorship restrictions should block approval, while unknown sponsorship should trigger an escalation flag. **Fix now.**                                                                     |
| F4      | Genuine | Evidence files could change without invalidating approval. Include all gate-critical inputs in the integrity checks. **Fix now.**                                                                      |
| F5      | Genuine | Showing the same proposal again should not extend its expiry. **Fix now.**                                                                                                                             |
| F6      | Genuine | Both the approved date and board scope must be enforced. **Fix now.**                                                                                                                                  |
| F7      | Genuine | Tests should verify actual behavior rather than give misleading confidence. **Fix now.**                                                                                                               |
| F8      | Genuine | The evaluation should be self-contained and distinguish agent decisions from script-level exclusions. **Fix now.**                                                                                     |
| F9      | Genuine | The documentation overstates independence. The fresh request is separate, but the gate still reads shared records. **Fix now.**                                                                        |
| F10     | Genuine | The planted demo demonstrates a simulated change, not a real posting changing. Reference the newer demo and **leave live change verification as a known gap.**                                         |
| F11     | Genuine | My register contradicts G2. Unknown sponsorship can be reported, but eligibility cannot be confirmed without human review. **Fix now.**                                                                |
| F12     | Genuine | The approval record does not independently authenticate me. Disclose that Claude executed the commands and that ChatGPT helped draft the statements. **Leave authentication as a known gap.**          |
| F13     | Genuine | The evaluation lacks salary manipulation coverage and mixes different rejection mechanisms. Add the missing case and report separate results without overwriting the original evaluation. **Fix now.** |
| F14     | Genuine | The register needs clearer classifications, retention periods, complete file coverage and a defined contest process. **Fix now.**                                                                      |
| F15     | Genuine | The README misstates the starting memory, and not observed does not necessarily mean closed. **Fix now.**                                                                                              |

Preserve the original supervised run, evaluation results and reviewer findings. Record all corrections separately and rerun the affected tests and evaluations so the original failures remain visible.

**Correction to my F12 ruling** (my words, typed in chat on 2026-12-13 after Claude Code pointed out that F12
contradicted my answer that every text listed in SOURCES.md was mine alone; pasted verbatim, the ruling above is left
unchanged):

> Yes please correct it i wrote it not chatgpt

So the F12 disclosure is: Claude Code ran both `approve` commands at my instruction; the two approval statements
were written by me, not by ChatGPT. Authentication stays a known gap.

## 4. Corrections

To come (each fix with its commit; the original records stay unchanged).
