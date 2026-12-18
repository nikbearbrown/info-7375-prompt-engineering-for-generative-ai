# README step report (2026-12-17)

Drafted by Claude Code. Prompt: [readme_prompt_2026-12-17.md](readme_prompt_2026-12-17.md), with your go-ahead (six decisions and five corrections). Nothing is staged or committed. No code or test was changed.

## What was written

- **`README.md`**: new.
- **Nine summaries.** One blockquote was added directly under the H1 line of each of these files:
  - CONTRACT.md
  - APPROVAL.md
  - PLAN.md
  - SEAL.md
  - REGISTER.md
  - FILTER.md
  - GATE.md
  - EVIDENCE_MATRIX.md
  - PREMORTEM.md

  Each insertion is exactly **6 lines**: new lines 2–7, a blank line plus five blockquote lines. Every summary says so in its last line: "A line number cited before 2026-12-17 as line L of this file is now line L + 6."
- **Check that nothing else changed in the nine files.** I deleted lines 2–7 from each edited file and compared the result with a copy taken before the edit. All nine came back byte-identical (`sed '2,7d' X.md | cmp - before/X.md`).
- **Test H18.** It splits GATE.md on `"\n## 2. Budgets\n"`. That heading is untouched, and H18 passed inside verify's test run.
- **notes.md** was not changed, as you decided.
- **APPROVAL.md line 7.** FINAL_CONTRACT.md §6 cites "APPROVAL.md line 7"; that line is now line 13. You said you will handle this.

## Step 3 results

- **Links in README.md:** 133 in all, and none failed to resolve.
  - 121 relative file links, 65 unique targets. Every target exists on disk. Two point outside this folder:
    - `../../../LICENSE`
    - `../../../assignments/assignment-final-project.md`

    The clone URL sits in a code block, so it is not counted as a link.
  - 11 in-page anchor links, 9 unique. Each matches a heading under GitHub's slug rule, as approximated by my script.
  - 1 external link, the course AI-policy video. It was **not** fetched, because this step allowed no network.
  - Method: a regex over the README with fenced code blocks removed; `os.path.exists` on each relative target.
- **`python3.13 -B tools/verify.py`**, run after README.md and the summaries were written and before this report existed. It exited 0:

  ```text
  summary: 12 checks: 12 passed, 0 failed, 0 skipped. Full verification.
  ```

  Check 11 read `760 tests, OK (Python 3.13.17 …)`. Check 12 read `438 entries, the same before and after`. This report adds one more entry.
- **`git status --short .`**, run at the same point:

  ```text
   M APPROVAL.md
   M CONTRACT.md
   M EVIDENCE_MATRIX.md
   M FILTER.md
   M GATE.md
   M PLAN.md
   M PREMORTEM.md
   M REGISTER.md
   M SEAL.md
  ?? README.md
  ?? review/readme_prompt_2026-12-17.md
  ```

  This report, `review/readme_report_2026-12-17.md`, is now untracked as well.

## Source of every number and claim in README.md

