# JS5 link checker

`python fall-2026/hsuan-t/js5-gate-register-run/check_links.py` checks every relative link in every
`.md` file of the JS5 folder.

## Sub-features

- Missing target: a link whose file does not exist is one broken link.
- Quoted links: in `CLAIMS.md` and `docs/07-evidence.md` each link must be followed by a `> ` quote
  line whose text appears word for word in the linked file; a missing or unmatched quote is broken.
- Other documents need no quote.

## How to get to it (user POV)

From the repository root, type the command above. `verify.py` runs it as its `documents-and-links` line.

## Driving it

Preconditions: `.venv` set up as in `docs/skills/verify-job-search-agent/SKILL.md` `## Launch` step 1.

- Run it: `python fall-2026/hsuan-t/js5-gate-register-run/check_links.py` — expected last line `broken: 0`, exit 0.
- Read the claims: `cat fall-2026/hsuan-t/js5-gate-register-run/CLAIMS.md` — expected ids `CL-01`… each with a link and a `> ` quote, and a `## Deleted orphan claims` section with the original text and the reason.

## Gotchas

- Each broken link prints `BROKEN <file>:<line> -> <target>: <why>` before the count; exit 1 when the count is not 0.
- Quotes are compared with whitespace collapsed, so a quote may span lines that the target wraps differently.
- Links inside fenced code blocks and links starting with `http:` or `#` are skipped.

## Code

- `fall-2026/hsuan-t/js5-gate-register-run/check_links.py`; tests: `fall-2026/hsuan-t/js5-gate-register-run/tests/test_links_and_signoff.py`
