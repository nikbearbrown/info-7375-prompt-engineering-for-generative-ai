# Fair Rate

Fair Rate reads a Massachusetts electric bill and answers one question: **did your competitive electricity supplier charge you more than the utility's basic service would have, for the same kWh and the same days?** If so, it says by how much and how to switch back. It never switches you and never picks a supplier for you. It masks your name, address and account number, and shows you the exact text before anything is sent (Gate 1).

INFO 7375 final project, Fall 2026. Owner: Hemanth Rayudu. Built with Claude Code. Every decision is in [`roadmap.md`](roadmap.md), quoted in Hemanth's own words.

![architecture](architecture.svg)

## How it works

1. **Read the bill.** A PDF's text is read directly. A photo goes through OCR (tesseract). The name, address and account number are masked before anything else happens.
2. **Gate 1, you.** You see the exact masked text that would go to Claude, and you approve, refuse or defer it (deferred runs are kept for 12 hours). If you refuse, nothing is sent.
3. **Claude fills a form.** Claude Haiku 5.5 fills in 10 fields: utility, dates, kWh, supplier, price, charge and so on. Each value comes with a quote copied from the bill.
4. **Fixed checks and rules decide what happens next.** The model never decides. There are six checks:
   - every value appears in its quote, and every quote appears in the bill
   - kWh × price matches the charge
   - the dates make sense
   - the utility is in Massachusetts
   - no required field is missing
   - there is a supplier (a "yes, on basic service" on a bill that names a supplier is flagged for you at Gate 2)

   Hemanth's rules turn each failed check into a next step: read again once, flag it for you, or stop.
5. **Gate 2, you.** You check each number against the bill image. Flagged fields are marked. Fixing a value cancels the approval and runs the checks again; the other flagged fields stay flagged.
6. **The answer.** Code, not the model, works out what basic service would have cost, day by day, from the official price table (`data/rate_table.csv`). Claude puts the result into plain words, and a number check rejects any number that isn't in the calculation. If the supplier charged more, you get the steps to switch back.

