# The claims checker's expected behavior

**Author:** Prasad Shinde
**Written:** 2026-12-08, before any of the checker's code
**Version:** v1 — 2026-12-08
**Written against:** CONTRACT.md v0.24; the JS5 brief, Step 3 items 2 and 3; Chapter 15, "Ten artifacts, one argument"

The cases are about the tool, tools/check_claims.py, not about CLAIMS.md's content. One test per case, each on constructed fixtures in a temporary folder; no test touches the network.

| Case | Setup | Action | Expected | Rule |
|---|---|---|---|---|
| K1 | A row marked supported: its Stated as text is in its Stated in file, and its Record says text in its Record file | Run | The row is reported supported, and it passes | CONTRACT.md v0.24 item 3 |
| K2 | As K1, but the Record file lacks the Record says text | Run | The row is reported unsupported; its written status does not match, and the run fails, naming the row and the missing text | item 3 |
| K3 | A row marked unsupported, its Record "—", its Stated as text in its Stated in file | Run | Reported unsupported, matching its written status; it passes | item 3 |
| K4 | A row marked removed: its Stated as text absent from its Stated in file, and its Record holding the Record says text | Run | Reported removed, absent from the report; it passes | item 3 |
| K5 | As K4, but the Stated as text still appears in the Stated in file | Run | Fails: a removed claim is still stated, naming the row | item 3 |
| K6 | A row marked supported whose Stated as text is not in its Stated in file | Run | Fails: the claim is not in the report as written, naming the row | item 3 |
| K7 | A row marked supported whose Record file does not exist | Run | Reported unsupported, naming the missing file; the run fails | item 3 |
| K8 | A Stated as text that wraps across two lines in its file, with extra spaces | Run | Matched, both sides compared with each run of whitespace collapsed to one space; a text differing only in letter case is not matched | item 3 |
| K9 | A cell holding \| | Run | Read as \|, and matched as \| | item 2 |
| K10 | A packet file with a relative link to a file that exists | Run | The link is reported ok | item 4 |
| K11 | A relative link to a file that does not exist | Run | Fails, naming the linking file, the link text and the missing target | item 4 |
| K12 | A link with a #section matching a heading in the target, slugged as GitHub slugs it, including a heading with § and an em dash, and a repeated heading's -1 | Run | ok | item 4 |
| K13 | A link with a #section no heading in the target slugs to | Run | Fails, naming the link and the section | item 4 |
| K14 | An http, an https and a mailto link | Run | Each listed as external, none fetched | items 4, 5 |
| K15 | A link inside a fenced code block | Run | Ignored | item 4 |
| K16 | A table row with a missing column | Run | Stops before any check, naming the row; exit status 2 | items 2, 6 |
| K17 | Any run | Run | No file is created or changed, and no network request is made | item 5 |
| K18 | Every row matching and every link ok; then the same with one mismatch | Run each | Exit status 0, then 1 | item 6 |
| K19 | The source tree | Inspect every import | The agent does not import tools/check_claims.py, and the checker imports nothing from agent/ or tools/ | item 1 |

## Changelog
- **v1 — 2026-12-08.** Nineteen cases for the claims checker, before its code. Drafted by Claude (Claude.ai) in the review chat at my request; I read each Expected cell before this commit; the decisions are mine.
