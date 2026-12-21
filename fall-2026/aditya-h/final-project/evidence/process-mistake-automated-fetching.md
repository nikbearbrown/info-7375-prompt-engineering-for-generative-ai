# Process mistake: automated fetching of sites whose terms ban it

Written by Claude Code on 2026-12-19, at Aditya's request. This was Claude Code's mistake, not Aditya's: Claude Code built the corpus and chose how to fetch pages.

## What happened

- **2026-12-17, corpus build.** A Claude Code subagent fetched candidate pages with `curl` and saved their text to check excerpts. These included 8 Baymard Institute pages and the IIE Open Doors page.
  - Baymard's terms ban automated extraction from its website, and allow citations only with approval.
  - IIE's terms ban automated download and copying without written consent.
  - Each source was stored with the terms note "not checked", and nothing stopped a source with that note from entering the corpus.
  - The excerpts (25 words or fewer each) were committed in 49cbbf6 and pushed to the public repo.
- **2026-12-19, terms review.** To check the terms, a subagent again fetched the Baymard and IIE terms pages with `curl`. This was more automated access to the same sites, made in the course of finding the ban.
- **Not checked:** the terms of the other removed publishers (Microsoft, FIDO Alliance, NAFSA, Google blog, Champions 12.3, ITU, Spiegel/Northwestern, HEPI) were checked for quotation rights, not for clauses on automated access. Fetching those pages may also have been against their terms.

## Why it happened

1. **The order was wrong.** Content was fetched first and terms were to be checked "later". The terms check should have come before any fetch.
2. **"Not checked" was allowed.** The corpus schema accepted a terms note of "not checked", and the verifier did not reject it. The gap was visible in the data but nothing enforced it.
3. **Wrong assumption.** Short excerpts of public pages were treated as safe by default. Aditya's data boundary, written 12-14, says to exclude sources whose terms prohibit quotation, so the default should have been "unknown until checked".
4. **Tool default.** `curl` was the fastest way to get exact page text for excerpt verification. Nobody asked whether the site allowed it.

## Corrective actions taken (2026-12-19)

- **Sources removed:** all 8 Baymard sources and the IIE source, together with every other source whose terms prohibit quotation or are unclear. That is 18 in all, listed with reasons in `corpus/REMOVED-SOURCES.md`.
- **Copies deleted:** every local copy of a removed source, at Aditya's instruction. That covered 456 scratch page and terms copies, the HEPI PDF, the old build scripts containing removed excerpts, and two stale files in `corpus_raw/S03/`. `corpus_raw/` now holds only the 44 approved pages.
- **Paraphrased terms:** quoted wording from the terms of publishers that forbid copying was replaced with paraphrases in `corpus/REMOVED-SOURCES.md`.
- **Verifier controls:** `corpus/verify_corpus.py` now fails if:
  - a source has no licence;
  - a source's terms note is not a verified permission (PERMITTED... or public domain), so "not checked" fails;
  - a source comes from a blocked host (`baymard.com`, `iie.org`, `opendoorsdata.org`).
  These checks were tested on a deliberately broken copy, and all three were caught.
- **Rule from Aditya:** no automated access to Baymard again.
- **Git history:** the excerpts in public history are assessed separately in `evidence/history-remediation-plan.md`. History is not rewritten without Aditya's decision.

## Rule for any future source

1. Before fetching content, read the publisher's terms and robots rules. For an unfamiliar publisher, Aditya opens the terms page himself in a browser.
2. If the terms ban automated access, do not fetch. If they prohibit quotation, or permission is unclear, do not use the source.
3. Record the verdict and licence before the source enters the corpus. The verifier refuses it otherwise.

## Lesson

A check that only records a gap ("not checked") is not a control. The control is the one that refuses to proceed. ProductLens follows this rule for claims (code, not the model, grants "supported"). The corpus build broke it. The fix applies the same rule to sources.
