# Job-Search Agent 3 — the filter, the tool, and the score

**Author:** Aditya Hasija (INFO 7375, Fall 2026)

**What it does:** the agent collects from 5 boards on 3 applicant-tracking systems (my JS2 collector, now saving the posting text). A **versioned, readable filter** then decides which postings reach the fictional persona Maya Sehgal. Each kept posting gets claims **labeled against its own text**. The scorer is offered to Claude as an **MCP tool written from scratch**, and the report measures **what actually moves the score**, one change at a time, on held-out labels.

**Started from:**
- my own [JS2](../js2-loop-tools-diff/) (`jobwatch2/` is copied here so this folder runs on its own; the Greenhouse fetch now asks for `?content=true`);
- my [JS1](../js1-contract-and-watch/) rule;
- the instructor's Lectern (`fall-2026/nik-bear-brown/lectern/`) as a **reference only**, for the filter-as-document idea and the uniform-plus-near-miss audit design. No Lectern code is used.

| deliverable | file |
|---|---|
| **The filter, written before the build** (versioned, a reason per rule, change record) | [FILTER.md](FILTER.md), approved and committed in `d1fd76bf` before any code |
| Reject audit with hand verdicts | [audit/REPORT.md](audit/REPORT.md) · [audit/sample.csv](audit/sample.csv) |
| Source-grounded shortlist and its labels; relevance vs entailment; abstention and its counterexample | [shortlist/SHORTLIST.md](shortlist/SHORTLIST.md) · [shortlist/NOTES.md](shortlist/NOTES.md) · [audit/claim-spotcheck.md](audit/claim-spotcheck.md) |
| Tool server, transcripts, both evaluations | [mcp_server.py](mcp_server.py) · [runs/mcp/](runs/mcp/) · [mcp/TOOL-EVALUATION.md](mcp/TOOL-EVALUATION.md) |
| What moves the score (number origins, one change at a time, held-out, persistence) | [SCORE-REPORT.md](SCORE-REPORT.md) |
| Provenance and the honest log | [SOURCES.md](SOURCES.md) · [FRICTIONAL.md](FRICTIONAL.md) |

## Language and toolchain

- **Python 3** (tested on 3.13.3), **standard library only**; macOS 15.5.
- **Network:** only the three job-board hosts, through JS2's permission policy.
- **Claude:** the Claude Code CLI (`claude --version` 2.1.316; it announced 2.1.333 as an MCP client) (`claude -p`, your Claude Code / NEU login). It's needed only for live Claude calls. The tests, the filter, the audit, the shortlist and the MCP server all run offline.

## Exact commands (from a fresh clone)

Run every command from the assignment folder:

```bash
cd fall-2026/aditya-h/js3-filter-tool-score
```
```bash
python3 -m unittest discover -s tests -v
```
```bash
python3 tests/wrong_versions.py
```
```bash
python3 filter.py runs/20261201T003105Z-daac8f
```
```bash
python3 shortlist/build.py runs/20261201T003105Z-daac8f
```
```bash
python3 mcp/probe_client.py runs/20261201T003105Z-daac8f runs/mcp/transcript-probe-yours.jsonl
```
```bash
python3 experiments/run_variants.py score
```

What each one does:
- **Tests:** 43 tests, offline.
- **Wrong versions:** plants FILTER.md's 4 wrong versions in a copy of the code; each is caught by 2–4 tests.
- **`filter.py`:** applies `filter-v1.2` to the saved collection and writes `filter-v1.2.json`.
- **`shortlist/build.py`:** rebuilds the labeled shortlist.
- **`mcp/probe_client.py`:** runs the MCP server and 14 declared-versus-actual checks.
- **`run_variants.py score`:** recomputes every number in SCORE-REPORT from the saved replies, with no Claude calls.

**Live calls (optional):**
- `python3 -m jobwatch2 run` makes a new collection.
- `python3 experiments/run_variants.py claude` makes 150 Claude calls, and needs `claude` to be logged in.

**Connect the tool server to Claude Code yourself:** put `{"mcpServers":{"jobscore":{"command":"python3","args":["<abs>/mcp_server.py","--run","<abs>/runs/20261201T003105Z-daac8f","--transcript","<abs>/runs/mcp/my-session.jsonl"]}}}` in a file, then run:

```bash
claude -p --mcp-config that.json --strict-mcp-config --allowedTools mcp__jobscore__score_posting
```

The server refuses run or transcript paths outside this folder.

## What ran (all on 2026-11-30, EST)

| when | what | result | evidence |
|---|---|---|---|
| 19:31 | live collection, 5 boards | `finished`; 2,736 postings, all with text | `runs/20261201T003105Z-daac8f/` |
| — | filter-v1.1, then v1.2 | 60 kept, then **64** kept | `filter-v1.1.json`, `filter-v1.2.json` |
| — | **Aditya** judged 55 audit postings, then 30 held-out postings | 5 filter misses in the audit, 0 false keeps | `audit/sample.csv`, `audit/heldout.csv` |
| 19:53 | probe client → jobscore | 14/14 checks | `runs/mcp/transcript-probe.jsonl` |
| 19:56 | **Claude Code → jobscore** (a real client) | 3 turns; scored a posting; refused path traversal; flagged the undeclared persona | `runs/mcp/transcript-claude-code-session.jsonl` |
| 19:57–20:00 | 150 Claude calls, 5 one-change variants | prompt p2 21→29/30 (30/30 with the corrected validator); tool offered but never called | `experiments/results/` |
| after | jobscore 1.0.1 re-probed | 14/14 | `runs/mcp/transcript-probe-v1.0.1.jsonl` |

