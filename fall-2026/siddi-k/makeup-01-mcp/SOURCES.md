# Sources and AI disclosure

Make-up Assignment 1 · **Option 1** · Siddi Kommuri · INFO 7375 Fall 2026 · all sources accessed 2026-11-18; chapter, lesson server, and spec release list rechecked unchanged 2026-12-13

## Repo (the course material being compared)

- Chapter 8, *MCP from scratch* — https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/chapters/08-mcp-from-scratch.md (last changed in commit `7614e9d`, 2026-10-11; review sidecar `08-mcp-from-scratch.md.verified.json` says `"verified": false`). Saved copy: `evidence/sources/08-mcp-from-scratch.md`.
- Lesson server and tests — `lessons/08-mcp-from-scratch/code/main.py` (sha256 `948337af…`) and `code/tests/test_main.py`, repo HEAD `1fe748fa66bb7a384c80eeb57e17a8df3484fe07`. Copies in `demo/course_server/`, run unmodified.

## Outside sources

1. **MCP specification 2025-11-25** (the version the chapter cites; now called "Legacy") — lifecycle https://modelcontextprotocol.io/specification/2025-11-25/basic/lifecycle · tools https://modelcontextprotocol.io/specification/2025-11-25/server/tools · schema (ToolAnnotations) https://modelcontextprotocol.io/specification/2025-11-25/schema · authorization https://modelcontextprotocol.io/specification/2025-11-25/basic/authorization
2. **MCP specification 2026-07-28** (current) — changelog https://modelcontextprotocol.io/specification/2026-07-28/changelog · versioning https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning · server/discover https://modelcontextprotocol.io/specification/2026-07-28/server/discover · stdio https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio · release dates from https://github.com/modelcontextprotocol/modelcontextprotocol/releases (RC 2026-05-29, final 2026-07-28)
3. **AI tool: Claude (`claude-sonnet-5-5`)**, prompted through the Claude Code CLI 2.1.321 in a fresh session with no tools, no project settings, and no memory (`--tools "" --no-session-persistence --strict-mcp-config --setting-sources project`), 2026-11-18 15:58 UTC. Prompts and raw JSON replies: `evidence/ai-prompts/prompt-A.txt`, `prompt-B.txt`, `run-A.json`, `run-B.json`.
4. **Invariant Labs**, Luca Beurer-Kellner and Marc Fischer, *MCP Security Notification: Tool Poisoning Attacks*, 2025-04-01 — https://invariantlabs.ai/blog/mcp-security-notification

Saved copies of the spec pages are in `evidence/sources/`.

## AI disclosure

- **Claude (Opus 5.5, in Claude Code)** worked with me in this session. It downloaded the chapter and spec pages, wrote and ran `demo/run_demo.py`, checked claims against the saved pages, drafted COMPARISON.md, SCRIPT.md, and this file, and built the video (`video/build.py`: cards, Kokoro narration, render, QC).
- **Claude (Sonnet 5.5, fresh session)** was used as an outside *source* (source 3 above). Its answers appear in the video word for word and are fact-checked in COMPARISON.md D1, D6, and D7.
- **ChatGPT** — I used it to help evaluate the sources and prepare the video content. (That chat is not saved in this folder.)
- **The narration voice is synthetic**: Kokoro TTS, voice `am_onyx`, the brutalist.art toolkit's default narrator. The video uses none of the instructor's persona lines.
- **What I did myself:** I chose Option 1 and Chapter 8, reviewed the chapter's findings, source comparisons, and demonstration results, and used ChatGPT to help evaluate the sources and prepare the video content. The verdict (video part 7, COMPARISON.md) is the text I supplied on 2026-12-13.
