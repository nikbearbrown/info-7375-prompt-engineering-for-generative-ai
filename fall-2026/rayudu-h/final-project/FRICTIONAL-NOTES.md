# FRICTIONAL-NOTES.md: Claude's factual log (Fair Rate)

> Facts only, written by Claude Code: commands, results, dates. This is **not** Hemanth's account. His own entries go in `FRICTIONAL.md`, in his words.

| When (ET) | What | Result |
|---|---|---|
| Dec 16, 2026, afternoon | Drafted `architecture.svg` and `roadmap.md` at Hemanth's request; reviewed them the same day | 12 problems found and fixed. The list is at the end of `roadmap.md` |
| Dec 16, evening | Research subagent looked up the basic service prices on official pages | National Grid 1-26-G (effective Jul 1, 2026) left the residential fixed price at $0.15372. Eversource East $0.15629 / $0.17323, Eversource West $0.13683 / $0.15934, Unitil $0.16247 / $0.18921 (Feb–Jul 2026 / Aug 2026–Jan 2027). Recorded in `roadmap.md` |
| Dec 17, 00:47 | **Throwaway spike**, at Hemanth's "yes make the sample bill": one synthetic bill made by `Project-proposal-video/_preview/sample-bill/make_sample.py`, outside this folder and not the real generator. It wrote a PDF, a "photo" version (rotated 2.5°, shaded, noise, blur) and an answer key | The answer key (day by day, days = end − start = 29): supplier $126.00, basic service $97.48, difference $28.52 |
| Dec 17, 00:47 | `pdftotext -layout sample-bill.pdf` | every line read correctly |
| Dec 17, 00:47 | `tesseract sample-bill-photo.jpg -` | every dollar amount and kWh value read correctly. The supplier phone **"1-800-555-0100" came out as "4-800-555-0100"**, and the footer's "testing" came out as "esting". A quote check would accept the wrong phone number, and no arithmetic covers it |