**Size:** `runs/` is ~41 MB (raw responses with posting text).

---

## Sign-off — Job-Search Agent 3

*Drafted by Claude Code on 2026-11-30; reviewed and signed by Aditya in chat on 2026-11-30 (signature transcribed verbatim).*

**Checked**
- **The filter does what FILTER.md says:**
  - `tests/test_filter.py` (`Scoring`, `V12_RulesFromTheAudit`) checks the rules.
  - All 4 wrong versions are caught (`tests/wrong_versions.py`, by 4, 2, 2 and 2 tests).
- **Abstention** happens instead of a reject when there's no text: `WrongVersion3_*`.
- **Entailment is separate from relevance:** `WrongVersion4_*`, `SecondTestPerWrongVersion.test_wv4_*`, and the real case #62 in `shortlist/NOTES.md`.
- **The filter's error on rejects:** from a random sample of 30 that I judged by hand, 3 misses. That's a 95% interval of 3.5–25.6%, *not* a measured rate (`audit/REPORT.md`).
- **The tool server does only what it declares:** `tests/test_mcp.py` (10 tests), the probe (14/14), and a real Claude Code session. Two declared-versus-actual gaps were found and fixed. The new tests failed in the session before each fix, but the test and the fix share a commit (`7bdd0272`, `6a2618fa`), so git can't show the order.
- **Claude replies are grounded:** every quote must appear verbatim in the given context (`tests/test_score_claude.py`). The validator rejected 5 of 150 live replies: 3 weren't a single JSON object, and 2 had "quotes not found verbatim". Those 2 were my validator's fault (curly versus straight apostrophe), fixed test-first in validator v2; see SCORE-REPORT §2b.
- **Every score number is recomputable** from saved replies (`run_variants.py score`).

**How**
- **By hand (me):** 85 posting verdicts (55 audit + 30 held-out), all the filter-rule decisions, and the claim-label spot-check (8 of 8 agree with the code; I differ from Claude's reading on #5).
- **With tests written before the code:** FILTER.md's tests came before the implementation (`7744f7a8` before `11f9753a`), and each later fix was test-first. Claude Code wrote the tests from my decisions.
- **By recomputation:** the Wilson intervals, the scores from saved replies, and the 747/767 false-friend count.
- **With Claude's help:** all the code, the drafts, the tool evaluations and the live runs.

**Not checked**
1. **Agreement between labelers.** I'm the only labeler, so every rate depends on one person's judgment.
2. **Run-to-run variation of the Claude variants.** One sample per posting; the haiku and tools differences may be noise.
3. **Why offering the tool lowered agreement** even though it was never called. I observed it; I didn't explain it.
4. **The `fetch` server's actual behavior.** I evaluated it from source at one commit, not by running it.
5. **A broader years pattern for C4.** The abstention counterexample is known and not fixed.
6. **Interoperability** of my server with MCP clients other than Claude Code (clientInfo 2.1.333); `server/discover` and newer protocol versions are unsupported.
7. **Whether v1.2 is better than v1.1 on new data.** The held-out set didn't contain the new titles.

**Not claiming**
- That the shortlist is a list of jobs Maya would get, or should apply to. 47 of 64 contradict her experience on the posting's own terms.
- That "10% of rejects are misses". That's a sample estimate with a wide interval.
- That anything was trained. Behavior changed because files changed.
- That the agent applies, emails, messages or logs in. It never does.

**Signed or withheld:** Signed: Aditya Hasija, 2026-11-30

## Driver's seat

| Task | Claude should | I should | Why that part stays mine | Evidence |
|---|---|---|---|---|
| The filter | draft the rules and the reasons; measure every candidate word on all 2,736 postings | choose the keep rule and every word added or rejected | What reaches Maya is a statement of what I think is worth her time. | FILTER.md provenance and change record; my v1.2 choices |
| **The judgment that a posting is worth Maya's time** | sample, recompute, and show the evidence | **judge all 85 postings myself**; decide what a mismatch means | Worth is a personal judgment about a day of someone's life. Claude's baseline read the same persona as "won't go onsite in SF" and disagreed with me on 9 of 10 Y's. Neither reading is a fact. | `audit/sample.csv`, `audit/heldout.csv`; SCORE-REPORT §3 |
| Claim labels | apply the evidence rules mechanically, quote verbatim | spot-check the labels by hand | The labels are only as good as the cue-word rule, as the abstention counterexample shows. | `audit/claim-spotcheck.md`; `shortlist/NOTES.md` |
| The tool server | write it, probe it, evaluate a second server | make the trust decision for both | Trusting a tool grants it authority over my agent. | `mcp/TOOL-EVALUATION.md` |
| Publishing | stop and ask | approve every push | Public posting is mine to authorize. | nothing pushed without my approval |
