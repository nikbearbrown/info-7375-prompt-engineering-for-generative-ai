# Script — approved by Siddi 2026-12-13

Make-up Assignment 1 · Option 1 · Chapter 8: MCP from scratch. Narration is spoken text (numbers spelled for the synthetic voice); **ON SCREEN** is what the frame shows. Every on-screen JSON line is copied from `evidence/demo/` or `evidence/ai-prompts/`, not retyped.

Siddi's changes (2026-12-13): name Siddi Kommuri in part 1; part 7 = Siddi's verdict, verbatim; part 8 discloses ChatGPT's help; everything else unchanged. Voice: the brutalist.art toolkit's default narrator, Kokoro `am_onyx` (no instructor persona lines).

Target ≈ 4½ minutes.

---

## 1 · Title (≈10 s)

**ON SCREEN:** `MAKE-UP ASSIGNMENT 1 · OPTION 1` / `SIDDI KOMMURI · INFO 7375 · FALL 2026` / `CHAPTER 8 — MCP FROM SCRATCH` / `REPO vs. SPEC vs. CLAUDE`

> Make-up Assignment 1, option 1. I'm Siddi Kommuri. My topic is Chapter 8 of the course book, MCP from scratch. I compared it with the official MCP specification and a fresh Claude session, then ran the chapter's own server to check its claims.

## 2 · What the repo says (≈45 s)

**ON SCREEN:** the two flags (`initialized = False`, `ready = False`) → the 4-step order → `error` vs `isError` → the four ledgers table → sidecar `"verified": false`.

> The chapter builds a tiny MCP server in seventy-two lines of Python. It keeps two flags, initialized and ready. A client sends initialize, gets a reply, then sends an initialized notification. Only then will the server list or call tools. It separates two kinds of failure: a protocol error with a code, and a tool result marked is-error true.
> The real lesson is the subtitle: a tool can introduce itself perfectly and still deserve no trust. A clean handshake proves compatibility, not permission. So the chapter keeps four separate ledgers: protocol, capability, permission, and evidence.
> One more fact from the repo: the chapter is labeled an AI draft, marked verified false, still waiting for human review.

## 3 · Outside sources (≈20 s)

**ON SCREEN:** the four sources with links; the two prompts verbatim (`prompt-A.txt`, `prompt-B.txt`), model label `claude-sonnet-5-5`, run time `2026-11-18 15:58 UTC`.

> My outside sources: the MCP specification, both the November twenty twenty-five version the chapter cites and the current July twenty twenty-six version. A fresh Claude Sonnet session with no tools and two fixed prompts, shown here word for word. And Invariant Labs' April twenty twenty-five report on tool poisoning.

## 4 · Demo (≈45 s)

**ON SCREEN:** `RESULTS.md` part 1 table (13/13), then session A lines (too early → `-32000`; `office` → `505A Dana Hall`; `parking` → `isError: true`), then part 3 table (mutant 6/6 OK, added test FAILED).

> The demo. I ran the chapter's server unmodified. Its table and text make thirteen predictions. All thirteen held. Asking for tools too early gets error minus thirty-two thousand. After the handshake, looking up office returns five-oh-five A Dana Hall. A missing key comes back as a normal result with is-error true, not a protocol error.
> The chapter also admits its six tests are too weak: a server that skips the notification still passes. I built that broken server. All six tests passed. The one extra test the chapter suggests caught it.

## 5 · Where they agree (≈30 s)

**ON SCREEN:** COMPARISON.md rows A1–A3 with the quoted spec lines.

> Where the sources agree. On the old start-up order, the chapter, the November spec, and Claude describe the same steps. On errors, the spec draws the same two layers and even uses the same code for an unknown tool. On trust, all three agree that a description is the server talking about itself. The spec says annotations from untrusted servers must be treated as untrusted, and a human should be able to deny any tool call.

## 6 · Where they differ (≈70 s)

**ON SCREEN:** changelog line "Make MCP stateless: remove the initialize/notifications/initialized handshake" + timeline (RC 2026-05-29 · final 2026-07-28 · course research 2026-09-06 · chapter 2026-10-11); session B transcript; `readOnlyHint` schema line; the two meanings of "authorization"; Invariant's rug-pull sentence.

> Where they differ. First, and biggest: the handshake is gone. The current spec, released July twenty-eighth, made MCP stateless. It removed initialize and the initialized notification, and added a method called server discover. The chapter was rewritten in October, after that release, but teaches the old version without calling it legacy. Claude described the old version too, but warned its knowledge might be out of date.
> So I tested it. I sent the new spec's exact discover probe to the chapter's server. It returned an error, which under the new rules marks it as legacy, so the client falls back to the old handshake, and the lookup still works. The chapter's strict readiness check is what makes that clean.
> Second, scope. The chapter covers tools only. It never names read-only-hint, the spec's own flag for the read versus write question the chapter argues about.
> Third, the word authorization. In the chapter it means a person's decision. In the spec it means OAuth for HTTP servers.
> Fourth, Claude named attacks the chapter doesn't, like the rug pull, where a server changes a tool's description after you approve it. Invariant Labs documented that in April twenty twenty-five.

## 7 · Verdict (≈40 s) — Siddi's words, verbatim (received 2026-12-13)

**ON SCREEN:** three lines — MOST ACCURATE / MOST USEFUL / TELL A CLASSMATE, with the text below.

> Most accurate: The official MCP specification, because it is the authoritative, up-to-date source and covers the complete protocol, including the latest changes.
> Most useful: Chapter 8, because its four-ledger approach (protocol, capability, permission, and evidence) provides a practical way to evaluate whether an MCP server deserves trust. It is especially useful for learning and security analysis, even though some of its technical information is outdated.
> Tell a classmate: Chapter 8 is a useful introduction to MCP trust and security, but be careful because its handshake explanation is outdated and the chapter is still marked as an unverified AI draft.

## 8 · Close (≈15 s)

**ON SCREEN:** SOURCES list + AI disclosure (from SOURCES.md).

> Sources and AI use are on screen and in the README. Claude helped me research, ran the demo, and drafted this script. I used ChatGPT to help evaluate the sources and prepare the video content. The voice is synthetic.
