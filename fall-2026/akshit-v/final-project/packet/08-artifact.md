# 08 · Artifact

> Drafted by Claude Code (2026-12-20) from the files it links. It restates; it decides nothing. Every link names, in
> a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it.

**The artifact is the verdict list and its evidence cards for run live-3**: 153 companies, each with one verdict
([verdicts.json](../out/runs/live-3/verdicts.json) <!-- says: "APPLY-TAILOR" -->), one card per
company in [cards/](../out/runs/live-3/cards/) <!-- says: "pinterest-inc.json" -->, and all of them in one readable
file, [cards.md](../out/runs/live-3/cards.md) <!-- says: "### PINTEREST INC: **APPLY-TAILOR** (rule 2)" -->.
Every card carries the warning line
([pinterest-inc.json](../out/runs/live-3/cards/pinterest-inc.json) <!-- says: "Neither means it will sponsor or hire you now." -->).

## One verdict, traced signal by signal: PINTEREST INC, APPLY-TAILOR (rule 2)

| Signal | Evidence on the card |
|---|---|
| Dated employer filing (R) | LCA `I-200-26265-252922`, H-1B, Certified, decided 2026-09-29, inside the window from 2026-06-30 to 2026-09-30; 71 such filings ([card](../out/runs/live-3/cards/pinterest-inc.json) <!-- says: "I-200-26265-252922" -->) |
| Legal-entity match | the LCA's `EMPLOYER_NAME` "Pinterest, Inc." equals the 80 Days name "PINTEREST INC" after removing punctuation and the ending "Inc" ([card](../out/runs/live-3/cards/pinterest-inc.json) <!-- says: "Pinterest, Inc." -->) |
| Board | `https://boards.greenhouse.io/pinterest`; the API names the company "Pinterest"; approved by Akshit at G1; evidence SHA-256 `8cbcd666…` ([card](../out/runs/live-3/cards/pinterest-inc.json) <!-- says: "8cbcd66605c01d68bd9a0ff28e474fd119d3432b133cf5ff8cb58bb03e9caff2" -->) |
| Qualifying posting | "Data Analytics Engineer II", San Francisco or Remote, US; the years rule rested on the quote "2 years"; no exclusion ([card](../out/runs/live-3/cards/pinterest-inc.json) <!-- says: "2 years" -->) |

## Beside it, the unrelated-company failure, caught at G1

The film's known failure was an unrelated company with the same name (a childcare centre). Here, the LLM suggested
the alias `fds` for FORMATION DATA SYSTEMS INC. The `fds` Greenhouse board exists, but its API names the company
**"Facility Door Solutions"**. Akshit refused it at G1, so it was never used; the company's verdict is MANUAL-CHECK
under rule 5 (no recent filing, no qualifying posting)
([card](../out/runs/live-3/cards/formation-data-systems-inc.json) <!-- says: "Facility Door Solutions" -->).

| | PINTEREST INC | FORMATION DATA SYSTEMS INC |
|---|---|---|
| Board found by | its own name | an LLM alias |
| Company name in the API | Pinterest | Facility Door Solutions |
| G1 | approved | refused |
| Used for the verdict | yes | no |

## How to rebuild it

`python -m sponsorscout replay --run live-3` recomputes all 153 verdicts from the committed files with no network,
no LLM and no gates, and reports `done`. The MCP server serves the same cards read-only
([README.md](../README.md) <!-- says: "## The MCP server (read-only)" -->).
