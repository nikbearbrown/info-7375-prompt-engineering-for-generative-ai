# 2. Data boundary: Fair Rate

> **Authorship.** Claude Code (Opus 5.5) drafted this on Dec 17, 2026, from Hemanth's D8 and D5 in [roadmap.md](../roadmap.md). Hemanth's D8 words: "mask name and address too, keep records but delete the bill and keeping the test bills are safe as they're synthetic". Items marked *(Claude's proposal)* await Hemanth.
>
> **Status:** draft, before any code.

Labels follow the course's categories: public, synthetic, internal, personal, unknown.

| Data | Label | Where it comes from | Where it's kept | How long | How it's deleted |
|---|---|---|---|---|---|
| Basic service prices (tariff PDFs and pages) | public | National Grid M.D.P.U. 1-26-F, 1-26-G, 1-26-H; eversource.com (EMA and WMA pages); unitil.com Schedule SR | `data/rate_table.csv`, each row cited and dated | the whole project | never deleted; rows replaced only by Hemanth's reviewed edits |
| AG report figures | public | Massachusetts Attorney General, March 2026 | cited in the docs only | — | — |
| Synthetic test bills and answer keys | synthetic | made by the bill generator | `bills/` (practice and test sets; the test set is locked by hash); `eval` runs also keep a copy of each in `runs/eval-<set>/<id>/` | the whole project | kept: "keeping the test bills are safe as they're synthetic" |
| An uploaded bill (a PDF or photo) | **personal** in the real product; synthetic in this build | the person using Fair Rate | `runs/<id>/` while the run is active | **until the answer is shown**; a deferred run waits **12 hours** (each deferral restarts the clock, and an expired run is removed only when a command starts or the web page is drawn: review #10, Dec 20) | the file is deleted when the answer is shown, or when a deferred run expires |
| OCR text of the bill | personal (derived) | `read_bill` | in memory and `runs/<id>/` until the answer | same as the bill | deleted with the bill |
| **Masked text sent to Claude** | personal, masked | `read_bill`, after masking the **account number, name and address** | sent to Anthropic's API, only after Gate 1 approval | Anthropic's API data policy applies (cited in SOURCES; accepted by Hemanth Dec 19) | can't be recalled once sent, which is why Gate 1 exists |
| Model replies (fields, wording) | derived | the Claude API | `runs/<id>/model_calls.jsonl`; saved replay answers in `replay/` | kept with the records | — (the `replay/` copy is written outside the run's policy and is not deleted with the run; `replay/` is gitignored since Dec 20, review #7) |
| Run records (fields, approvals, fingerprints, answer) | derived, with no name, address or account number | the controller | `runs/<id>/` | **kept** (D8); no time limit unless Hemanth sets one | deleted by hand |
| Anthropic API key | secret | Hemanth | environment variable only; never in files, the image or git | — | — |
| Claude's factual log | internal | Claude Code | `FRICTIONAL-NOTES.md` | the whole project | — |

## Exclusions

- **No real bills** enter the repository or the evaluation. All 200 test bills are synthetic.
- **Hemanth's own bill**, if he looks at it to make the synthetic layouts more realistic, stays on his computer and is never sent to Claude or committed.
- The `.env` file and any key are listed in `.gitignore`.

## Known limit

Masking names and addresses reliably on real bills is hard. **Gate 1 is the backstop**: the person sees exactly what would be sent, and refuses if anything personal shows. See [gates.md](gates.md). *(Claude's note.)*

## Links

- What the system can read and send: [action-surface-map.md](action-surface-map.md)
- The two gates: [gates.md](gates.md)