| README claim | Source |
|---|---|
| Not a submitter, no email, no real résumé, no model call in the agent | FINAL_CONTRACT.md §1; the docstring of agent/\_\_init\_\_.py |
| Nothing leaves the folder; "handoff" means a copy to outbox/ plus a receipt | FINAL_CONTRACT.md §3; the docstring of tools/handoff.py |
| Persona fields; Alex Rivera is synthetic | FINAL_CONTRACT.md §3; REGISTER.md's labels paragraph ("Synthetic: … Alex Rivera") |
| MCP server named `worthloop`, with four tools, none of which approves; `CALL_LIMIT = 100` | tools/mcp_server.py docstring, line 99 and line 105; FINAL_CONTRACT.md §2 and its 2026-12-14 amendment |
| Judge replies come from fresh chats and are checked by score_replies.py | FINAL_CONTRACT.md §5 |
| Roles: Claude Code builds, Claude (Claude.ai) reviews every commit | FINAL_CONTRACT.md §8 |
| Python 3.11+; tested on 3.11.16, 3.12.16, 3.13.17 and 3.16.0a1, 760 tests each | review/build6_verify_report_2026-12-17.md |
| macOS `/usr/bin/python3` is 3.9.6; the exact refusal line; exit code 2 | Run today: `/usr/bin/python3 --version` → 3.9.6; `/usr/bin/python3 -B tools/verify.py` → that line, exit 2 |
| Clone URL | `git remote -v` (origin) |
| Sibling folders `../js1-contract-and-watch/` and `../js2-loop-tools-diff/` | FINAL_CONTRACT.md §7; tools/verify.py lines 33 and 74; both present, checked today with `test -d` |
| The twelve check names | tools/verify.py docstring and today's verify output |
| Full-run summary line, exit 0 | Today's verify run |
| Zip-run lines (checks 3 and 5 SKIPPED, the partial summary line, exit 0); failure exits 1 | review/build6_verify_report_2026-12-17.md (around lines 38–45, 136 and 227–240). **Not re-run today.** |
| Usage commands and what each writes | Docstrings of tools/packet.py, approve.py, handoff.py, mcp_server.py and eval_final.py; `python3.13 -B -m agent --help`; agent/notes.py line 4 (sole writer of notes.md) and agent/fetch.py line 56 (saved responses under evidence/); `ALLOWED_HOSTS` in agent/policy.py |
| Example: the approved line, the CP31 handoff, the K6 held line | The last line of review/approve_packet_constructed_1_2026-12-16.txt; the message of commit 729be35e; the whole of review/k6_changed_field_console_2026-12-16.txt |
| Live run: the two exit lines; 63 + 6 + 7 + 21 = 97 | `exit.line` in output/run_report_2026-12-14T183958Z.json and …184000Z.json; the board lines of review/two_writers_1/2; DECISIONS.md D7 ("0 of 97") |
| MCP transcript is Build 2's scripted session, 9 lines | review/build2_mcp_gate_report_2026-12-14.md (around lines 180–212); the transcript file; commit 49b745f9 |
| Commit ids and ranges in "What ran" | `git log --format='%h %s' -- .` |
| Stripe packet refused on expiry; escalation line | The last lines of review/approve_packet_2_2026-12-16.txt and review/escalate_packet_constructed_6_2026-12-17.txt |
| The escalated packet has no answer on record | Earlier context (the Build 6 escalation rule). I did not open or check packets/packet-constructed-6.md. |
| All three outbox files are constructed | `grep -l -i constructed outbox/*.md` → 3 of 3 (a match on the word, not a full reading) |
| Film item 6 did not run | FINAL_CONTRACT.md §1 |
| Sealed numbers (rules and full arms; judge 17 of 20, risky 2, random 15, seed 35c8b2b0; 17 valid, 0 abstained, 0 retries, 17 of 17 on re-check) | The "Numbers" section of eval/final/report.md. I read only above "## Postings". |
| The labels' hash was committed before any verdict | SEAL.md, amendment of 2026-12-13 and clarification of 2026-12-14 (FINAL-CP6) |
| Results both ways after the re-check | SEAL.md "Re-check after the reveal (2026-12-15)", its last line. No posting text or position was copied. |
| Pair table and its limits paragraph | eval/pair/report.md (limits quoted verbatim) |
| Five failure cases and where each is shown | FINAL_CONTRACT.md §5; FILTER.md line 33 (F9); tests/test_filter_run_v2.py lines 45 and 218; agent/instructions.py lines 21 and 41; tests/test_review_empty_board.py line 55; tests/test_packets.py (K6) |
| Rubric rows, quoted word for word | assignments/assignment-final-project.md, "Implementation and explanation (150)" |
| Agentic parts with line numbers | agent/run.py (132, 157, 366, 374), agent/\_\_main\_\_.py (13), agent/limits.py (8–12), agent/policy.py (25, 76–81, 116), agent/tool_layer.py (62), agent/memory.py (102, 249, 253, 262), tools/gate.py (43, 92, 814), tools/mcp_server.py (105). All were read in this task, before the summary was written. |
| notes.md is the agent's memory file, kept on purpose | DECISIONS.md D2 |
| The suite ran without the sibling folders at 255b1d98 (693 tests) | FINAL_CONTRACT.md §7 |
| 76 commits, all by Prasad Shinde; 69 with no co-author line; 7 with a Claude co-author line (CP5, 9, 14, 20, 26, 39, 65) | `git log` from FINAL-CP1 to HEAD for this folder, with the trailers parsed |
| LICENSE: MIT, "Copyright (c) 2026 Rohit Ghumare"; no LICENSE in this folder | `head -3 ../../../LICENSE`; `ls` |
| REGISTER.md covers what it covers | REGISTER.md's "Covers:" line |

