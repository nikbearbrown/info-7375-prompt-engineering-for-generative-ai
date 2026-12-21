# Answer-key decisions before sealing, part 2, and the first dev gate

**Lavanya R · written 2026-12-19, after reading the first dev gate screen (code `80db0a4a`, `out/dev-2026-12-19/gate.md`) and before anything ran or the held-out set was sealed.** Saved unchanged.

1. Yes. Line 13 is the correct flag line for rows 3 and 13.
2. Yes, commit and seal the held-out set now. Include the agreed verdicts and flag lines before sealing.
3. Yes. An incorrect unclear on a working fixture counts as a false alarm. Count each fixture once, even if it contains several false alarms.
4. Refuse it. Requirements like `Python 3.11` describe prerequisites. The extractor should count actionable instructions, including vague actions like “set up your database.” After sealing, adjust the prompt using the dev set and show me the new gate.
5. Keep it. (The machine name in the gate transcript stays.)
