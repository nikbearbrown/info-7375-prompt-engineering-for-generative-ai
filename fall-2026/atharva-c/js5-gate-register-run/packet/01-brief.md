# 01 · Brief

**What it is.** A read-only agent that watches three public job boards (Affirm and Robinhood on Greenhouse, Wealthfront on Lever) for a fictional new-grad software engineer, Sam Rivera ([persona](../examples/persona.example.json) <!-- says: "Fictional persona" -->). It proposes a shortlist that a person reviews. It never applies.

**How it got here.** JS1 set the contract: what goes in, what comes out, what it refuses ([JS1 CONTRACT, Refuses](../../js1-contract-and-watch/CONTRACT.md#refuses) <!-- says: "The agent never emails anyone." -->). JS2 put the loop, the budgets and the permission policy into code ([JS2 GATE, Permission Policy](../../js2-loop-tools-diff/GATE.md#permission-policy) <!-- says: "Allowed HTTP methods:" -->). JS3 wrote the relevance filter ([FILTER.md](../../js3-filter-tool-score/FILTER.md)). JS4 added a committed plan, claims checked against raw data, and versioned memory ([JS4 README](../../js4-plan-evidence-memory/README.md) <!-- says: "verifies every claim it uses against the raw source data" -->).

**What JS5 adds.** A shortlist is a proposal. JS5 adds the human gate ([APPROVAL.md](../APPROVAL.md)), the rules about data and people ([REGISTER.md](../REGISTER.md)), and one supervised live run with a failure triggered on purpose ([CONTROLLED_FAILURE.md](../CONTROLLED_FAILURE.md)).

**Who it is for.** Me, deciding whether I would rely on it for my own search ([10 · Transfer reflection](10-transfer-reflection.md)). Sam is a stand-in. Nothing here uses my real résumé.

**Done means.** A batch I approved, bound to a fingerprint I can recompute, from a run whose every claim was re-checked against the raw responses, or an honest record of why not.
