# Second-person check of the answer key (CONTRACT §5, added 2026-12-16)

Picked **before** the stranger sees them (this file is committed first). The stranger opens `eval/second-check.html`,
judges each gold answer agree / disagree / unsure with a reason, and downloads the JSON, saved here as
`eval/second-check.json`.

| id | why this one |
|---|---|
| Q02 | the tie (Brazil and France at 5): the one question marked ambiguous |
| D10 | the controlled-failure question: the fan-out answer is about 5× too high |
| H04 | a HAVING filter with two customers tied at 45.62 |
| H14 | a percentage: the easiest place to answer a different question (share of what?) |
| H19 | a self-join (an employee and their manager) |

Result: recorded in STRANGER-RUN.md after the run.
