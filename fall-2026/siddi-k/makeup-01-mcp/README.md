# Make-up Assignment 1 · Option 1 · Siddi Kommuri

INFO 7375 Prompt Engineering for Generative AI · Fall 2026

**Topic:** Chapter 8, *MCP from scratch* — [chapters/08-mcp-from-scratch.md](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/chapters/08-mcp-from-scratch.md), compared with the official MCP specification, a fresh Claude session, and Invariant Labs' tool-poisoning report.

**Video:** `video/exports/Kommuri_Siddi_INFO7375_MakeUp1_Option1.mp4` — in the Canvas zip `Kommuri_Siddi_INFO7375_MakeUp1_Option1.zip`; the course repo git-ignores MP4 files, so it is not on GitHub (4 min 44 s, 1920×1080, synthetic voice Kokoro `am_onyx`; QC in `video/qc/QC.md`, Whisper transcript check in `video/qc/TRANSCRIPT-CHECK.md`; I listened to the two spots it flagged, my name at 0:00 and "doesn't" at 3:34, and both sound right — 2026-12-13) · captions: `video/exports/Kommuri_Siddi_INFO7375_MakeUp1_Option1.srt`

## What I found

- **The chapter's claims about its own server hold.** Run unmodified, the server matched all 13 behaviors the chapter predicts (`evidence/demo/RESULTS.md`).
- **But the chapter is a protocol version behind.** It teaches the `initialize` handshake from MCP 2025-11-25. MCP 2026-07-28 (released 2026-07-28) removed that handshake and calls 2025-11-25 "Legacy". The chapter was rewritten on 2026-10-11 and doesn't mention this. The repo marks it as an AI draft, `verified: false`.
- **A 2026 client can still use the chapter's server:** the spec's `server/discover` probe gets `-32000`, which marks the server as legacy, and the fallback handshake works.
- **Claude** (a fresh session) described the same older version but warned that its knowledge might be out of date. It named attacks the chapter doesn't, such as the "rug pull", which Invariant Labs documented on 2025-04-01.
- **My verdict** (video part 7, `COMPARISON.md`): the spec is most accurate; Chapter 8 is most useful.

## Where each rubric item is

| Rubric item | Where |
|---|---|
| Topic & repo grounding | video parts 1–2 · `COMPARISON.md` header · `evidence/sources/08-mcp-from-scratch.md` |
| External research (≥ 2 sources, one AI tool, prompts shown) | video part 3 · `SOURCES.md` · `evidence/ai-prompts/` (exact prompts + raw replies) |
| Comparison (similarities, differences, judgment) | video parts 5–7 · `COMPARISON.md` (A1–A4, D1–D7, verdict) |
| Brutalist video | `video/exports/…mp4` — text cards in the brutalist.art palette, every quote and transcript line from a saved file (`video/FACTCHECK.md`) |
| Option 1: concrete demo | video part 4 · `demo/run_demo.py` · `evidence/demo/RESULTS.md` |
| Submission & AI disclosure | this README · `SOURCES.md` · video part 8 · option number in the title |

## Folder

| Path | What it is |
|---|---|
| `SCRIPT.md` | narration, approved by me on 2026-12-13 (part 7 is my verdict, verbatim) |
| `COMPARISON.md` | the evidence table: agreements, differences, verdict |
| `SOURCES.md` | every source with links and dates, plus the AI disclosure |
| `demo/run_demo.py` | runs the chapter's server (`demo/course_server/main.py`, unmodified) and records everything |
| `evidence/demo/` | the demo's output: transcripts (`*.jsonl`), test logs, `RESULTS.md`, `summary.json` |
| `evidence/ai-prompts/` | the two prompts sent to Claude and its raw JSON replies |
| `evidence/sources/` | saved copies of the chapter, the spec pages, the release list, and the Invariant Labs page |
| `video/` | `storyboard.py` (one card per narration line), `build.py` (check → voice → cards → master → qc), `FACTCHECK.md`, `qc/QC.md` |

## Reproduce

```bash
python -I demo/run_demo.py
python video/build.py all
python -I make_zip.py
```

The video build needs the brutalist.art toolkit (its Kokoro model, fonts, and pronunciation rules) as a sibling folder or at `$ART_HOME`, with its venv Python and ffmpeg on PATH. `video/build.py check` fails if any narration line differs from SCRIPT.md or any on-screen quote is missing from its saved source.

**Not on GitHub, in the Canvas zip only:** the MP4 (repo-wide MP4 ignore rule) and the saved copy of the Invariant Labs page (`evidence/sources/invariantlabs-mcp-security-notification.html`, a third-party page; the link and the one quoted sentence are in SOURCES.md). To run `video/build.py check` from a GitHub copy, save that page to the same path first. Card PNGs and per-line WAVs are left out everywhere because `video/build.py` regenerates them.