Budgets for each bill (Hemanth's D6): 4 model calls, 2 redrafts, 60 seconds not counting time at the gates, and 13 steps. A run ends only through one of these exits:

| Exit | Meaning |
|---|---|
| `done` | an answer, with switch-back steps if the supplier charged more |
| `already_basic` | no supplier on the bill, so nothing to compare |
| `cant_verify` | a field is missing or unreadable, or a flagged field wasn't confirmed at Gate 2 |
| `out_of_scope` | not a Massachusetts utility Fair Rate covers |
| `deferred` | you chose to decide later (kept 12 hours) |
| `refused` | you refused at a gate |
| `over_budget` | a call, time, step or $15 spending limit was reached |
| `policy_violation` | a file or network action outside what's allowed |
| `stopped` | you closed the window or pressed Ctrl-C before the answer; the copy of the bill is deleted |

## Results (Claude Haiku 5.5, all on made-up bills)

| Run | Result | Wrong dollar amounts | Cost | File |
|---|---|---|---|---|
| Practice, first run (150 bills) | 137 / 150 | 0 | $0.10 | [`evals/practice-20261219-222121.json`](evals/practice-20261219-222121.json) |
| Practice, after Hemanth's fixes | **148 / 150** | 0 | under $0.01 (saved answers reused) | [`evals/practice-20261219-223601.json`](evals/practice-20261219-223601.json) |
| **Test set, run once (50 locked bills)** | **49 / 50** | **0** | $0.04 | [`evals/test-20261219-224727.json`](evals/test-20261219-224727.json) |
| Controlled failure CF1 | caught at Gate 2; answer matches the key | 0 | $0.002 | [`evals/controlled-failure-CF1.md`](evals/controlled-failure-CF1.md) |

- Live speed: about 4–5 s per bill, 12 s at most. Every bill finished in under 60 s.
- All three misses (practice P071 and P126, test T031) are photos where the OCR split a name, phone number or price across two lines. Fair Rate stops these at Gate 2 for a person to check. Hemanth chose to keep the check strict: "for C I do not recommend it".
- The 50 test bills were sealed with SHA-256 before any run (`bills/TEST-SET.sha256`) and run live once (`evals/TEST-RUN.json`).

## Demo video

[Fair Rate demo, 4:47](https://northeastern-my.sharepoint.com/:v:/g/personal/rayuduhemanth_r_northeastern_edu/IQBlECiipai-T4Cd7VJoGhLwAcAI0N_V71YiaAdUmPSXApA) (Northeastern OneDrive).

| File | Length | Size | SHA-256 |
|---|---|---|---|
| `fair_rate_demo.mp4` | 4:47 | 12,719,127 bytes | `24cb378f4bc3f5c2bcbfebad95558453126babcad5120157dce85f6f772f290b` |

- Recorded on Dec 20 by Hemanth, narrating in his own voice from a script Claude drafted ([`demo/narration-script.md`](demo/narration-script.md)).
- Edited by Claude with [`demo/build_video.py`](demo/build_video.py): two takes joined, a 16-second silent stretch that showed his desktop cut, and other pauses fast-forwarded 6×. Speech plays at normal speed.
- The run shown is `runs/20261220-185001-a4eb40`, which is not in git (`runs/` is ignored).
- The MP4 is not in this repo.

## What you need

- **Python 3.12**. Tested on macOS only, with 3.12.9. Linux is untested: `--show-image` uses the macOS `open` command.
- OCR and PDF tools:
  - macOS: `brew install tesseract poppler`
  - Debian/Ubuntu (untested): `sudo apt install tesseract-ocr poppler-utils`
- Built with tesseract 5.5.1 and poppler 25.09.1. Other versions can read a photo slightly differently. If that happens, replay stops with "no saved model answer", and that bill needs `--live` and a key.

## Set up

Get the code. The course repo is about 1.4 GB, so this fetches only Fair Rate's folder:

```bash
git clone --filter=blob:none --no-checkout --depth 1 https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd info-7375-prompt-engineering-for-generative-ai
git sparse-checkout set fall-2026/rayudu-h/final-project && git checkout
cd fall-2026/rayudu-h/final-project
```

If you already have the whole course repo, just `cd fall-2026/rayudu-h/final-project`. Then:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m pytest -q          # 53 tests, no key needed
```

## Run it without a key (replay mode)

Every Claude answer from the runs above is saved in `replay/`, under a fingerprint of the exact request. Without `--live`, Fair Rate reuses those saved answers, so nothing is sent and nothing is spent.

```bash
python -m fairrate verify-seal                       # the 50 test bills are unchanged
python -m fairrate eval --set practice               # 150 practice bills -> 148/150
python -m fairrate eval --set test --again           # the locked 50, from saved answers -> 49/50
python -m fairrate check bills/controlled/CF1.jpg    # one bill, you at both gates
python -m fairrate check bills/practice/P001.pdf     # a finished answer
```

- `--again` is needed because the test set was already run once. Replaying it sends nothing and doesn't change the run-once record. Only a live test run writes that record.
- Replay works only for the bills in this repo. A new bill needs a key.
- Each eval writes a new results file to `evals/`.

## Run the web page

```bash
streamlit run app.py         # from the project folder, with .venv active
```

It opens http://localhost:8501.

- Local only: the page listens on localhost (127.0.0.1), and Streamlit's usage statistics are off (`.streamlit/config.toml`).
- The same gates and records as `check`: you approve the masked text at Gate 1 and check the numbers at Gate 2.
- An uploaded bill is deleted after the run.
- A gate left waiting for 30 minutes ends the run `stopped`.
- With "live" off, only saved answers are used, so only the bills in this repo work. An uploaded bill needs "live" and a key.

## Run it on your own bill (live)

```bash
cp .env.example .env        # then paste your Anthropic API key after ANTHROPIC_API_KEY=
python -m fairrate check path/to/your-bill.pdf --live --show-image
```

- `.env` is in `.gitignore`, so it is never committed and the key is never printed.
- The model is set by `FAIRRATE_MODEL` (default `claude-haiku-5-5`).
- All live calls together are capped at **$15**, tracked in `spend.json`. Fair Rate stops 25 cents before the cap.
- **Your bill stays on your machine.** Only the masked text you approve at Gate 1 goes to Anthropic's API. The copy of the bill in `runs/<id>/` is deleted when the run ends. The run records keep only the masked values.
- **Two writes outside the run folder.** A live call also saves Claude's answer in `replay/<kind>/` (the form, with quotes copied from the masked text) and adds its cost to `spend.json`. These two writes don't go through the run's write policy (found by the review, #7), and they are not deleted when the run ends.
- Never commit a real bill or its answers. `runs/`, `spend.json` and `replay/` are in `.gitignore`: the saved answers already in the repo stay tracked, but a new answer from your bill is not picked up by `git add`.

## All commands

| Command | What it does |
|---|---|
| `python -m fairrate check <bill> [--live] [--show-image]` | one bill, with you at both gates (`--show-image` opens the bill at Gate 2) |
| `python -m fairrate deferred` | the deferred list, with time left; runs older than 12 hours are deleted |
| `python -m fairrate resume <run_id> [--live]` | pick a deferred run back up |
| `python -m fairrate eval --set practice\|test [--live] [--limit N] [--again]` | score a whole set against its answer keys (no person at the gates: a flagged form ends `cant_verify`) |
| `python -m fairrate make-bills [--force]` | regenerate the made-up bills (refused while the test set is sealed) |
| `python -m fairrate seal` / `verify-seal` | seal the test set / check the seal |

## What it covers, and what it doesn't

- **Utilities:**
  - National Grid (Massachusetts Electric)
  - Eversource East (NSTAR)
  - Eversource West (Western Massachusetts Electric)
  - Unitil (Fitchburg Gas and Electric)
- **Prices:** residential *fixed* basic service prices from Feb 1, 2026 to Jan 31, 2027. All 8 prices were checked against official sources on Dec 19, 2026; see [`data/RATE-SOURCES.md`](data/RATE-SOURCES.md), with the PDFs in `data/sources/`.
- **Fixed, not variable:** utilities also offer a monthly variable basic service price. Fair Rate doesn't use it; for example, Unitil's $0.31010 for January 2027 isn't in the table. A bill on dates outside the table ends `cant_verify`.
- **Photos:** a value split across two lines by the OCR stops at Gate 2 (see Results). A blank utility name ends "missing field(s): utility". A garbled Massachusetts utility name ends "can't read the utility, please check it". A real out-of-state utility ends `out_of_scope`.
- **Masking:** the name, address and account number are masked by fixed patterns, which can miss lines on a real bill (review #6). A street line ending in "Apt 3" is not masked, and then the name above it isn't either; a stub line like "BOSTON MA 02115" (no comma) isn't masked. That is why Gate 1 shows you the exact text before anything is sent.
- **The bill copy:** each run works on a copy of the bill in `runs/<id>/` and deletes it at the end, including when you close the window or press Ctrl-C. A forced kill (`kill -9`), a crash, or a power cut can still leave that copy behind; `runs/` is never pushed. Evaluation runs (`eval`) are the exception: they keep their copy of each made-up test bill in `runs/eval-<set>/<id>/` (`keep_bill=True`, `fairrate/cli.py:158`), under D8's "keeping the test bills are safe as they're synthetic".
- **Open limits found by the review (Dec 20), not fixed** ([`packet/audit-note.md`](packet/audit-note.md)):
  - **Eversource East or West** is chosen only from the company name on the bill (#5). A bare "Eversource" ends `out_of_scope`. A western-Massachusetts bill that prints "NSTAR Electric" would be priced as East, 1.4–2.0¢/kWh off. Not tested on a real western-Massachusetts bill.
  - **The answer's wording** is checked only for numbers that aren't in the calculation (#8). Swapping the two amounts, or "more" for "less", would pass that check. The evaluation scores the numbers, not the sentence; a sample of saved answers showed no wrong direction.
  - **Fixes at Gate 2 count toward the 13-step budget** (#9). A run with a re-read and two fixes can end `over_budget` after you approve.
  - **Resume starts over at Gate 1** (#10): the bill is read and sent again, and fixes made before deferring are lost. Each deferral restarts the 12-hour clock.
- **All 200 test bills and the controlled-failure bill are made up** (`fairrate/generator.py`, seed 20261219). No real bill is in this repo.

### Cut on Dec 19 to finish on time

Hemanth: "yes accept the cuts, yes to all five". Not built:
- the list of cheaper supplier offers
- the estimate for people moving to Massachusetts, and the comparison across all four utilities
- a web page: cut on Dec 19, then a basic local Streamlit page was added on Dec 20 at Hemanth's request ("no, I want a basic streamlit webapp ui and record it there")
- Docker

### Changed since the pitch and the film

- The film's screens were marked EXAMPLE. The build runs as commands in a terminal, plus the basic local Streamlit page added on Dec 20 (see "Run the web page").
- The cheaper-offers screen is gone.
- The model is Claude Haiku 5.5. Hemanth: "so that we detect problems before we spend more money and later we can switch to sonnet 5.5 based on the performance".
- Two human gates were added. Fixed rules, not the model, decide each next step.

### Azure, later

D3 was "Local but ready to deploy to Azure later". Nothing Azure is built. Claude's note on what deploying would take (not decided): hosting for the web page, which today runs only on localhost, storage for the deferred list, and a key vault for the API key.

## What's where

| Path | What |
|---|---|
| `fairrate/reader.py` | PDF text, OCR for photos, masking |
| `fairrate/model.py` | the Claude client: replay, $15 cap, the 10-field form, the wording step |
| `fairrate/checks.py` | the six checks and Hemanth's rules |
| `fairrate/gates.py` | the two gates, fingerprints, the 12-hour deferred list |
| `fairrate/controller.py` | one run, step by step, with budgets, exits and records |
| `app.py` | the local Streamlit web page (Dec 20) |
| `fairrate/webgates.py` | connects the web page to the same controller and gates; a gate waits 30 minutes |
| `fairrate/rates.py` | which utility zone, and the day-by-day basic service cost |
| `fairrate/explain.py` | plain-language answer, number check, switch-back steps |
| `fairrate/policy.py` | what a run may read, write and connect to (only `api.anthropic.com`) |
| `fairrate/generator.py` | makes the 200 made-up bills and their answer keys |
| `bills/` | `practice/` (150), `test/` (50, sealed), `controlled/CF1` |
| `data/` | price table and its sources |
| `evals/` | every scored run, the run-once record, the controlled failure |
| `replay/` | saved Claude answers, for running without a key |
| `packet/` | the ten packet files: brief, data boundary, action surface map, plan, gates, pre-mortem, evidence, artifact, audit note, transfer reflection (with the **sign-off** and **driver's seat**) |
| `demo/` | the demo video's narration script and the script that edited it |
| `roadmap.md` | decisions, in Hemanth's words, and the schedule |
| `FRICTIONAL.md` | Hemanth's own account, in his words |
| `FRICTIONAL-NOTES.md` | Claude's timestamped log of every check and change |
