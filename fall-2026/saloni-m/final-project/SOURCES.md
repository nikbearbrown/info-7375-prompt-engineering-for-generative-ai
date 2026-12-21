# SOURCES

What I used, what I wrote, what Claude contributed, and third-party licences.

## What I started from

| source                                                                                                                                 | used for                                                                                                                                                                            | licence                                                                                |
| -------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------------- |
| my opt-countdown v0.2 (The Reallocation Engine, branch `mode/salonimathure20-opt-countdown`, commits `45bfdb8`, `d9a6a5a`, 2026-10-21) | the rules (runway, sponsor p formula, liveness, refusal regexes, years regex, alias), ported to Python in `optc/rules.py` and `optc/tools.py`                                       | MIT (repository licence)                                                               |
| The Reallocation Engine `data/80-days-to-stay/80-days-csv/mapped_student_employment_targets_v3.csv`                                    | `data/sponsors-ma.csv`: Massachusetts rows only; I removed the executive names, board names, phone numbers and funding columns                                                      | MIT (repository licence); dataset by 80 Days to Stay / Humanitarians AI                |
| my JS5 (`fall-2026/saloni-m/js5-gate-register-run`, branch `saloni-m/js5-gate-register-run`, 2026-12-13)                               | the gate design (fingerprint, show-before-decide, A-conditions); `optc/claude.py` copied from `js5/claude.py`; `scripts/review_packet.py` and `prompts/review_packet_v1.md` adapted | my own coursework                                                                      |
| my October pitch brief and November film brief                                                                                         | the plan, the pass bar, B6 and the premortem items                                                                                                                                  | my own coursework; both copied to `evidence/prior/` (November SHA-256 `072d6359…a4e5`) |
| Greenhouse job-board API (`boards-api.greenhouse.io/v1/boards/...`)                                                                    | posting status and text, read live on 2026-12-20                                                                                                                                    | public, unauthenticated endpoint published for job boards                              |

No third-party Python packages are used.

## What Claude contributed (Claude Code desktop app, Claude Opus 5.5, 2026-12-20)

- Found my existing work on disk and proposed the plan (language, 40-posting label set, the clean-clone run).
- Wrote `scripts/collect.py` and ran it: it chose the 40 postings mechanically and froze the split (`f07b345e`).
- Drafted `CONTRACT.md` and `tests/test_contract.py` **before** writing the implementation (`a362a8ba`).
- Wrote all of `optc/` (`c61790cb` and later), `scripts/`, the failure cases, and the first drafts of the
  ten packet documents, README, this file, `STRANGER-RUN.md`'s procedure and `DEMO.md`'s script.
- Found the Ginkgo refusal wording the v0.2 regex missed (dev set), added extractor v1.1, and proposed widening I3.
- Ran the commands whose outputs are in `evidence/`, except those marked [human observation].

The audit reviewer is a separate Claude call (`claude -p`, model label recorded in `review/`). Its reply
is saved unedited, and I judged each finding ([audit note](packet/audit-note.md)).

## What I did (Saloni)

I used AI assistance to help draft the initial eval/labels.csv file. I then reviewed the labels, checked posting information, and corrected entries where I found errors or disagreements. Claude also assisted with the project implementation, evaluation workflow, and documentation. The labels should therefore be understood as AI-assisted and human-reviewed, not as an independently produced or independently validated ground-truth dataset. I made the final human gate decisions and reviewed the proposals before recording them.
