# Job-Search Agent 5: the gate, the register, and the supervised run

Siddi Kommuri · INFO 7375 · 2026-12-13. The agent watches three public job boards for a fictional job-seeker, Jordan
Lee, and puts a short list in front of one person, Siddi, who approves or refuses it. It never applies, emails,
messages or logs in. Start with the packet: [packet/brief.md](packet/brief.md).

**Who wrote what.** Every judgment is Siddi's, saved verbatim with its time: APPROVAL.md; REGISTER.md and the
controlled-failure prediction (both based on an AI assistant's draft, as their headers say); every gate decision,
recovery decision, evaluation-set choice and audit prediction. Claude (Claude Code, claude-opus-5-5) wrote the code,
the tests, this README and the packet's index pages, under Siddi's decisions. ChatGPT assisted Siddi with REGISTER.md,
the prediction and the reasoning behind both approvals (SOURCES.md). Siddi reports running every `decide` command in
Siddi's own terminal and pasted the output; the approval records themselves do not show who ran a command (`--by`
is a name check).

## Language and toolchain

- Python 3.13, standard library only. No other packages.
- Claude Code CLI, logged in, for the Claude judgments (model `claude-sonnet-5-5`, tools disabled). Set `CLAUDE_BIN`
  to the `claude` executable.
- Network: GET requests to three allow-listed hosts only (`boards-api.greenhouse.io`, `api.ashbyhq.com`,
  `api.smartrecruiters.com`).
- Run every command from this folder.

## Commands

```bash
python -m unittest discover -s tests -v                      # 37 tests, offline
python -m js4 run                                            # one supervised watch run (network + Claude)
python -m js5 propose <run_id>                               # build runs/<run_id>/js5/proposal.json
python -m js5 show <run_id>                                  # the shortlist and its evidence
python tools/review_sheet.py <run_id>                        # proposal values beside the raw records, for checking by hand
python -m js5 decide <run_id> approve --by "Siddi Kommuri" --note "..."   # Siddi only; also refuse|defer|escalate|revoke
python -m js5 check <run_id> [--proposal PATH]               # does an approval count for this exact evidence?
python -m js5 release <run_id> [--proposal PATH]             # only if it does AND every posting is live right now; never overwrites
python -m js5 rebuild <run_id> --proposal PATH --out PATH    # classify again from current evidence; new fingerprint
python check/fingerprint_check.py runs/<run_id>/js5/proposal.json   # the independent check
python -m js5 evalset <name>                                 # the evaluation set in config/evalset.json
python -m js5 claims                                         # evidence/CLAIMS-GRAPH.md from evidence/claims.json
python -m js5 links                                          # checks every packet link; evidence/LINKS.md
```

The supervised run and the first evaluation-set pass used filter v1.1. Since 09:39 ET the agent uses filter v1.2
(`config/filter.v1.2.json`); to reproduce the run exactly, check out commit e598313b. The independent check
`check/fingerprint_check.py` was written at 06:29 ET (80c0be58), before the failure was triggered.

## What ran

All times ET on 2026-12-13; commits on branch `siddi-k/js5-gate-register-run`.

| Time | What | Commit |
|---|---|---|
| 06:14 | APPROVAL.md, Siddi's answers, before any gate code | 7a896a78 |
| 06:17 | JS4 copied unchanged; gate and 13 tests | a44f9d95, 8add0563 |
| 06:25 | REGISTER.md; controlled-failure prediction, before the run | abf51110, f9bc64cc |
| 06:26 | Supervised run `2026-12-13T11-26-29Z` **crashed** in S4 (KeyError); kept | 2dc935ae |
| 06:29 | S4 fix, approved by Siddi; rerun `2026-12-13T11-29-30Z` succeeded; proposal: 2 proposed, 3 refused, 9 deferred | 5aec2d13, e598313b |
| 07:47–07:48 | Siddi answered Yes to the 8 field rows Claude laid out (title, liveness, rules and Claude verdicts; not location or work-authorization wording) and approved the real proposal (fingerprint b5cfb8ab…) | 20ca63f6 |
| 07:50 | **Controlled failure (SEEDED)**: Radar set to gone after approval; the gate released it; the independent check caught it | 68060da9 |
| 07:54 | Fix: the gate recomputes the fingerprint; releases never overwrite; wrong release kept; real release restored | 56078aae, 1264ec0d |
| 08:54 | Siddi approved the rebuilt SEEDED proposal (Revenue only); a false alarm in the independent check found | 68056240 |
| 09:06 | Independent check fixed as Siddi decided; real and seeded approvals separated | 34d0c710 |
| 09:17 | Evaluation set: 5 of 5 skipped, 0 proposed; the rules filter fooled by SYN-04 (deferred) | 8bfc2db9 |
| 09:39 | Filter v1.2 (years gate), Siddi's decision; evaluation set re-run: 5 of 5 skipped | 46280164, 2b554dcd |
| 09:53 | Claim-to-evidence graph; orphan C18 removed | 851b4721 |
| 09:57–10:01 | Independent review by a fresh Claude session: 11 findings | 69deb1fd |
| 10:10–10:20 | Siddi's Gap Account, fix/leave decisions, NARROW, working sign-off (withheld); fixes for the review's findings | da8ffefe and later |
| 21:35–21:45 | Siddi judged findings 1–2; finding 1 fixed (liveness re-checked at release; real release at 02:36Z, both live); FRICTIONAL corrected at Siddi's direction; Windows account name redacted | later commits |

Simulated and seeded runs are labelled SEEDED or SYNTHETIC in their files. Every Claude judgment shown is one the CLI
returned on 2026-12-13; raw outputs are saved under `runs/` and `evidence/evalset/`.

## Where things are

| Deliverable | File |
|---|---|
| Approval rules, gate code, tests | `APPROVAL.md`, `js5/gate.py`, `js5/__main__.py`, `tests/` |
| Register | `REGISTER.md` |
| Controlled failure | `CONTROLLED-FAILURE.md`, `evidence/controlled-failure/` |
| Claim-to-evidence graph | `evidence/CLAIMS-GRAPH.md` (first pass with the orphan: `evidence/CLAIMS-GRAPH-first-pass.md`) |
| Ten-document packet | `packet/` (link check: `evidence/LINKS.md`) |
| Audit note and Gap Account | `packet/audit-note.md` |
| Decision and transfer reflection | `packet/transfer-reflection.md` |
| Evaluation set and skip rate | `config/evalset.json`, `evidence/evalset/siddi-set-2026-12-13/REPORT.md` |
| Sources, Frictional | `SOURCES.md`, `FRICTIONAL.md` |

Not in this folder: the real résumé, contacts and conversation transcripts (kept on Siddi's machine; `private/` is
git-ignored), caches, and credentials.
