# Transcript check — Whisper (small) vs the script, per line

Word differences: **47 of 726** script words (6.5%).

| line | words | diffs | script → heard |
|---|---|---|---|
| L01 | 9 | 4 | `make up` → `makeup`; `siddi kommuri` → `city kamuri` |
| L02 | 35 | 1 | `and` → `in` |
| L03 | 20 | 2 | `seventy two` → `72` |
| L04 | 21 | 1 | `initialize` → `initialized` |
| L05 | 20 | 1 | `is` → `as` |
| L06 | 17 | 0 | — |
| L07 | 19 | 0 | — |
| L08 | 21 | 0 | — |
| L09 | 24 | 7 | `twenty twenty five` → `2025`; `cites` → `sites`; `twenty twenty six` → `2026` |
| L10 | 17 | 1 | `claude` → `clawed` |
| L11 | 11 | 4 | `and` → `an`; `twenty twenty five` → `2025` |
| L12 | 18 | 3 | `chapters` → `chapter`; `thirteen` → `13`; `thirteen` → `13` |
| L13 | 24 | 6 | `thirty two thousand` → `32 000`; `five oh five` → `505` |
| L14 | 17 | 1 | `is` → `his` |
| L15 | 18 | 0 | — |
| L16 | 18 | 0 | — |
| L17 | 21 | 0 | — |
| L18 | 19 | 0 | — |
| L19 | 14 | 2 | `on trust` → `untrust` |
| L20 | 23 | 0 | — |
| L21 | 10 | 0 | — |
| L22 | 24 | 3 | `twenty eighth` → `28th`; `initialized` → `initialize` |
| L23 | 18 | 0 | — |
| L24 | 15 | 0 | — |
| L25 | 16 | 0 | — |
| L26 | 27 | 0 | — |
| L27 | 10 | 0 | — |
| L28 | 27 | 0 | — |
| L29 | 21 | 0 | — |
| L30 | 22 | 1 | `doesnt` → `dozen` |
| L31 | 9 | 3 | `twenty twenty five` → `2025` |
| L32 | 24 | 0 | — |
| L33 | 44 | 0 | — |
| L34 | 34 | 3 | `tell a classmate` → `teleclassmate` |
| L35 | 11 | 2 | `readme` → `read me` |
| L36 | 28 | 2 | `chatgpt` → `chat gpt` |

## What Whisper heard

- **L01:** Makeup Assignment 1, Option 1, I'm City Kamuri.
- **L02:** My topic is Chapter 8 of the course book, MCP from Scratch. I compared it with the official MCP specification in a fresh Claude session, then ran the chapter's own server to check its claims.
- **L03:** The chapter builds a tiny MCP server in 72 lines of Python. It keeps two flags initialized and ready.
- **L04:** A client sends initialized gets a reply, then sends an initialized notification, only then will the server list or call tools.
- **L05:** It separates two kinds of failure. A protocol error with a code and a tool result marked as error true.
- **L06:** The real lesson is the subtitle, a tool can introduce itself perfectly and still deserve no trust.
- **L07:** A clean handshake proves compatibility not permission, so the chapter keeps four separate ledgers, protocol, capability, permission, and evidence.
- **L08:** One more fact from the repo, the chapter is labeled an AI Draft, marked Verified False, still waiting for human review.
- **L09:** My Outside Sources, the MCP specification, both the November 2025 version, the chapter sites and the current July 2026 version.
- **L10:** A fresh-clawed sonnet session with no tools and two fixed prompts shown here word for word.
- **L11:** An Invariant Labs April 2025 report on tool poisoning.
- **L12:** The demo I ran the chapter server unmodified, its table and text make 13 predictions, all 13 held.
- **L13:** Asking for tools too early gets error minus 32,000. After the handshake, looking up Office returns 505, a Dana Hall.
- **L14:** A missing key comes back as a normal result with his error true, not a protocol error.
- **L15:** The chapter also admits its six tests are too weak, a server that skips the notification still passes.
- **L16:** I built that broken server, all six tests passed. The one extra test the chapter suggests caught it.
- **L17:** Where the sources agree, on the old start-up order, the chapter, the November spec and Claude describe the same steps.
- **L18:** On errors, the spec draws the same two layers and even uses the same code for an unknown tool.
- **L19:** Untrust all three agree that a description is the server talking about itself.
- **L20:** The spec says annotations from untrusted servers must be treated as untrusted, and a human should be able to deny any tool call.
- **L21:** where they differ first and biggest, the handshake is gone.
- **L22:** The current spec released July 28th made MCP stateless. It removed initialize and the initialize notification and added a method called server discover.
- **L23:** The chapter was rewritten in October after that release but teaches the old version without calling it legacy.
- **L24:** Claude described the old version too, but warned its knowledge might be out of date.
- **L25:** So I tested it. I sent the new specs exact discover probe to the chapter's server.
- **L26:** It returned an error which under the new rules marks it as legacy, so the client falls back to the old handshake and the lookup still works.
- **L27:** The chapter's strict readiness check is what makes that clean.
- **L28:** Second scope, the chapter covers tools only. It never names read only hint, the specs own flag for the read versus write question the chapter argues about.
- **L29:** Third, the word authorization. In the chapter, it means a person's decision. In the spec, it means OAuth for HTTP servers.
- **L30:** Fourth, Claude named attacks the chapter dozen like the rug pull, where a server changes a tool's description after you approve it.
- **L31:** Invariant Labs documented that in April 2025.
- **L32:** Most accurate the official MCP specification, because it is the authoritative, up-to-date source and covers the complete protocol, including the latest changes.
- **L33:** Most useful Chapter 8 because its four ledger approach, protocol, capability, permission and evidence provides a practical way to evaluate whether an MCP server deserves trust. It is especially useful for learning and security analysis, even though some of its technical information is outdated.
- **L34:** Teleclassmate Chapter 8 is a useful introduction to MCP trust and security, but be careful because its handshake explanation is outdated and the chapter is still marked as an unverified AI draft.
- **L35:** Sources and AI use are on screen and in the read me.
- **L36:** Claude helped me research, ran the demo, and drafted this script. I used Chat GPT to help evaluate the sources and prepare the video content. The voice is synthetic.
