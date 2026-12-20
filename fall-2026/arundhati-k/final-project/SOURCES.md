# Sources

**What the brief asks:** what you used, what you wrote, what Claude contributed, third-party licenses.

## What I wrote
- 2026-12-13 16:34 EST: packet/brief.md §1–7. Asked whether any AI tool helped, I answered "No, all mine" (my answer in chat, recorded here by Claude Code).
- 2026-12-13: eval/HOLDOUT.md — row count, D1–D5 table, "What this sample can and cannot show". Asked whether a tool helped, I answered "own word" (2026-12-13 16:40 EST).
- 2026-12-19 14:24 EST: holdout companies and sources — my statement in chat, verbatim: "I independently selected and verified the company examples, labels, and source information."
*Next line: my text, sent in chat 2026-12-20, pasted verbatim by Claude Code (Claude gave a format sample for an invented
library agent and pointed out that "the evaluation" could be read as the eval script, which Claude wrote).*
* 2026-12-13 to 2026-12-20: I wrote and revised the final project packet, including the evaluation documents, holdout labels, reference sheet, audit note, transfer reflection, SIGNOFF, PREDICTIONS, FRICTIONAL, and demo script. The README table "What is where" describes the packet files, and sections contributed by Claude Code are labelled in the relevant documents.

## What Claude Code (claude-opus-5-5) contributed
- 2026-12-13: the folder skeleton — file names, headings, and questions quoted from the assignment brief. No answers.
- 2026-12-19 15:24 EST: draft answers to plan points 1–6 (sponsor-check step, steps 1–2 matching the code, budgets, release, ambiguous employer, edge checks), given at my request; I reworded them in packet/plan.md draft 2 and made the decisions.
- 2026-12-19: a filled example row set, a sample prediction and a sample plan, all about invented companies or an invented library agent, as format references.
- 2026-12-20: the demo video's title slide (words from the README title and my intro script), the synthetic voice track
  (Kokoro-82M `af_heart` via `kokoro-onnx`, MIT/Apache-2.0, run locally, reading my script verbatim with a
  pronunciation map), and the ffmpeg edit that times my screen recording to the voice. The script and the screen
  recording are mine. Details: README "Demo recording".
- 2026-12-13: copied JS5 and the sponsor matcher in unchanged, reduced the sponsor CSV to six columns, ran the copied tests (PROVENANCE.md).

## Other AI tools
*My text, sent in chat 2026-12-19, pasted verbatim by Claude Code (format sample for an invented library agent).*

* ChatGPT (OpenAI), December 2026:
   * `data-boundary.md`: used it to find the relevant Northeastern data-classification guidance and clarify the policy wording. I reviewed the source and made the data-classification decisions.
   * `action-surface-map.md`: used it to help organize my understanding of the tools, permissions, tests, and code locations into a table.
   * `PREDICTIONS.md` and evaluation documents other than `HOLDOUT.md`: used ChatGPT to discuss wording and structure. I recorded my own predictions, selected and labelled the holdout examples, and checked the SEC EDGAR references. ChatGPT did not help write `HOLDOUT.md` or `reference-sheet.csv`.
   * `packet/audit-note.md` and sign-off documents: used ChatGPT to discuss reviewer findings, improve explanations, and review wording. I checked the evidence and made the final decisions.
   * `FRICTIONAL.md`: used ChatGPT for wording suggestions and to organize reflections. I reviewed and finalized the entries.
   * Final reflections and packet documents: used it for wording suggestions and grammar improvements. I reviewed and finalized the content.
* No other AI tools were used for my SEC EDGAR source checks, final holdout decisions, or final sign-off decisions.

## Data and third-party code (with licenses)
- 80 Days to Stay sponsor dataset, MIT License (© 2025 Nik Bear Brown): six tool columns only — see PROVENANCE.md.
- My own earlier code (JS3–JS5, co-op sponsor check): see PROVENANCE.md for commits.
