# brief

Pavithra Prasad · INFO 7375 · JS5 · packet written 2026-12-13

What the agent is: a watch on four public job boards (Pinterest and Figma on Greenhouse, Spotify on Lever, Ramp on Ashby) that decides which new postings are worth the time of Rohan Mehta, a fictional candidate ([data/rohan-mehta.resume.json](../data/rohan-mehta.resume.json)), and says why. It started as the contract in [Job-Search Agent 1](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/f7b22a6/fall-2026/pavithra-p/js1-contract-and-watch/CONTRACT.md) and grew one layer per assignment.

What JS5 adds: the agent's shortlist is now a proposal. Nothing reaches Rohan's file unless a decision entered at my terminal said yes to that exact shortlist, by its fingerprint, before its expiry, and an independent live check at release finds each approved posting still listed with the same title and location ([APPROVAL.md](../APPROVAL.md)).

Limits the audit found, kept in view ([audit-note](audit-note.md)): nothing proves a person typed a decision; the expiry trusts the time in the raw file names; the scope hashes were not recomputed at release until a recheck was added after the audit (PLAN.md A6), and only L2's release has used it, with nothing changed; and for Ramp (Ashby) "open" only means "still in the board list". Found later, by a ChatGPT grading pass and repeated in memory with PLANTED inputs ([two-gaps-planted](../evidence/js5/two-gaps-planted.md)): a decision line edited by hand from refuse to approve passes the gate, and on Ashby and Lever a change from US to Canada with the same cities was not caught. The country gap, a missing scope hash, and a pause, revoke, expiry or file change during the live check are fixed in code after L2 (PLAN.md A8), shown by offline tests only; L1 and L2 ran without them. The edited-record gap is not fixed.

Scope: the four boards on the allow-list in config/hosts.json, public endpoints only, one candidate, one local output file per released batch under out/.

Never: the agent never applies, emails, messages or logs in, and nothing it writes is sent anywhere ([REGISTER.md](../REGISTER.md) section 5).

The question this packet answers: would I rely on this agent for my own search tomorrow? My answer is in [transfer-reflection](transfer-reflection.md).
