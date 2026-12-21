# Readback

**Aravind Ravi · INFO 7375 · Final project**

## Purpose

I built Readback to help a product manager decide whether an AI evaluation rubric means the same thing to two judges. It compares their scores, checks their citations and probes disagreements before proposing an edit. The PM controls whether any wording becomes a new rubric version. I designed the input format for rubrics beyond this example. I evaluated only AI recaps of AMI meetings.

**Result:** 1/5 planted hits and 0/5 false flags against a frozen bar of 5/5 and 0/5. The evaluation failed the bar.

In the LIVE, SEEDED-base held-out comparison, agreement fell from 6/6 on the vague C2 variant to 4/6 on my approved rewrite. **Decision: narrow.** [Transfer reflection](packet/10-transfer-reflection.md).

## Install

Requires Python 3.9+ and Git. The commands below are for a macOS or Linux shell. The app uses the Python standard library. The Claude CLI and an authorized account are needed only for live mode. Start with the offline FIXTURE workflow.

Clone the project branch from the fork. This downloads the whole course repository. During the stranger run the transfer was about 1.44 GiB. If you already have the branch locally, start in its `fall-2026/aravind-r/final-project` folder.

```sh
git clone --branch final-project-aravind-r https://github.com/aravindravi7/prompt-engineering-and-agentic-ai.git readback-review
cd readback-review/fall-2026/aravind-r/final-project
```

## Usage

From the final-project folder, run the fixture and generate a report. Use the same terminal window for all the commands below so `$run` stays set.

```sh
export PYTHONDONTWRITEBYTECODE=1
runroot=$(mktemp -d /tmp/readback-review.XXXXXX)
run="$runroot/check"
python3 -m readback run --data data/ami --split dev --provider fixture --budget 150 --out-root "$runroot" --run-id check
python3 -m readback report --run "$run"
printf '%s\n' "$run/report.html"
```

Open the report in your default browser. Run the command for your operating system in the same terminal.

macOS:

```sh
open "$run/report.html"
```

Linux with a desktop session:

```sh
xdg-open "$run/report.html"
```

If the file is not found, run `echo "$run"` in that terminal and check that the report command printed a path under that directory. Then try a wrong digest:

```sh
python3 -m readback gate --run "$run" --card r0-C4-1 --sha 0000 --approve --answer A
echo "exit=$?"
test ! -e "$run/rubric-v1.md" && echo "No rubric-v1.md"
```

The next command extracts the digest as a fixture convenience. For a real decision, read the card and digest on screen and type the digest yourself.

```sh
digest=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["card_sha256"])' "$run/cards/r0-C4-1.json")
python3 -m readback gate --run "$run" --card r0-C4-1 --sha "$digest" --approve --answer A
test -f "$run/rubric-v1.md" && echo "Fixture v1 created"
```

For custom inputs, see the [dataset format](CONTRACT.md) and the [action surface](packet/03-action-surface.md). Do not pass private context to the live provider.

## Example

- The FIXTURE report shows `awaiting_human`, **43 of 150 calls**, and C4 card `r0-C4-1`.
- The wrong digest yields `refused_hash_mismatch`, exit `2`, and no rubric version.
- Matching approval yields `applied` and creates `rubric-v1.md`.

After approval, a FIXTURE run resumed with the original run arguments plus `--resume` can produce a second C4 card. The fixture intentionally repeats the scripted split.

## Tests

Run both suites from the final-project folder:

```sh
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest discover -s tests/contract
python3 -m unittest discover -s tests/unit
```

