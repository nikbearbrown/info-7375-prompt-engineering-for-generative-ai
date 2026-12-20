# 02 · Data boundary

> Drafted by Claude Code (2026-12-20) from the files it links. It restates; it decides nothing. Every link names, in
> a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it.

## What crosses into SponsorScout

| Data | Kind | How it gets in |
|---|---|---|
| 80 Days to Stay sponsor rows | public (MIT) | built into `out/inputs/` by `scripts/build_inputs.py` and `scripts/draw_heldout.py` |
| DOL LCA disclosure files | public, but they name real people | downloaded by Akshit in a browser into `data/raw/`, refused unless the SHA-256 matches ([data/PROVENANCE.md](../data/PROVENANCE.md) <!-- says: "refuses any file whose SHA-256 differs from this table" -->) |
| Greenhouse, Lever and Ashby postings | public | HTTP GET in stage 1, from three allow-listed hosts |
| SEC Form D filings | public | HTTP GET in stage 3, for NETWORK companies only |
| Jack Spencer's persona | fictional | `fixtures/`, approved at G0 by its SHA-256 |

Every source and its terms: [SOURCES.md](../SOURCES.md) <!-- says: "## Data" -->.

## What is removed at the boundary

- **From the LCA files:** everything except 11 columns. Every person's name, email, phone number and address is
  dropped before anything is written ([sponsorscout/lca.py](../sponsorscout/lca.py) <!-- says: "every person's name, email, phone number and address is dropped" -->).
- **From SponsorScout's own outputs** (cards, logs, LLM inputs and outputs, MCP responses): any email address or
  phone number taken from a posting becomes [email removed] or [phone removed]
  ([sponsorscout/mask.py](../sponsorscout/mask.py) <!-- says: "SponsorScout's own outputs never repeat a contact detail" -->).
  `python -m sponsorscout scan` fails the build if a pattern gets through; on live-3 it reports `scan: clean`.
- **Not removed, on purpose:** raw board and SEC responses are kept byte for byte, because G1 approvals and replay
  are bound to their SHA-256 ([CONTRACT.md §6](../CONTRACT.md#personal-data) <!-- says: "They're public postings and public filings." -->).
  Some carry contact details the companies published: 27 of the 1,477 committed raw files contain an email-like
  pattern. The scan does not cover these files.

## What leaves SponsorScout

| Where to | What | Limit |
|---|---|---|
| `out/` | every file SponsorScout or its scripts write | writes anywhere else are refused in code ([sponsorscout/policy.py](../sponsorscout/policy.py) <!-- says: "def check_write" -->) |
| `claude -p` (Anthropic) | brand names to suggest aliases for (stage 1); masked text of postings that pass the title rule (stage 3) | no LCA data and no unmasked contact detail is ever sent ([CONTRACT.md §7](../CONTRACT.md#7-the-llms-jobs-my-d4) <!-- says: "sees any LCA data or any unmasked contact detail" -->) |
| the SEC | the search query and the `SEC_USER_AGENT` header, which carries Akshit's contact as the SEC asks | the contact is held only in the environment variable |
| `eval/` | the held-out list, the labels and the audit list | copied and committed by Akshit's instruction, each with its SHA-256 |

## What is never committed

The DOL files (`data/raw/`), the full LCA extract (`out/extract/`), replays (`out/replays/`), recordings (`*.mp4`)
and anything private ([.gitignore](../.gitignore) <!-- says: "data/raw/" -->). The failed runs live-1 and live-2 stay on
Akshit's machine.
