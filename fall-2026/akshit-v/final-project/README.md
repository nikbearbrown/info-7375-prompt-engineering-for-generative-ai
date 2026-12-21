# SponsorScout

> Drafted by Claude Code (2026-12-20) from the files it links and from a fresh-clone run of every command in
> "Run it from a fresh clone". Every relative link names, in a comment, a phrase its target must contain;
> `scripts/check_links.py` opens each target and checks it. The rules SponsorScout follows are Akshit Verma's, in
> [CONTRACT.md](CONTRACT.md) <!-- says: "**Status:** SIGNED by Akshit Verma on 2026-12-19" -->.

INFO 7375 Prompt Engineering, final project. Akshit Verma, December 2026.

## What it is

SponsorScout is a job-search agent for international students looking for entry-level data jobs, who can only
work for employers that sponsor an H-1B. The persona is **Jack Spencer, a fictional pre-OPT MS student**
([fixtures/PROVENANCE.md](fixtures/PROVENANCE.md) <!-- says: "Both personas are fictional." -->).

For each sponsor, SponsorScout gives one of four verdicts, each with the public record behind it:

| Verdict | Meaning for Jack |
|---|---|
| APPLY-TAILOR | A qualifying entry-level data job is open on a board Akshit approved, and the employer has a recent H-1B filing or a sponsorship history in data roles. |
| NETWORK | Nothing qualifying is open, but the employer filed for an H-1B recently. Ordered by SEC Form D funding. |
| MANUAL-CHECK | SponsorScout couldn't decide safely (a fetch failed, the LLM disagreed with the code, or the signals are too thin). |
| SKIP | Every relevant posting refuses sponsorship or requires U.S. citizenship. |

