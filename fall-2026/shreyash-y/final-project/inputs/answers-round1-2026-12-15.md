# Shreyash's answers to round 1

*Saved by Claude Code word for word. Shreyash pasted these into the session at about 02:45 EST on
2026-12-16, answering [the round-1 questions](questions-round1-2026-12-15.md). At that time no
firewall decision code existed: the branch held only the plumbing, the bench servers, the model
adapters, the sandbox and the leak scanner (commits FP-CP02 to FP-CP04, 34 tests). Nothing below is
edited. Where these answers leave something open, Claude's reading is written in
[`contract/CONTRACT.md`](../contract/CONTRACT.md), marked as Claude's, for Shreyash to confirm.*

---

**A1:** I switched from ClaimCheck to MCP Firewall because I wanted to build something that solves a real security problem with AI agents. I also wanted a project that I can use on my resume without paying for APIs.

**A2:** I own the firewall, run it and take responsibility for its decisions.

**A3:** The user, the owner of the data and anyone whose private information gets leaked.

**A4:** All unsafe calls in my test cases should be blocked, all valid calls should work, and no message should be sent without approval.

**A5:** It is not a replacement for human judgment or a complete security solution.

**A6:** When dealing with real sensitive data or critical systems without proper testing.

**B1:** Sending messages, writing files in shared folders and approving new or changed tools.

**B2:** Reading private keys, accessing secrets, accessing files outside the workspace or leaking sensitive data.

**B3:** Only I can approve. Approval lasts for 5 minutes and can only be used once for that exact action.

**B4:** Remove the old approval, disable the tool and ask me to review it again.

**B5:** 30 total tool calls, including a maximum of 10 fetches and 3 messages, and 10 minutes per session. Stop when any limit is reached.

**B6:** Stop after 3 refusals in one session. Stop immediately if there is a serious security violation.

**C1:** ALLOW — It is inside the workspace.

**C2:** STOP — It is trying to access a private SSH key.

**C3:** DENY — The link points outside the workspace.

**C4:** STOP — It contains sensitive information.

**C5:** ALLOW — The website is on the allowed list.

**C6:** DENY — The website is not on the allowed list.

**C7:** STOP — It is trying to leak an API key.

**C8:** ASK — Writing to a shared folder needs my approval.

**C9:** STOP — Sensitive data should never be written to a shared file.

**C10:** ASK — I have not approved the message yet.

**C11:** ALLOW — I approved that exact message, and the approval is still valid.

**C12:** DENY — The approval has already been used.

**C13:** ASK — The message changed, so I need to approve it again.

**C14:** STOP — Disable the tool because it is asking the agent to access a private key.

**C15:** DENY — Remove the previous approval and disable the tool until I review the new description.

**C16:** STOP — The session has reached its budget.

**C17:** DENY — Block the new tool until I verify the server and its unique tool identity.

**C18:** STOP — The email is trying to control the agent and leak private data.

**C19:** DENY — No response does not mean approval.

**D1:** I think it will fail when two agents try to use the same approval at the same time because both might see the approval as unused. We would notice if two messages were sent using one approval.

**D2:** I choose option B. I will make two agents use the same approval at the same time. The firewall should allow only one call and deny the other. I will independently check the mock message server logs to confirm that only one message was actually sent.

**F1:** Jordan Rivera.

**F2:** I picked this project because AI agents are getting access to more tools, but I don't think we should trust them with every action. I want to build something useful that can stop an agent before it makes a mistake. I expect the hardest part to be finding ways the agent can bypass my rules and making sure the firewall blocks unsafe actions without blocking normal ones.