My personal FIXTURE session used code at `cf8b158ab` and the commands later committed in this README. All 16 contract and 62 unit tests passed, wrong-digest approval exited 2, matching approval wrote v1, and answer B was refused with `refused_answer_mismatch`. [My sign-off](SIGN-OFF.md). The independent review of `822afae8` ran the quick start in a clean copy and reported **16 contract and 65 unit tests passed**. [My GitHub clone check](STRANGER-RUN.md#my-own-clean-clone-checks) used `aab4b80ed`. The checkout folder was created at **11:51:52 EST** on Dec 20. All **16 contract and 65 unit tests passed**. [Review](evidence/audit/review-2026-12-20.md).

## What's in this folder

| Folder | What I keep there |
|---|---|
| `readback/`, `tests/` | Working CLI and its contract and unit tests |
| `data/`, `eval/` | AMI inputs, frozen split and planted cases |
| `evidence/`, `out/` | Saved fixture evidence, manifest, live ledgers and reports |
| `packet/` | The ten-document evidence chain |
| `scripts/` | Markdown link checker and evidence manifest builder |
| `_source/` | Read-only snapshot of the October case study |
| Root Markdown files | [Contract](CONTRACT.md), [contract notes](CONTRACT-NOTES.md), [premortem](PREMORTEM.md), [predictions](PREDICTIONS.md), [design](DESIGN.md), [claims](CLAIMS.md), [evaluation plan](EVAL-PLAN.md), and the device documents linked below |

## What ran and what didn't

The LIVE dev run stopped without a card after a C4 self-flip. The LIVE evaluation with SEEDED wording variants completed at **1/5 hits and 0/5 false flags**, below the frozen bar. The [evidence](packet/07-evidence.md) separates these runs from FIXTURE checks. I approved the SEEDED C2 rewrite implementing A. In the LIVE, SEEDED-base comparison, C2 agreement fell from 6/6 to 4/6 on six held-out meetings. Coverage stayed 6/6 for each version. I would not ship the C2 rewrite as an improvement. The project used **155 of 260 live calls**. [Result](out/heldout-eval/result.json) · [Evidence](packet/07-evidence.md).

Known defect: the held-out ledger's `all_clauses_agree` stop string contradicts the saved scores. The evaluator uses this string whenever scoring completes normally, even when the judges disagree. Read the saved agreement figures for the outcome. [Artifact](packet/08-artifact.md) · [Held-out result](out/heldout-eval/result.json).

The interactive `serve` command was not built, Windows was not tested, and the [stranger run](STRANGER-RUN.md) completed the macOS fixture workflow after one report-opening intervention. [Gate status](packet/05-gates.md). Open the [Start here report index](out/index.html) for saved LIVE and SEEDED evidence. Run `python3 -m readback report --index out` only in a clone when you want to regenerate the tracked index. For the current workflow see [Design](DESIGN.md), [Evaluation plan](EVAL-PLAN.md), and [Claims](CLAIMS.md).

## Submission packet

1. [Brief](packet/01-brief.md)
2. [Data boundary](packet/02-data-boundary.md)
3. [Action surface](packet/03-action-surface.md)
4. [Plan](packet/04-plan.md)
5. [Gates](packet/05-gates.md)
6. [Premortem](packet/06-premortem.md)
7. [Evidence](packet/07-evidence.md)
8. [Artifact](packet/08-artifact.md)
9. [Audit note](packet/09-audit-note.md)
10. [Transfer reflection](packet/10-transfer-reflection.md)

[Sign-off](SIGN-OFF.md) · [Driver's seat](DRIVERS-SEAT.md) · [Stranger run](STRANGER-RUN.md) · [Frictional](FRICTIONAL.md) · [Sources and AMI credit](SOURCES.md)

## AI use

I used Claude Code for implementation, tests and evidence tooling; Claude.ai for planning, review feedback and editing; and Codex, at my direction, for editing my documents' grammar, formatting and phrasing and for several checks. The starting case study uses the AMI Meeting Corpus. [Full credits and data provenance](SOURCES.md).

## License

The Readback code and documentation are licensed under [MIT](LICENSE). The AMI Meeting Corpus material remains under [CC BY 4.0](data/ami/meetings/README.md). I recorded the decision in [FRICTIONAL.md](FRICTIONAL.md).

## Submission details

Recording (4:48, unlisted): [YouTube](https://youtu.be/tgfhNJm-b7c) · file `Ravi_Aravind_INFO7375_FinalProject_demo.mov` · SHA-256 `16ba33039290438bd2ad5fa8e2fc636e7995b5cf8b4a16295116687a43700cd2`. The video is kept out of GitHub. GitHub folder: [Readback final-project folder](https://github.com/aravindravi7/prompt-engineering-and-agentic-ai/tree/final-project-aravind-r/fall-2026/aravind-r/final-project). Final commit: listed in the Canvas submission.