The rules, in order, are in [CONTRACT.md §3.1](CONTRACT.md#31-the-verdict-rules-assembled-from-my-answers-above) <!-- says: "### 3.1 The verdict rules, assembled from my answers above" -->.
Every card prints: *"A past filing shows this employer filed for a role on a given date; a live posting shows a job
was open when fetched. Neither means it will sponsor or hire you now."*

**It never** applies, submits a form, sends a message, logs in or contacts anyone
([CONTRACT.md §10](CONTRACT.md#10-out-of-scope) <!-- says: "## 10. Out of scope" -->).

### How a run works

| Step | Command | What happens | Who acts |
|---|---|---|---|
| G0 | `g0` | The persona file, its SHA-256 and Jack's timeline are shown; the run starts only with that exact file. | Akshit, in a real terminal |
| Stage 1 | `fetch` | Canary, board resolution (with LLM brand-alias suggestions), every proposed board's postings saved with SHA-256. | machine, within the budget |
| Stage 2 | `decide` | G1: each proposed board is approved, refused or deferred, bound to the board URL plus the saved response. No network. | Akshit, in a real terminal |
| Stage 3 | `verdict` | Rules on the saved responses, LLM second opinion (never decides), Form D for NETWORK companies, verdicts and evidence cards. | machine, within the budget |
| Replay | `replay` | Rebuilds every verdict from the committed run: no network, no LLM, no gates. | anyone |

Budget for stages 1 and 3 together: 1,500 HTTP requests, 120 LLM calls, 90 minutes of machine time. Each stage
ends with exactly one stop reason, never "the model said it was done"
([CONTRACT.md §8](CONTRACT.md#stop-reasons) <!-- says: "### Stop reasons" -->).

## Language and toolchain

| Tool | Version used | Needed for |
|---|---|---|
| Python | 3.12.10 | everything (standard library only, except below) |
| openpyxl, et-xmlfile | 3.1.5, 2.0.0 ([requirements.txt](requirements.txt) <!-- says: "openpyxl==3.1.5" -->) | reading the DOL LCA files (`extract-lca`) and the LCA tests |
| git | 2.46.0 | cloning; the controlled-failure recovery uses `git checkout` |
| Claude Code CLI (`claude -p`) | 2.1.316 | live stage 1 (alias suggestions) and stage 3 (second opinion) only |
| OS / shell | Windows 11, PowerShell 5.1 | tested here; nothing is Windows-specific except the commands' path style |

Tests, replay, the evaluation and the MCP server need only Python and openpyxl. No API key, network or Claude
account is needed to check the submitted run.

## Run it from a fresh clone (no network, no LLM, no gates)

These are the commands a stranger runs. You need git and Python 3.12 or 3.13 (run with 3.12.10 on Windows 11 and,
in the [stranger run](STRANGER-RUN.md) <!-- says: "Python 3.13.7" -->, 3.13.7 on macOS; other versions are
untested). No API key, account or network is needed, except for GitHub and one `pip install`.

The project is one folder inside the class repository, so the clone fetches only that folder. On 2026-12-20 each
command below was run on such a clone from GitHub, with the result shown.

**1. Get the folder**

```
git clone --filter=blob:none --sparse https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git sponsorscout-clone
cd sponsorscout-clone
git sparse-checkout set fall-2026/akshit-v/final-project
cd fall-2026/akshit-v/final-project
git log --oneline -1 -- .
```

The last line shows the newest commit in this folder. Use it to say which version you ran; plain
`git log --oneline -1` shows the newest commit in the whole class repository instead.

**2. Make a Python environment and install the one dependency**

Windows (PowerShell):

```
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
```

If PowerShell refuses to run `activate`, skip it and type `.venv\Scripts\python.exe` wherever `python` appears below.

macOS or Linux:

```
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Use whatever command starts Python 3.12 on your machine in the first line (for example a conda environment's
`python`). After `activate`, `python` means the environment's Python on every system.

**3. Run the checks, in order, from the `final-project` folder**

| # | Command | What it checks | Result on the fresh clone |
|---|---|---|---|
| 1 | `python -B -m unittest` | every test case in `tests/CASES.md`, offline, with the network, the clock and `claude -p` stubbed | `Ran 97 tests … OK` |
| 2 | `python -B scripts/mutation_check.py` | each rule's tests fail when that rule is removed | `29/29 mutations caught` |
| 3 | `python -m sponsorscout replay --run live-3` | every saved file against its SHA-256, then every verdict recomputed | `replay live-3: done (153 verdicts recomputed)` |
| 4 | `python -m sponsorscout approvals --run live-3` | every G1 decision still bound to its evidence | `84 board(s): 84 valid, 0 invalid, 0 pending` |
| 5 | `python -m sponsorscout scan --run live-3` | no email or phone number in SponsorScout's own outputs | `scan: clean` |
| 6 | `python -B scripts/evaluate.py --run live-3` | the evaluation against the committed held-out labels | rewrites `out/eval/live-3/report.md` byte for byte |
| 7 | `python -B scripts/check_links.py` | every link in the packet and these top-level files says what it claims | `110/110 links ok (report: out/checks/links.md)` |

After step 6, `git status --short .` prints nothing: the evaluation rebuilt the committed report exactly.

Replay writes only to `out/replays/` (git-ignored). Step 7 writes `out/checks/links.md`, which isn't committed, so
`git status` lists it afterward. It can also check links into earlier assignments (`--class-dir`), but no current
link points outside this folder, so it needs nothing else. A passing link check shows only that each target
exists and contains the quoted phrase. It doesn't show that the target supports the claim the link is attached to.

## A live run (what was run for this submission)

A live run needs three things a fresh clone doesn't have:

1. **The DOL LCA files**, downloaded in a browser into `data/raw/`. The DOL site refuses scripted requests, and
   SponsorScout never fetches it. The files, URLs and SHA-256s are in
   [data/PROVENANCE.md](data/PROVENANCE.md) <!-- says: "## DOL LCA disclosure files" -->.
2. **`SEC_USER_AGENT`**, an environment variable with a name and contact email, as the SEC's fair-access policy
   asks. It is never written to code, logs, commits or the zip. Without it, stage 3 makes no SEC request and each
   NETWORK card says "funding: not checked"; the verdicts are the same.
3. **Claude Code**, signed in, for `claude -p`.

The order used for live-3 (PowerShell; the inputs are built from Assignment 1's 80 Days CSV and the film's board
list, see [SOURCES.md](SOURCES.md) <!-- says: "## Data" -->):

```
python -m sponsorscout extract-lca
python -B scripts/build_inputs.py
python -B scripts/draw_heldout.py                       # held-out set drawn and committed before the run
python -m sponsorscout g0      --run live-3 --persona fixtures/persona-jack-spencer.json
python -m sponsorscout fetch   --run live-3 --companies out/inputs/run_companies.json --known out/inputs/known_slugs.json
python -m sponsorscout decide  --run live-3             # G1, typed by Akshit in his terminal
python -B scripts/labeling_worksheet.py --run live-3    # held-out labeling, before stage 3
python -B scripts/build_labels.py --run live-3          # labels copied into eval/ and committed
python -m sponsorscout verdict --run live-3 --heldout
python -m sponsorscout replay  --run live-3
python -B scripts/draw_audit.py --run live-3            # audit sample committed before checking
python -B scripts/evaluate.py  --run live-3
```

## What ran, and what did not

**Ran (committed in `out/runs/live-3/`):**
- G0 approved at 04:33 UTC on 2026-12-20. Stage 1: 153 companies, 84 proposed boards (13 from LLM aliases).
- G1: 84 boards decided by Akshit in his terminal, 69 approved and 15 refused; all 84 still valid.
- Stage 3: `done`. 17 LLM second opinions, 0 disagreements; 163 SEC requests. With no disagreement, the path that
  sends a company to MANUAL-CHECK when the LLM disagrees (rule 1) was exercised only by the tests, not on live data.
- Budget used: 1,478 of 1,500 requests, 26 of 120 LLM calls, about 15 minutes of machine time.
- The controlled failure, before the final stage 3:
  [experiments/CONTROLLED_FAILURE.md](experiments/CONTROLLED_FAILURE.md) <!-- says: "## 4. What happened" -->.
- The evaluation: [out/eval/live-3/report.md](out/eval/live-3/report.md) <!-- says: "# Evaluation: run live-3" -->.

**The results in one paragraph.** On the 30 held-out companies, SponsorScout gave no APPLY-TAILOR, so the pass line
(at least 9 in 10 APPLY right) is **cannot judge**. Company verdicts agreed with Akshit's labels on 29 of 30 and
posting decisions on 30 of the 32 postings he checked in full. Both postings he labeled as qualifying were rejected
by the title rule. The unresolved audit found 5 missed boards in 14 companies checked, 3 of them never proposed.
On the development set, one of the three APPLY-TAILOR verdicts is wrong: HUMAN INC's points to a posting in Tel
Aviv, Israel, a place not on Jack's excluded-location list, so the code let it through (the limit TC-27 records).

**Did not run, or did not finish:**
- **live-1** stopped at 04:09 UTC on 2026-12-20 during stage 1 with no stop reason and no error in its log: the
  process ended. Its last lines are ordinary requests, and the cause was not found. Crash logging was added before
  live-3, so a crash now leaves a `crash` line in the run log.
- **live-2** crashed in stage 1 with `PermissionError [WinError 5]` when replacing `manifest.json` on Windows.
  The fix (a bounded retry around file replacement, plus a `crash` line in the run log) is commit `7a4dc59`.
- Both folders are kept on Akshit's machine as records and are not committed (17 MB and 4.6 MB of raw responses).
- No fresh-machine live run: a stranger checks the committed run with replay, as the contract intends.

## The MCP server (read-only)

A local stdio server over finished runs, with four tools: `list_runs`, `list_verdicts`, `get_evidence_card` and
`get_run_log`. It never decides a gate, starts a run, reaches the network, calls the LLM, writes a file, reads
outside `out/runs/` or returns raw board responses
([CONTRACT.md §6](CONTRACT.md#the-mcp-server-my-d5) <!-- says: "### The MCP server (my D5)" -->).

```
claude mcp add sponsorscout -- python -m sponsorscout.mcp_server
```

## The packet and the other documents

| Document | |
|---|---|
| [packet/](packet/) <!-- says: "01-brief.md" --> | the ten-document evidence chain, 01 brief to 10 transfer reflection |
| [CONTRACT.md](CONTRACT.md) <!-- says: "## Signature" --> | the rules, written and signed by Akshit before any code |
| [tests/CASES.md](tests/CASES.md) <!-- says: "Totals: 63 cases, 14 of them deliberate failures (2 known limits)" --> | Akshit's test cases |
| [DECISIONS.md](DECISIONS.md) <!-- says: "| D5 |" --> | his decisions D1–D8 |
| [SOURCES.md](SOURCES.md) <!-- says: "## Third-party software" --> | every data source and third-party license |
| [SIGNOFF.md](SIGNOFF.md) <!-- says: "**Signed:** Akshit Verma, 2026-12-20" --> | Akshit's sign-off: what was checked, how, what wasn't, what isn't claimed |
| [FRICTIONAL.md](FRICTIONAL.md) <!-- says: "## What I learned" --> | Akshit's account of where the work was hard, in his words |
| [STRANGER-RUN.md](STRANGER-RUN.md) <!-- says: "## In Ethan's own words" --> | Ethan G.'s run of the fresh-clone steps on macOS, 2026-12-20 |

## Privacy

- Only the fictional persona is used. No résumé, contact list or conversation transcript of Akshit's is in this
  repository.
- The LCA extract keeps 11 columns and drops every person's name, email, phone number and address
  ([CONTRACT.md §6](CONTRACT.md#personal-data) <!-- says: "### Personal data" -->). The DOL files themselves are git-ignored.
- Raw board and SEC responses are saved exactly as published, because G1 approvals and replay are bound to their
  SHA-256 and CONTRACT §10 rules out editing them. They are public postings and filings, and **some carry contact
  details the companies published**: 27 of the 1,477 committed files in `out/runs/live-3/raw/` contain an
  email-like pattern, mostly company inboxes (careers, accommodations, people teams) and a few named employees'
  addresses. The contact-detail scan covers SponsorScout's own outputs, not these raw files.
- SponsorScout's own outputs replace any email or phone number with [email removed] or [phone removed].
- The only secret, the SEC contact, lives in the environment variable and appears nowhere in the repository.
- Akshit Verma's name appears as the person who made each gate decision.

## Demo recording

Narrated by Akshit Verma, recorded on 2026-12-20. The MP4 is kept out of git.

| | |
|---|---|
| Link | https://drive.google.com/file/d/1DX9f_XSVA-_4oCMMP066cmTQQ8xuNO81/view?usp=drive_link |
| Filename | `SponsorScout_Demo.mp4` |
| Length | 4:59.7 |
| Size | 144,723,091 bytes |
| SHA-256 | `8fc558d87ff1d7294197c546c0efdc840f46f723e9ff227812bded52da1971f5` |

To check a downloaded copy: `Get-FileHash SponsorScout_Demo.mp4` (PowerShell) or `shasum -a 256 SponsorScout_Demo.mp4` (macOS).
