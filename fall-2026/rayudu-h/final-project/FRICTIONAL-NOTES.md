# FRICTIONAL-NOTES.md: Claude's factual log (Fair Rate)

> Facts only, written by Claude Code: commands, results, dates. This is **not** Hemanth's account. His own entries go in `FRICTIONAL.md`, in his words.

| When (ET) | What | Result |
|---|---|---|
| Dec 16, 2026, afternoon | Drafted `architecture.svg` and `roadmap.md` at Hemanth's request; reviewed them the same day | 12 problems found and fixed. The list is at the end of `roadmap.md` |
| Dec 16, evening | Research subagent looked up the basic service prices on official pages | National Grid 1-26-G (effective Jul 1, 2026) left the residential fixed price at $0.15372. Eversource East $0.15629 / $0.17323, Eversource West $0.13683 / $0.15934, Unitil $0.16247 / $0.18921 (Feb–Jul 2026 / Aug 2026–Jan 2027). Recorded in `roadmap.md` |
| Dec 17, 00:47 | **Throwaway spike**, at Hemanth's "yes make the sample bill": one synthetic bill made by `Project-proposal-video/_preview/sample-bill/make_sample.py`, outside this folder and not the real generator. It wrote a PDF, a "photo" version (rotated 2.5°, shaded, noise, blur) and an answer key | The answer key (day by day, days = end − start = 29): supplier $126.00, basic service $97.48, difference $28.52 |
| Dec 17, 00:47 | `pdftotext -layout sample-bill.pdf` | every line read correctly |
| Dec 17, 00:47 | `tesseract sample-bill-photo.jpg -` | every dollar amount and kWh value read correctly. The supplier phone **"1-800-555-0100" came out as "4-800-555-0100"**, and the footer's "testing" came out as "esting". A quote check would accept the wrong phone number, and no arithmetic covers it |
| Dec 19, 20:50 CST | Gate committed (`655a9e9`); build started. Project venv: Python 3.12, anthropic 1.x, reportlab, Pillow, numpy, pytest | — |
| Dec 19, ~21:30 | `generator.build()`: 200 synthetic bills (practice 150 = 130 regular + 4 of each tricky type; test 50 = 40 + 2 of each), 104 as photos | — |
| Dec 19, ~21:35 | First full check over **all 200 bills (test set not yet sealed)**: masking, OCR, answer keys | **Masking leaked on 7 photos** (6 names, 4 street lines, OCR debris such as "\| 43 Birch Way" before lines). **Answer key P008 off by 1 cent**: exact 120.295 rounds to 120.30; the day-by-day key summed Decimals and drifted to 120.29; the calculator was right. 30 of 104 photos: OCR did not read the kWh or the charge verbatim (right-side shading). Disclosure: this check's leak list named 2 test bills (T021, T040) before the seal |
| Dec 19, ~21:45 | Fixes, not tuning: exact fractions in the answer keys and one final half-up rounding in the calculator; amounts kept to 2 decimals; masking strips OCR debris before matching (from practice bill P059). Regenerated, then **sealed the test set**: `bills/TEST-SET.sha256` (51 files) | answer keys vs calculator on 182 "done" bills: **0 mismatches**. From here on, tuning uses practice bills only |
