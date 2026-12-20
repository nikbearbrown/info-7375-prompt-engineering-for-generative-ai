"""Storyboard for the Make-up Assignment 1 video: one card per narration line.

Rules this file follows (build.py check enforces them):
  * `say` strings, joined per part, equal SCRIPT.md's narration word for word.
  * Every quote goes through Q(source, text): the text must appear in the saved
    source file (markdown emphasis, HTML tags, and line breaks ignored).
  * Every transcript line comes from evidence/demo/*.jsonl via JL(), and every
    demo number from evidence/demo/summary.json; nothing is retyped.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "evidence" / "sources"
DEMO = ROOT / "evidence" / "demo"
AI = ROOT / "evidence" / "ai-prompts"


def _claude(name):
    return json.loads((AI / name).read_text(encoding="utf-8"))["result"]


def _commits():
    return "\n".join(c["commit"]["message"] for c in json.loads((SRC / "chapter08-commits.json").read_text(encoding="utf-8")))


SOURCES = {
    "ch8": lambda: (SRC / "08-mcp-from-scratch.md").read_text(encoding="utf-8"),
    "sidecar": lambda: (SRC / "08-mcp-from-scratch.md.verified.json").read_text(encoding="utf-8"),
    "commits": _commits,
    "main.py": lambda: (ROOT / "demo" / "course_server" / "main.py").read_text(encoding="utf-8"),
    "lifecycle-2025": lambda: (SRC / "2025-11-25_basic_lifecycle.md").read_text(encoding="utf-8"),
    "tools-2025": lambda: (SRC / "2025-11-25_server_tools.md").read_text(encoding="utf-8"),
    "schema-2025": lambda: (SRC / "2025-11-25_schema.md").read_text(encoding="utf-8"),
    "auth-2025": lambda: (SRC / "2025-11-25_basic_authorization.md").read_text(encoding="utf-8"),
    "changelog-2026": lambda: (SRC / "2026-07-28_changelog.md").read_text(encoding="utf-8"),
    "versioning-2026": lambda: (SRC / "2026-07-28_basic_versioning.md").read_text(encoding="utf-8"),
    "stdio-2026": lambda: (SRC / "2026-07-28_basic_transports_stdio.md").read_text(encoding="utf-8"),
    "discover-2026": lambda: (SRC / "2026-07-28_server_discover.md").read_text(encoding="utf-8"),
    "releases": lambda: (SRC / "mcp-spec-releases.json").read_text(encoding="utf-8"),
    "invariant": lambda: (SRC / "invariantlabs-mcp-security-notification.html").read_text(encoding="utf-8", errors="replace"),
    "prompt-A": lambda: (AI / "prompt-A.txt").read_text(encoding="utf-8"),
    "prompt-B": lambda: (AI / "prompt-B.txt").read_text(encoding="utf-8"),
    "claude-A": lambda: _claude("run-A.json"),
    "claude-B": lambda: _claude("run-B.json"),
}


def norm(text):
    text = html.unescape(re.sub(r"<[^>]+>", " ", text))
    text = re.sub(r"(?m)^\s*>\s?", "", text)          # markdown block-quote markers
    text = text.replace("**", "").replace("`", "").replace("*", "").replace("\\", "")
    return re.sub(r"\s+", " ", text).strip()


QUOTES = []   # (source, text) for every quote shown, checked by build.py


def Q(source, text):
    QUOTES.append((source, text))
    return text


def JL(name, seq):
    """One raw transcript line from evidence/demo/<name>.jsonl, with a direction marker."""
    for line in (DEMO / f"{name}.jsonl").read_text(encoding="utf-8").splitlines():
        e = json.loads(line)
        if e["seq"] == seq:
            if e["raw"] is None:
                return "   (" + e["note"].replace(" (TIMEOUT)", "") + ")"
            return ("-> " if e["dir"].startswith("client") else "<- ") + e["raw"]
    raise KeyError((name, seq))


SUMMARY = json.loads((DEMO / "summary.json").read_text(encoding="utf-8"))
MAIN_LINES = (ROOT / "demo" / "course_server" / "main.py").read_text(encoding="utf-8").splitlines()


def main_from(text, n=1):
    """n lines of the course server, verbatim, starting at the one containing `text`."""
    hits = [i for i, ln in enumerate(MAIN_LINES) if text in ln]
    assert len(hits) == 1, (text, hits)
    return MAIN_LINES[hits[0]:hits[0] + n], hits[0] + 1


def commit_date(text):
    """Date (YYYY-MM-DD) of the saved chapter commit whose message contains `text`."""
    for c in json.loads((SRC / "chapter08-commits.json").read_text(encoding="utf-8")):
        if text in c["commit"]["message"]:
            return c["commit"]["author"]["date"][:10]
    raise KeyError(text)


SERVER_FLAGS, FLAGS_AT = main_from("class Server:", 4)
UNKNOWN_TOOL, UNKNOWN_AT = main_from('failure(-32602, "Unknown tool")')


def _count(word):
    return len(re.findall(re.escape(word), SOURCES["ch8"]()))


TABLE = SUMMARY["table"]
MUT = SUMMARY["mutant"]
RUN_A_UTC = (AI / "run-A.started").read_text(encoding="utf-8").strip()

PARTS = {1: "TITLE", 2: "WHAT THE REPO SAYS", 3: "OUTSIDE SOURCES", 4: "DEMO",
         5: "WHERE THEY AGREE", 6: "WHERE THEY DIFFER", 7: "VERDICT", 8: "SOURCES + AI USE"}

CARDS = [
    # ---------------------------------------------------------------- 1 TITLE
    dict(part=1, say="Make-up Assignment 1, option 1. I'm Siddi Kommuri.",
         src="Canvas: Make-up Assignment 1 · Option 1",
         blocks=[("gap", 60), ("kicker", "MAKE-UP ASSIGNMENT 1 · OPTION 1"), ("gap", 18),
                 ("display", "SIDDI KOMMURI"), ("gap", 18),
                 ("p", "INFO 7375 Prompt Engineering for Generative AI · Fall 2026")]),
    dict(part=1, say="My topic is Chapter 8 of the course book, MCP from scratch. I compared it with the official MCP specification and a fresh Claude session, then ran the chapter's own server to check its claims.",
         src="github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/chapters",
         blocks=[("kicker", "TOPIC"), ("h1", "Chapter 8 — MCP from scratch"), ("gap", 30),
                 ("cols", [[("h2", "REPO"), ("p", "the chapter + its 72-line server")],
                           [("h2", "SPEC"), ("p", "modelcontextprotocol.io, two versions")],
                           [("h2", "CLAUDE"), ("p", "a fresh session, two fixed prompts")]]),
                 ("gap", 30), ("rule",), ("p", "+ a demo: the chapter's own server, run unmodified, checked line by line")]),

    # ---------------------------------------------------------------- 2 REPO
    dict(part=2, say="The chapter builds a tiny MCP server in seventy-two lines of Python. It keeps two flags, initialized and ready.",
         src=f"lessons/08-mcp-from-scratch/code/main.py (lines {FLAGS_AT}-{FLAGS_AT + 3} of {len(MAIN_LINES)})",
         blocks=[("kicker", f"THE SERVER · {len(MAIN_LINES)} LINES OF PYTHON"),
                 ("code", SERVER_FLAGS, {"hl": ["self.initialized = False", "self.ready = False"], "size": 44}),
                 ("gap", 24), ("p", Q("ch8", "Tool operations are rejected until ready."))]),
    dict(part=2, say="A client sends initialize, gets a reply, then sends an initialized notification. Only then will the server list or call tools.",
         src="chapters/08-mcp-from-scratch.md · §Initialization is a state transition",
         blocks=[("kicker", "THE ORDER (MCP 2025-11-25)"),
                 ("steps", ["initialize                   client -> server",
                            "result                       server -> client",
                            "notifications/initialized    client -> server  (no reply)",
                            "tools/list · tools/call      only now allowed"])]),
    dict(part=2, say="It separates two kinds of failure: a protocol error with a code, and a tool result marked is-error true.",
         src="evidence/demo/session-A-legacy.jsonl · seq 1-2, 11-12",
         blocks=[("kicker", "TWO KINDS OF FAILURE"),
                 ("h2", "Protocol error: the request was refused"),
                 ("code", [JL("session-A-legacy", 1), JL("session-A-legacy", 2)], {"hl": ['"code": -32000']}),
                 ("gap", 20),
                 ("h2", "Tool result: the tool ran, and found nothing"),
                 ("code", [JL("session-A-legacy", 11), JL("session-A-legacy", 12)], {"hl": ['"isError": true']})]),
    dict(part=2, say="The real lesson is the subtitle: a tool can introduce itself perfectly and still deserve no trust.",
         src="chapters/08-mcp-from-scratch.md · line 2",
         blocks=[("gap", 80), ("quote", Q("ch8", "A tool can introduce itself perfectly and still deserve no trust."), "Chapter 8, subtitle")]),
    dict(part=2, say="A clean handshake proves compatibility, not permission. So the chapter keeps four separate ledgers: protocol, capability, permission, and evidence.",
         src="chapters/08-mcp-from-scratch.md · §Four ledgers for one connection decision",
         blocks=[("kicker", "FOUR LEDGERS — NONE STANDS IN FOR ANOTHER"),
                 ("table", ["LEDGER", "THE QUESTION"],
                  [["Protocol", Q("ch8", "Is the exchange well formed and in order?")],
                   ["Capability", Q("ch8", "Does the code do what the listing says?")],
                   ["Permission", Q("ch8", "Does this task allow that capability?")],
                   ["Evidence", Q("ch8", "Does the returned content support the claim built on it?")]],
                  {"widths": [0.26, 0.74], "size": 38})]),
    dict(part=2, say="One more fact from the repo: the chapter is labeled an AI draft, marked verified false, still waiting for human review.",
         src="chapters/08-mcp-from-scratch.md.verified.json · commit 7614e9d (2026-10-11)",
         blocks=[("kicker", "THE REPO'S OWN LABEL"),
                 ("code", [Q("sidecar", '"phase": "draft",'), Q("sidecar", '"verified": false,')], {"hl": ['"verified": false'], "size": 44}),
                 ("gap", 30), ("h2", "Commit message, 2026-10-11:"),
                 ("quote", Q("commits", "AI draft for the author's Gate 3 review. The review sidecar stays verified:false."), "git log, chapters/08-mcp-from-scratch.md")]),

    # ---------------------------------------------------------------- 3 SOURCES
    dict(part=3, say="My outside sources: the MCP specification, both the November twenty twenty-five version the chapter cites and the current July twenty twenty-six version.",
         src="modelcontextprotocol.io/specification · saved copies in evidence/sources/",
         blocks=[("kicker", "OUTSIDE SOURCE 1 + 2 · THE SPEC"),
                 ("table", ["VERSION", "STATUS", "PAGES USED"],
                  [["2025-11-25", "cited by the chapter; now \"Legacy\"", "lifecycle · tools · schema · authorization"],
                   [("2026-07-28", "red"), "current (released 2026-07-28)", "changelog · versioning · server/discover · stdio"]],
                  {"widths": [0.2, 0.36, 0.44], "size": 34})]),
    dict(part=3, say="A fresh Claude Sonnet session with no tools and two fixed prompts, shown here word for word.",
         src=f"evidence/ai-prompts/ · claude-sonnet-5-5 · {RUN_A_UTC} · --tools \"\" --no-session-persistence",
         blocks=[("kicker", "OUTSIDE SOURCE 3 · AN AI TOOL"),
                 ("h2", "Prompt A"), ("mono", Q("prompt-A", SOURCES["prompt-A"]().strip()), {"size": 28}),
                 ("gap", 18),
                 ("h2", "Prompt B"), ("mono", Q("prompt-B", SOURCES["prompt-B"]().strip()), {"size": 28})]),
    dict(part=3, say="And Invariant Labs' April twenty twenty-five report on tool poisoning.",
         src="invariantlabs.ai/blog/mcp-security-notification (saved 2026-12-13)",
         blocks=[("kicker", "OUTSIDE SOURCE 4 · SECURITY RESEARCH"),
                 ("h1", Q("invariant", "MCP Security Notification: Tool Poisoning Attacks")),
                 ("p", Q("invariant", "Luca Beurer-Kellner") + " and " + Q("invariant", "Marc Fischer") + " · Invariant Labs · " + Q("invariant", "2025-04-01"))]),

    # ---------------------------------------------------------------- 4 DEMO
    dict(part=4, say="The demo. I ran the chapter's server unmodified. Its table and text make thirteen predictions. All thirteen held.",
         src=f"demo/run_demo.py -> evidence/demo/RESULTS.md · server sha256 {SUMMARY['meta']['server_sha256'][:12]}…",
         blocks=[("kicker", f"DEMO · {SUMMARY['table_matches']} CHAPTER PREDICTIONS HELD"),
                 ("table", ["#", "STATE", "MESSAGE", "CHAPTER PREDICTS", "OBSERVED"],
                  [[str(r["row"]), r["before"], r["message"], r["predicted"], r["observed"]] for r in TABLE],
                  {"widths": [0.05, 0.08, 0.27, 0.30, 0.30], "size": 22, "mono": True})]),
    dict(part=4, say="Asking for tools too early gets error minus thirty-two thousand. After the handshake, looking up office returns five-oh-five A Dana Hall.",
         src="evidence/demo/session-A-legacy.jsonl · one real stdio session · seq 1-10",
         blocks=[("kicker", "ONE REAL SESSION, BYTE FOR BYTE"),
                 ("code", [JL("session-A-legacy", i) for i in (1, 2, 3, 4, 5, 6, 9, 10)],
                  {"hl": ['"code": -32000', "505A Dana Hall"], "size": 22})]),
    dict(part=4, say="A missing key comes back as a normal result with is-error true, not a protocol error.",
         src="evidence/demo/session-A-legacy.jsonl · seq 11-12",
         blocks=[("kicker", "A MISS IS A RESULT, NOT AN ERROR"),
                 ("code", [JL("session-A-legacy", 11), JL("session-A-legacy", 12)], {"hl": ['"isError": true', "Record not found"], "size": 30})]),
    dict(part=4, say="The chapter also admits its six tests are too weak: a server that skips the notification still passes.",
         src="chapters/08-mcp-from-scratch.md · §The gate, wrong version 1",
         blocks=[("kicker", "THE CHAPTER'S OWN WARNING"),
                 ("quote", Q("ch8", "Applied to a copy of the reference, that change leaves all six of the lesson's tests passing"), "Chapter 8"),
                 ("gap", 24), ("h2", "The change (one line):"),
                 ("code", [re.sub(r"^\+\s+", "+ ", MUT["mutant_diff_line"].strip())], {"hl": ["self.ready = True"], "size": 30})]),
    dict(part=4, say="I built that broken server. All six tests passed. The one extra test the chapter suggests caught it.",
         src="evidence/demo/tests-*.txt · added test: initialize, then tools/list, no notification -> must be -32000",
         blocks=[("kicker", "RAN IT"),
                 ("table", ["SERVER", "6 LESSON TESTS", "+1 ADDED TEST"],
                  [["original", MUT["original"]["lesson_tests"]["summary"], MUT["original"]["added_test"]["summary"]],
                   [("broken copy", "red"), MUT["mutant"]["lesson_tests"]["summary"], (MUT["mutant"]["added_test"]["summary"], "red")]],
                  {"widths": [0.2, 0.4, 0.4], "size": 32, "mono": True})]),

    # ---------------------------------------------------------------- 5 AGREE
    dict(part=5, say="Where the sources agree. On the old start-up order, the chapter, the November spec, and Claude describe the same steps.",
         src="spec 2025-11-25 basic/lifecycle · evidence/ai-prompts/run-A.json",
         blocks=[("kicker", "AGREE 1 · THE START-UP ORDER (2025-11-25)"),
                 ("cols", [[("h2", "CHAPTER"), ("list", ["initialize", "notifications/initialized", "tools/list", "tools/call"], {"size": 34})],
                           [("h2", "SPEC"), ("p", Q("lifecycle-2025", "After successful initialization, the client MUST send an initialized notification to indicate it is ready to begin normal operations"))],
                           [("h2", "CLAUDE"), ("p", Q("claude-A", "The client sends this notification to say it is ready. Normal operation begins after it."))]])]),
    dict(part=5, say="On errors, the spec draws the same two layers and even uses the same code for an unknown tool.",
         src=f"spec 2025-11-25 server/tools · demo/course_server/main.py line {UNKNOWN_AT}",
         blocks=[("kicker", "AGREE 2 · TWO ERROR LAYERS"),
                 ("quote", Q("tools-2025", "Tools use two error reporting mechanisms"), "MCP spec 2025-11-25, Tools"),
                 ("gap", 20),
                 ("h2", "Unknown tool, spec example:"),
                 ("code", [Q("tools-2025", '"code": -32602,'), Q("tools-2025", '"message": "Unknown tool: invalid_tool_name"')], {"hl": ["-32602"], "size": 30}),
                 ("h2", "Unknown tool, the chapter's server:"),
                 ("code", [UNKNOWN_TOOL[0].strip()], {"hl": ["-32602"], "size": 30})]),
    dict(part=5, say="On trust, all three agree that a description is the server talking about itself.",
         src="chapter line 6 · run-B.json · spec 2026-07-28 server/discover",
         blocks=[("kicker", "AGREE 3 · SELF-DESCRIPTION IS NOT EVIDENCE"),
                 ("quote", Q("ch8", "a description is a sentence the server wrote about itself"), "Chapter 8"),
                 ("quote", Q("claude-B", "The tools/list description is a claim written by the server itself, so it's unverified."), "Claude, prompt B"),
                 ("quote", Q("discover-2026", "serverInfo is self-reported by the server and is not verified by the protocol."), "MCP spec 2026-07-28, server/discover")]),
    dict(part=5, say="The spec says annotations from untrusted servers must be treated as untrusted, and a human should be able to deny any tool call.",
         src="spec 2025-11-25 server/tools",
         blocks=[("kicker", "AGREE 3 · IN THE SPEC'S OWN WORDS"),
                 ("quote", Q("tools-2025", "clients MUST consider tool annotations to be untrusted unless they come from trusted servers."), "MCP spec 2025-11-25, Tools"),
                 ("quote", Q("tools-2025", "there SHOULD always be a human in the loop with the ability to deny tool invocations."), "MCP spec 2025-11-25, Tools")]),

    # ---------------------------------------------------------------- 6 DIFFER
    dict(part=6, say="Where they differ. First, and biggest: the handshake is gone.",
         src="spec 2026-07-28 changelog · major change 2",
         blocks=[("gap", 40), ("kicker", "DIFFER 1"), ("display", "THE HANDSHAKE IS GONE", "red"), ("gap", 24),
                 ("quote", Q("changelog-2026", "Make MCP stateless: remove the initialize/notifications/initialized handshake."), "MCP spec 2026-07-28, Key Changes")]),
    dict(part=6, say="The current spec, released July twenty-eighth, made MCP stateless. It removed initialize and the initialized notification, and added a method called server discover.",
         src="spec 2026-07-28 changelog · server/discover",
         blocks=[("kicker", "DIFFER 1 · WHAT REPLACED IT"),
                 ("quote", Q("changelog-2026", "Every request now carries its protocol version and client capabilities in _meta"), "Key Changes, item 2"),
                 ("quote", Q("changelog-2026", "Add server/discover: servers MUST implement this RPC to advertise their supported protocol versions, capabilities, and identity."), "Key Changes, item 3")]),
    dict(part=6, say="The chapter was rewritten in October, after that release, but teaches the old version without calling it legacy.",
         src="github.com/modelcontextprotocol/modelcontextprotocol/releases · chapter commit log · chapter line 70",
         blocks=[("kicker", "DIFFER 1 · THE TIMELINE"),
                 ("table", ["DATE", "EVENT"],
                  [[Q("releases", "2025-11-25T21:17:42Z")[:10], "MCP spec 2025-11-25 released (the version the chapter teaches)"],
                   [Q("releases", "2026-05-29T12:51:22Z")[:10], "2026-07-28 release candidate published"],
                   [(Q("releases", "2026-07-28T16:47:49Z")[:10], "red"), ("MCP spec 2026-07-28 released: no handshake", "red")],
                   [Q("ch8", "2026-09-06"), "course research checks the 2025-11-25 page"],
                   [(commit_date("rewrite chapter 08"), "red"), ("Chapter 8 rewritten — still teaches the handshake", "red")]],
                  {"widths": [0.22, 0.78], "size": 32}),
                 ("quote", Q("versioning-2026", "Legacy: protocol versions that establish a session with an initialize handshake (2025-11-25 and earlier)."), "MCP spec 2026-07-28, Versioning"),
                 ("p", f"Chapter 8 mentions of \"2026-07-28\": {_count('2026-07-28')} · of \"legacy\": {_count('egacy')}")]),
    dict(part=6, say="Claude described the old version too, but warned its knowledge might be out of date.",
         src=f"evidence/ai-prompts/run-A.json · claude-sonnet-5-5 · {RUN_A_UTC}",
         blocks=[("kicker", "DIFFER 1 · CLAUDE, PROMPT A"),
                 ("quote", Q("claude-A", "I'm describing the 2025-11-25 revision, the latest I know of. My knowledge may predate a newer revision, so check modelcontextprotocol.io if it matters."), "Claude (claude-sonnet-5-5), fresh session")]),
    dict(part=6, say="So I tested it. I sent the new spec's exact discover probe to the chapter's server.",
         src="evidence/demo/session-B-dual-era-probe.jsonl · seq 1 · request copied from the spec's server/discover page",
         blocks=[("kicker", "TESTED · A 2026 CLIENT MEETS THE CHAPTER'S SERVER"),
                 ("code", [JL("session-B-dual-era-probe", 1)], {"hl": ["server/discover", "2026-07-28"], "size": 30})]),
    dict(part=6, say="It returned an error, which under the new rules marks it as legacy, so the client falls back to the old handshake, and the lookup still works.",
         src="evidence/demo/session-B-dual-era-probe.jsonl · spec 2026-07-28 transports/stdio",
         blocks=[("kicker", "TESTED · THE SPEC'S FALLBACK RULE, APPLIED"),
                 ("code", [JL("session-B-dual-era-probe", 2), "   (" + SUMMARY["session_B_probe_verdict"] + ")",
                           JL("session-B-dual-era-probe", 8), JL("session-B-dual-era-probe", 9)],
                  {"hl": ['"code": -32000', "505A Dana Hall"], "size": 24}),
                 ("quote", Q("stdio-2026", "The server returns any other error, or does not respond within a reasonable timeout: the server is legacy. Fall back to the initialize handshake."), "MCP spec 2026-07-28, stdio")]),
    dict(part=6, say="The chapter's strict readiness check is what makes that clean.",
         src="spec 2026-07-28 transports/stdio · evidence/demo/session-C-modern-only.jsonl",
         blocks=[("kicker", "WHY IT'S CLEAN"),
                 ("quote", Q("stdio-2026", "some legacy servers do not validate that a request arrives after initialize and would process an era-ambiguous method (such as tools/call) under legacy semantics."), "MCP spec 2026-07-28, stdio"),
                 ("gap", 16), ("h2", "The chapter's server refuses instead (modern client, no handshake):"),
                 ("code", [JL("session-C-modern-only", 2)], {"hl": ['"code": -32000'], "size": 26})]),
    dict(part=6, say="Second, scope. The chapter covers tools only. It never names read-only-hint, the spec's own flag for the read versus write question the chapter argues about.",
         src="spec 2025-11-25 schema (ToolAnnotations) · counts from the saved chapter",
         blocks=[("kicker", "DIFFER 2 · SCOPE"),
                 ("code", [Q("schema-2025", "readOnlyHint?: boolean"), Q("schema-2025", "If true, the tool does not modify its environment.")], {"hl": ["readOnlyHint"], "size": 32}),
                 ("p", "Spec: " + Q("schema-2025", "all properties in ToolAnnotations are hints.")),
                 ("gap", 10),
                 ("table", ["WORD IN CHAPTER 8", "TIMES"],
                  [["readOnlyHint", str(_count("readOnlyHint"))], ["OAuth", str(_count("OAuth"))],
                   ["Streamable (HTTP transport)", str(_count("Streamable"))], ["resources/", str(_count("resources/"))]],
                  {"widths": [0.7, 0.3], "size": 30, "mono": True})]),
    dict(part=6, say="Third, the word authorization. In the chapter it means a person's decision. In the spec it means OAuth for HTTP servers.",
         src="chapter line 4 · spec 2025-11-25 basic/authorization",
         blocks=[("kicker", "DIFFER 3 · ONE WORD, TWO LAYERS"),
                 ("cols", [[("h2", "CHAPTER 8"), ("quote", Q("ch8", "Authorization answers whether a particular capability should run in this task."), "a decision by people and policy")],
                           [("h2", "MCP SPEC"), ("quote", Q("auth-2025", "This specification defines the authorization flow for HTTP-based transports."), "OAuth 2.1, HTTP only")]])]),
    dict(part=6, say="Fourth, Claude named attacks the chapter doesn't, like the rug pull, where a server changes a tool's description after you approve it.",
         src="evidence/ai-prompts/run-B.json",
         blocks=[("kicker", "DIFFER 4 · NAMED ATTACKS"),
                 ("quote", Q("claude-B", "Changes over time: Servers can alter tool definitions after approval (a \"rug pull\"), so re-review on updates."), "Claude, prompt B"),
                 ("p", f"Chapter 8 mentions of \"rug pull\": {_count('rug pull')} · of \"poisoning\": {_count('oisoning')}")]),
    dict(part=6, say="Invariant Labs documented that in April twenty twenty-five.",
         src="invariantlabs.ai/blog/mcp-security-notification · 2025-04-01",
         blocks=[("kicker", "DIFFER 4 · CHECKED AGAINST A NON-AI SOURCE"),
                 ("quote", Q("invariant", "Rug pull: a malicious server can change the tool description after the client has already approved it."), "Invariant Labs, 2025-04-01")]),

    # ---------------------------------------------------------------- 7 VERDICT (Siddi's words)
    dict(part=7, say="Most accurate: The official MCP specification, because it is the authoritative, up-to-date source and covers the complete protocol, including the latest changes.",
         src="Siddi Kommuri's verdict, verbatim (2026-12-13)",
         blocks=[("kicker", "MY VERDICT · MOST ACCURATE"), ("h1", "The official MCP specification"),
                 ("p", "because it is the authoritative, up-to-date source and covers the complete protocol, including the latest changes.")]),
    dict(part=7, say="Most useful: Chapter 8, because its four-ledger approach (protocol, capability, permission, and evidence) provides a practical way to evaluate whether an MCP server deserves trust. It is especially useful for learning and security analysis, even though some of its technical information is outdated.",
         src="Siddi Kommuri's verdict, verbatim (2026-12-13)",
         blocks=[("kicker", "MY VERDICT · MOST USEFUL"), ("h1", "Chapter 8"),
                 ("p", "because its four-ledger approach (protocol, capability, permission, and evidence) provides a practical way to evaluate whether an MCP server deserves trust. It is especially useful for learning and security analysis, even though some of its technical information is outdated.")]),
    dict(part=7, say="Tell a classmate: Chapter 8 is a useful introduction to MCP trust and security, but be careful because its handshake explanation is outdated and the chapter is still marked as an unverified AI draft.",
         src="Siddi Kommuri's verdict, verbatim (2026-12-13)",
         blocks=[("kicker", "MY VERDICT · TELL A CLASSMATE"),
                 ("h2", "Chapter 8 is a useful introduction to MCP trust and security,"),
                 ("display-sm", "but be careful because its handshake explanation is outdated and the chapter is still marked as an unverified AI draft.", "red")]),

    # ---------------------------------------------------------------- 8 CLOSE
    dict(part=8, say="Sources and AI use are on screen and in the README.",
         src="SOURCES.md · README.md",
         blocks=[("kicker", "SOURCES"),
                 ("list", ["Repo: nikbearbrown/info-7375-prompt-engineering-for-generative-ai — chapters/08-mcp-from-scratch.md, lessons/08-mcp-from-scratch/code/main.py",
                           "MCP spec 2025-11-25 — modelcontextprotocol.io/specification/2025-11-25 (lifecycle, tools, schema, authorization)",
                           "MCP spec 2026-07-28 — modelcontextprotocol.io/specification/2026-07-28 (changelog, versioning, server/discover, stdio)",
                           f"Claude claude-sonnet-5-5, fresh session, prompts A + B — {RUN_A_UTC}",
                           "Invariant Labs, MCP Security Notification: Tool Poisoning Attacks, 2025-04-01 — invariantlabs.ai/blog/mcp-security-notification"],
                  {"size": 28})]),
    dict(part=8, say="Claude helped me research, ran the demo, and drafted this script. I used ChatGPT to help evaluate the sources and prepare the video content. The voice is synthetic.",
         src="SOURCES.md · AI disclosure",
         blocks=[("kicker", "AI DISCLOSURE"),
                 ("table", ["TOOL", "WHAT IT DID"],
                  [["Claude Opus 5.5 (Claude Code)", "research, saved sources, wrote and ran the demo harness, drafted the script, built this video"],
                   ["Claude Sonnet 5.5", "an outside source: fresh session, two fixed prompts, quoted word for word"],
                   ["ChatGPT", "helped me evaluate the sources and prepare the video content"],
                   ["Kokoro TTS (am_onyx)", "the synthetic narration voice"],
                   [("Siddi Kommuri", "red"), "chose the option and chapter, reviewed the findings, comparisons, and demo results, supplied the verdict (part 7)"]],
                  {"widths": [0.32, 0.68], "size": 30})]),
]
