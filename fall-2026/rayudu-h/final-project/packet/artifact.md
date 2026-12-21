# Artifact

The working system is this folder. This page is the precise way to run it, a map of where each agentic part lives in the code, and what one real run produced.

## What it is

**Fair Rate** reads a Massachusetts electric bill. With a person approving at two gates, it answers one question: did the competitive supplier charge more than the utility's basic service would have, for the same kWh and days? If so, it says by how much and how to switch back. It runs on the command line, or as a basic local Streamlit page added on Dec 20, in Python 3.12, with Claude Haiku 5.5. See [`../architecture.svg`](../architecture.svg) for the diagram and [`../README.md`](../README.md) for the full guide.

## Run it

Setup (once). The full clone command is in the README.

```bash
cd fall-2026/rayudu-h/final-project
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt          # also needs: brew install tesseract poppler
python -m pytest -q                      # 53 tests
```

| What you want | Command | Needs a key? | Cost |
|---|---|---|---|
| One bill, you at both gates, from saved answers | `python -m fairrate check bills/practice/P004.pdf` | no | $0 |
| The controlled failure (Gate 2 flags the kWh) | `python -m fairrate check bills/controlled/CF1.jpg` | no | $0 |
| Your own bill | `python -m fairrate check path/to/bill.pdf --live --show-image` | yes (`.env`) | under 1 cent |
| Score the 150 practice bills | `python -m fairrate eval --set practice` | no | $0 |
| Reproduce the held-out result from saved answers | `python -m fairrate eval --set test --again` | no | $0 |
| The same gates on a local web page (http://localhost:8501) | `streamlit run app.py` | no, for the bills in this repo | $0 |

At each gate, type `a` to approve, `r` to refuse or `d` to defer. Gate 2 also offers `f` to fix a field. On Dec 20 a fresh clone (commit `fd0cb47`) ran the replay commands and `check bills/practice/P001.pdf`; the other rows were run in the working folder. See [`../STRANGER-RUN.md`](../STRANGER-RUN.md) for the final clean-clone run. (Updated Dec 20 after the review, #11.)

## Where each agentic part lives

| The assignment asks for | In Fair Rate | Code |
|---|---|---|
| **A loop** that observes, decides, acts, records and stops | Read the bill, then Gate 1, then the form, checks, rules and re-read (loop), then Gate 2 (loop on fixes), then the math, then wording, verify and redraft (loop), then the answer | `fairrate/controller.py:148–281` (`_steps`); records at `:71–82` |
| **Exits it designed** | `done`, `already_basic`, `cant_verify`, `out_of_scope`, `deferred`, `refused`, `over_budget`, `policy_violation`, and `stopped` (window closed or Ctrl-C; added Dec 20) | `controller.py:116–146` (`execute`); `cli.py:75–87` |
| **A budget** | 4 model calls, 2 redrafts, 60 s outside the gates, 13 steps, a $15 spending cap | `controller.py:24, 76–82, 99–101`; `fairrate/model.py:115–116` |
| **Tools** | PDF text and OCR (`reader.extract_text`), masking (`reader.mask`), Claude (`ClaudeClient.call`), the six checks (`checks.run_checks`), the price table (`rates.basic_cost`), the number check (`explain.verify_numbers`) | `reader.py:27, 65`; `model.py:106`; `checks.py:87`; `rates.py`; `explain.py:24` |
| **A permission policy enforced in code** | Reads only the given bill and the project's own data; the run's own files are written only inside `runs/<id>/`; connects only to `api.anthropic.com`; "accept as read" allowed only in evaluations. Not every write goes through it: the model client writes `replay/<kind>/` and `spend.json` without a policy check (found by the review; both now in `.gitignore`). (Updated Dec 20 after the review, #7.) | `fairrate/policy.py:13, 40–57`; called at `model.py:123` and `controller.py:150–151`; the two writes outside it: `model.py:85–91, 136–137` |
| **Memory or state** | Each run's records in `runs/<id>/`; the deferred list (12 hours) in `state.json`; the spending ledger in `spend.json`; saved model answers in `replay/` | `fairrate/gates.py:71–106`; `model.py:78–91, 106–112` |
| **A stop condition that isn't "the model said it was done"** | Only the exits above end a run. Fixed rules choose each next step from the checks, never from the model. | `checks.py:160` (`decide`), used at `controller.py:191` |
| **A human gate bound to what the person saw** | Gate 1: the exact masked text, fingerprinted with SHA-256 and checked again before every call. Gate 2: the values and quotes, fingerprinted; a fix cancels the approval, and other flagged fields stay flagged (updated Dec 20 after the review, #4). | `controller.py:161–177, 208–239`; `gates.py:22, 44–55` |

## One real run: the controlled failure, CF1

Live, Claude Haiku 5.5, Dec 19, 2026, 22:54–23:23 CST. Hemanth was at both gates. Full record: [`../evals/controlled-failure-CF1.md`](../evals/controlled-failure-CF1.md).

The step record, copied verbatim from [`../evals/CF1-run/tool_results.jsonl`](../evals/CF1-run/tool_results.jsonl):

```
{"step": "read_bill", "at": "2026-12-19T22:54:54", "method": "tesseract", "chars": 713, "masked": ["account", "street", "name", "city"]}
{"step": "gate1", "at": "2026-12-19T22:59:27", "choice": "approve", "fingerprint": "5649df5b53b4"}
{"step": "check_fields", "at": "2026-12-19T22:59:34", "failed": ["1_quote_not_in_text"], "problems": {"quotes": ["kwh"]}}
{"step": "rules_c1", "at": "2026-12-19T22:59:34", "action": "reread", "flagged": []}
{"step": "check_fields", "at": "2026-12-19T22:59:39", "failed": ["1_quote_not_in_text"], "problems": {"quotes": ["kwh"]}}
{"step": "rules_c1", "at": "2026-12-19T22:59:39", "action": "gate2", "flagged": ["quotes"]}
{"step": "gate2", "at": "2026-12-19T23:23:16", "choice": "approve", "fingerprint": "7e663343db00", "flagged": ["quotes"]}
{"step": "compare", "at": "2026-12-19T23:23:16", "supplier": "75.77", "basic": "65.77"}
{"step": "verify_numbers", "at": "2026-12-19T23:23:17", "bad": []}
{"step": "answer", "at": "2026-12-19T23:23:17", "chars": 720}
```

The answer it printed, copied verbatim from [`../evals/CF1-run/answer.md`](../evals/CF1-run/answer.md):

> For the billing period Jul 17, 2026 to Aug 16, 2026 (30 days, 404 kWh), your supplier charged $75.77. Basic service would have cost $65.77. Your supplier was more than basic service by $10.00.
>
> How to switch back:
> 1. Call your supplier (Example Energy, 1-800-555-0100) and ask to cancel and return to basic service.
> 2. Ask about a cancellation fee. It is listed in your contract summary.
> 3. If you can't reach the supplier, call your utility at 1-800-322-3223 and ask to return to basic service.
> 4. The switch starts at your next meter reading if you ask at least 2 business days before it.
> 5. If you were switched without saying yes, you can file a complaint with the Massachusetts Department of Public Utilities (DPU).

Two things have changed since this run:
- **Step 4 now has new wording.** On Dec 20 it was changed to match mass.gov: through the supplier, at the next meter reading; through the utility, within 2 business days. See [`../SOURCES.md`](../SOURCES.md) section 2.
- **Gate 2 now flags only the failed field** (`kwh`) instead of the general "quotes" flag.

## The records every run writes

Each run writes these files to `runs/<id>/`. That folder is gitignored, and committed copies of the two runs above are in `evals/`.

| File | What it holds |
|---|---|
| `tool_results.jsonl` | every step, with time, result and any failed check |
| `model_calls.jsonl` | every Claude call: model, tokens, cost, whether it came from a saved answer, the reply |
| `approvals.jsonl` | each gate decision, with the full SHA-256 fingerprint of what the person saw |
| `claims.json` | the numbers the answer is built from, and each price line with its source |
| `answer.md` | what the person was shown |
| `state.json` | the outcome, or what a deferred run needs to resume |

The bill copy (`bill.pdf` or `bill.jpg`) is deleted when the run ends (D8).

## Toolchain

Python 3.12.9 · tesseract 5.5.1 · poppler 25.09.1 · anthropic SDK 2.23.0 · reportlab 4.3.1 · Pillow 10.4.0 · numpy · pytest 8.3.3 · streamlit 1.68.0 · Claude Haiku 5.5 (`claude-haiku-5-5`). Versions and licenses are in [`../SOURCES.md`](../SOURCES.md) section 6.

## Not in the artifact

Cut on Dec 19 (Hemanth: "yes accept the cuts, yes to all five"):
- the cheaper-offers list
- the mover estimate and the comparison across all four utilities
- a web page (a basic local Streamlit page was added on Dec 20 at Hemanth's request: "no, I want a basic streamlit webapp ui and record it there")
- Docker

There's no Azure deployment either (D3, "ready to deploy to Azure later"; not built).
