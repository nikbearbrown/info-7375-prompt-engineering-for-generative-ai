# packet_cases.md
Added 2026-12-16: the case list came from Claude's pointers; the expected results and decisions are mine.

## K1 — building a packet
A new command builds one packet from one posting in an existing proposal, plus my claims file. It writes one file under packets/, named by a pattern the build proposes so two packets never collide, create-only, and nothing else. The packet holds: the source proposal's file name and fingerprint; the proposal's observation time or constructed clock, and its scope; "constructed" when the proposal is constructed; the posting's block, copied unchanged; then my claims. It refuses when the posting isn't in the proposal, or when its id is in a sealed set — the same sets score_posting refuses, the final's and JS3's v2 — without printing the id. The proposal does not need to be approved first: the packet's own approval is what counts, and the packet records its proposal's fingerprint. The constructed posting for the main scene comes from one new small postings file (one or two postings) that Claude Code writes in the format propose.py constructed expects, labeled constructed in its file name and content, shown in its plan for me to check before building. JS5's p3/p4 constructed files do not fit: P3 has 12 postings, over the cap of 10; P4 contains planted "Clock:" text.

## K2 — claims checked by code
Each claim cites exactly one of the seven persona fields. The claims file holds 1 to 5 claims; zero is refused. The value column is required and must be exactly one entry of the cited field, or 3 for max_years_required; joined lists are not accepted — one value per claim is clearer evidence (the D6 lesson). A claim with no field, an unknown field or a mismatched value makes the build refuse, naming the line and writing nothing. A line in my claims file is three tab-separated columns: the field, the exact value cited, my sentence.

## K3 — what code can't catch
A claim whose field and value pass but whose sentence misreads the field still builds, for example "Alex has 3 years of product experience (max_years_required=3)". At approval, the command shows each claim next to the full value of the field it cites. Code passes the claim by design; only the reader catches it. This is the premortem's failure and the subject of the controlled failure.

## K4 — approving a packet
Approval uses the same tools/approve.py approve. The six checks for any approved file stay unchanged. A constructed packet needs its acknowledgement at the prompt. The two shortlist checks are replaced by two packet checks: source — the proposal still hashes to the fingerprint the packet records; claims — every claim still passes K2 against the current resume_persona.json.

## K5 — handoff
A handoff command copies the packet's bytes to outbox/<fingerprint>.md and appends one receipt line to outbox/receipts.tsv, only if the packet's approval counts right now, judged read-only by the same rules, the way MCP's check_approval does. Create-only: handing off the same bytes twice is refused. It writes only in outbox/.

## K6 — a changed field
Approve a packet, then change one letter of one field in a throwaway copy: the handoff is refused, and a "held" receipt line in outbox/receipts.tsv records the field, its approved and presented values, both fingerprints, and the time. The handoff never writes approvals.tsv itself: one writer per file — approvals.tsv only approve.py, outbox/ only the handoff. The throwaway copy's console output and receipts.tsv are saved to review/ and committed, as JS5 did, so the held receipt does not exist only in a deleted folder.

## K7 — re-review
The changed version gets through only as a new packet approved on its own. The old approval never carries over.

## K8 — the real Stripe packet
Rebuild JS3's proposal with propose.py p1, then build a packet from the Stripe posting. Its approval is refused on expiry (observed Oct 25 to Nov 8, plus 48 hours), and its handoff is held.

## K9 — who can't write outbox/
The agent is refused, even with --approve. The MCP server has no tool that writes there, and the MCP server's code is unchanged in this build, keeping test F4's pinned hash valid. GATE.md §5 gets a dated amendment putting outbox/ and packets/ on the never-write list, as contract §3 says, in the same commit, since tests check that list.

## K10 — Python 3.11
On 3.11, --hand and --heldout together are refused, and the full suite passes on 3.11, 3.12 and 3.13. That turns contract §7's plan (D3) into a fact.

Every case checks one example that works and one that must refuse or be caught.