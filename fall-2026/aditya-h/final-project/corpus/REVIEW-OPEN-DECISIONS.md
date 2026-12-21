## Review decisions (resolved by Aditya, 2026-12-19)

Aditya approved the revised reference facts and the corpus freeze, subject to the corrections below. The decisions are his; Claude Code applied them. Details are in `DECISIONS.md`.

1. **Numbers written as words.** The number check now recognises spelled-out percentages, so "Sixty-three percent" and "63%" match.
   - Regression tests cover correct matches and wrong numbers in digits or words.
   - F3 and F9 keep their mechanisms.
   - The check is the same function for A and C.
2. **Author credit.** S09-N1 is kept. Named research authors are credited in `SOURCES.md`, and credit and licence travel with every reproduced excerpt (Gate 1, `brief.md`, `brief.html`). Aditya: research authors are not customers or reviewers, so academic attribution does not breach the data boundary.
3. **Licence conditions.** Aditya confirmed that ProductLens AI, in its academic and portfolio form, stays free and non-commercial.
   - WebAIM, WHO and MDN are kept, with their conditions. MDN's excerpt keeps its share-alike licence.
   - Commercialisation would require a new licence review.
4. **Full page copies.** Approved sources' page copies stay local in `corpus_raw/` until submission. They stay outside git, are never sent to the model, and are deleted after submission. This is a recorded temporary exception to the data boundary.
5. **Baymard and removed sources.**
   - All local copies of removed sources are deleted.
   - The automated fetching is written up as a process mistake in `evidence/process-mistake-automated-fetching.md`.
   - Git history is not rewritten. An assessment and a remediation plan are in `evidence/history-remediation-plan.md`, awaiting Aditya's decision.
   - No automated access to Baymard again: the verifier blocks its host.
6. **W3C excerpt:** left out. ADA.gov (S04-A2) is enough, and its caveat stays visible.
7. **Partial evidence accepted.** Each fact now states its limit: population, date, guidance versus law, vendor source, and correlation versus effect. Feature-specific outcomes stay hypotheses. S08-U1's excerpt now includes "from the third quarter of 2025".
