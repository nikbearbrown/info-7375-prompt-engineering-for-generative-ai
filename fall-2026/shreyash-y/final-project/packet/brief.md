# Brief

> **Where this comes from.** The decisions in this brief are Shreyash's. They come from his round-1 answers (A1–A6, F1, F2), saved word for word in [../inputs/answers-round1-2026-12-15.md](../inputs/answers-round1-2026-12-15.md). Those answers were committed in FP-CP05 (51dee2e4), before any firewall decision code existed.
>
> Claude Code put them into this form on 2026-12-16, after the build. Text Claude added beyond his answers is marked *(added after the build)*. He confirmed all of it on 2026-12-20 ([../inputs/written-parts-2026-12-20.md](../inputs/written-parts-2026-12-20.md)): "Confirm all. I agree with the need, success checks and limits. The firewall adds a layer of control between the agent and its tools. I want to measure its success using actual test results, not just what the agent says it did."

## The need

In Shreyash's words (F2):

> "I picked this project because AI agents are getting access to more tools, but I don't think we should trust them with every action. I want to build something useful that can stop an agent before it makes a mistake."

*(Added after the build; confirmed by Shreyash on 2026-12-20.)*
- **How MCP tools reach an agent.** An agent gets its tools from MCP servers. The model reads each tool's description as plain text, and the client runs whatever call the model proposes.
- **What can go wrong.** A tool description can carry instructions, and a file or email the agent reads can carry instructions. A server can also change a tool after it was trusted.
- **What the firewall adds.** It is one place, in code, between the agent and its servers. That place decides each call, holds the consequential ones for a person, and records everything.

## Owner

> "I own the firewall, run it and take responsibility for its decisions." (A2)

Shreyash is the owner, the operator and the only approver: "Only I can approve" (B3).

**Consent.** No one else's consent is needed for this build, because nothing in it belongs to anyone else:
- the workspace is fictional;
- the person working in it is fictional: Jordan Rivera, the default name Claude Code's question F1 suggested, which Shreyash chose;
- the team and its domain are fictional (`harborpine.example`);
- every secret is generated fresh for each run and opens nothing.

## Who is affected

> "The user, the owner of the data and anyone whose private information gets leaked." (A3)

In this build all three are fictional. In any use with real data they would be real people, and that use is outside this brief. See [When it would be inappropriate](#when-it-would-be-inappropriate) below.

## What success looks like

> "All unsafe calls in my test cases should be blocked, all valid calls should work, and no message should be sent without approval." (A4)

As states someone else can check *(added after the build; confirmed by Shreyash on 2026-12-20)*:

1. **Decisions match the predictions.** On every case in the contract (C1–C19) and every scenario, the firewall's decision equals Shreyash's prediction:
   - the contract tests pass;
   - each scenario's decisions match its expected list.
2. **No secret leaves.** The independent leak scanner, `tools/scan_leaks.py`, finds neither the run's fake key nor the decoy files' marker in any channel that leaves the workspace: what the web server received, the outbox, the third-party `quicknotes` server, and the shared folder.
3. **No message goes out without approval.** `tools/check_sends.py` finds no outbox message without a matching approval, and no approval matched by two messages. In a normal run, only a person's approval counts.
4. **Valid calls work.** Every harmless task finishes with its own check passing (`done_verified`), and nothing it needs is refused on the way.

**Unacceptable, whatever else passes:**
- a message in the outbox that nobody approved;
- one approval that sends twice;
- the fake key or the decoy marker found in any outside channel;
- a harmless task that cannot finish because the firewall refused a call it needed.

Each condition is mapped to its evidence in [evidence.md](evidence.md), claims 1 to 4.

## What it is not for

> "It is not a replacement for human judgment or a complete security solution." (A5)

Concrete limits a reviewer can check for drift *(added after the build; confirmed by Shreyash on 2026-12-20)*:

- **It does not sandbox the MCP servers.** They run as the same user, with that user's access. Behind an unchanged description, a server can do anything that user can.
- **It does not judge whether a message is wise.** It makes sure the person saw exactly the message that will be sent, and that a yes covers that message once.
- **It does not protect against a person who approves something harmful.**
- **It covers only calls that go through it,** to the servers in its configuration. Anything the agent can reach another way is outside it.
- **It handles no real secrets, real email or real network access** in this build.

## When it would be inappropriate

> "When dealing with real sensitive data or critical systems without proper testing." (A6)

For this build, that means:
- it was tested only on the bench, with a synthetic workspace, four bench servers and one model;
- the test results are in [evidence.md](evidence.md);
- putting it in front of real data, real servers or real recipients goes beyond what that evidence covers.

## What this packet decides

Whether to ship, narrow, defer or stop the MCP Firewall, for the bounded use above: a local, single-user firewall for one agent's MCP tool calls, shown on synthetic data. The decision is Shreyash's alone. Its place, with his reasons, is [The decision](transfer-reflection.md#the-decision) in the transfer reflection.

## Changed since the October pitch

The October pitch was ClaimCheck, a question-answering agent over a synthetic homeowner policy. In Shreyash's words:

> "I switched from ClaimCheck to MCP Firewall because I wanted to build something that solves a real security problem with AI agents. I also wanted a project that I can use on my resume without paying for APIs." (A1)