**Sources for the nine summaries.** Each summary takes its version and date from the file's own Version or Amended line, and its section list from the file's own `##` headings. Its tie to the final comes from the references in FINAL_CONTRACT.md: CONTRACT.md carries forward unchanged; APPROVAL.md §1, §3 and §4; GATE.md §5; FILTER.md §2 and §5; SEAL.md §8 and §10. PLAN.md, REGISTER.md, EVIDENCE_MATRIX.md and PREMORTEM.md are not cited in FINAL_CONTRACT.md, and their summaries say so.

## Sections left for you (marked **[FOR PRASAD]**, empty)

1. **Purpose:** why the project changed from the October pitch (GistGap).
2. **Results:** judgments and the decision (ship / narrow / defer / stop).
3. **Demo:** the recording's link, file name and SHA-256.
4. **License:** your license decision for this folder. This is decision 2 of your go-ahead.

The README's opening note also says the marked sections are yours.

## Files not yet written (named in the README, not linked)

- STRANGER-RUN.md
- SOURCES.md
- the demo recording
- nine of the ten packet documents: brief, data-boundary, action-surface map, plan, gates, evidence, artifact, audit-note, transfer-reflection. Only packet/premortem.md exists.
- the Gap Account
- the sign-off

## For you to look at

- **FINAL_CONTRACT.md §8** still says the README and the summaries are drafted "by Claude (Claude.ai)". The README and the summaries say Claude Code drafted them. You said you will amend §8.
- **DECISIONS.md D3** names 3.13.18 (Linux) among the passing versions. The README gives only the four versions in the Build 6 report.
- **Sentences that come close to judgment.** These may be decisions or judgments in your sense; please check them:
  - "None of them can approve anything" (the MCP tools, from FINAL_CONTRACT.md §2)
  - "Alongside that answer, the project builds controls" (Purpose)
  - "It is long, and it is a working record, not documentation" (notes.md)
- **A posting id removed.** I took `required-8204227.json` out of the README's test-data list. I could not confirm that the number is outside the sealed set without opening vault/, so the README now says only "five files, one of them the pair's twin".

## What I did not check

- I opened none of vault/*.tsv, eval/judge_replies/* or the sibling corpus files, and I did not read the Postings table of eval/final/report.md.
- I wrote nothing to approvals.tsv, outbox/, packets/, proposals/ or eval/.
- I ran none of the agent, approve, handoff, packet or the MCP server today.
- I did not run any README command on Linux. The commands use only `python3`, `git` and `cd`.
- I did not re-run the clone (no network), so a fresh clone is untested today.
- I did not re-run the zip-like verify run. Its lines come from the Build 6 report.
- I did not re-run Python 3.11, 3.12 or 3.16 today. Only 3.13.17 and the system 3.9.6 ran.
- I did not fetch the external video link.
- I did not render the README on GitHub, so anchor slugs and table layout are unseen.
- I did not verify that the hidden-instruction and empty-board cases use only fixtures by reading every fixture. The labels in the failure-case table come from the test files named.
