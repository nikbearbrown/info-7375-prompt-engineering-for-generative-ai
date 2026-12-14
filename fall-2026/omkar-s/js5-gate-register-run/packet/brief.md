# 1. Brief

*Packet document 1 of 10. Next: [data-boundary](data-boundary.md "says: Data boundary"). Written by Claude Code on 2026-12-12 from the JS1–JS5 record. Passages marked **[Omkar]** are his.*

## The need, and whose it is

A student looking for a first software job (2–3 years' experience, Boston) cannot read 900+ postings a day across seven companies' boards (8 boards: Webflow has an Ashby board and an old Greenhouse one).

**The workflow:**
1. It watches those boards.
2. It drops what does not fit.
3. It checks what it claims about the rest.
4. It **proposes** a short reading list.

A person reads the list and decides. Nothing is applied for, sent or posted.

| | |
|---|---|
| **Owner** | Omkar Salian. He owns the folder, the configuration and the only approval ([REGISTER.md §2](../REGISTER.md#2-owners "says: Omkar Salian, only")) |
| **Who it runs for in this course** | the fictional persona Aarav Patel. A fictional person cannot consent, and none is claimed ([REGISTER.md §4](../REGISTER.md#4-people "says: not a person, so no consent exists or is claimed")) |
| **Who it would run for in real use** | Omkar himself. That swap means reading his real résumé, which is a sensitive-data decision the agent cannot make ([REGISTER.md §5](../REGISTER.md#5-deferral-where-the-responsible-output-is-stop-and-ask-a-person "says: needs a sensitive-data review first")) |
| **Who is affected** | the seven employers whose public postings are copied and reported on, and people named inside those postings (not scanned for) |
| **Who can authorize** | Omkar, for the reading list. Nobody, for applying or contacting: there is no such capability |

## Scope, carried from JS1 to JS5

- **JS1** fixed the refusals that still hold ([JS1 CONTRACT, Refuses](../../js1-contract-and-watch/CONTRACT.md#refuses "says: It never applies, emails, messages anyone, or logs in anywhere.")).
- **JS3** fixed the filter: US location, no senior titles, at most 3 years asked ([JS3 FILTER §1a](../../js3-filter-tool-score/FILTER.md#1a-gates-passfail "says: Reject if the smallest stated minimum is more than 3 years")).
- **JS4** added the plan, the claim checks and the memory.
- **JS5** adds the gate ([APPROVAL.md](../APPROVAL.md "says: The only effect a yes unlocks")).

## Non-purpose

It does not:
- apply, email, message, log in or post;
- rank or judge real people;
- read Omkar's real résumé;
- decide whether a job is *right* for anyone;
- say anything about the world beyond what an employer's endpoint answered at a recorded time.

## Success, as an observable state

1. A proposal file exists with at most 8 items (the attention budget), built from one dated run's records, with a fingerprint.
2. At release time, every item was rechecked: a Greenhouse or Lever item against the employer's per-posting endpoint (live, and the same title, location and text hash; pay and other structured fields are not in the hash), an Ashby item by membership in a fresh board list and the same content hash taken from that list (no per-posting endpoint, so the check uses the same source that made the claim). *(Narrowed by Claude Code 2026-12-13 to match A7's real scope; the earlier wording, "live, with unchanged content", was stronger than the gate.)*
3. `approvals/decisions.jsonl` holds Omkar's `approve`, typed at his terminal, on that exact fingerprint, before expiry.
4. Only then does `approved/<date>-<fp16>.md` exist. Nothing else left the folder.

**Unacceptable:**
- an item on the released list that was gone or changed at release;
- a release without Omkar's decision on that fingerprint;
- any request off the allow-list;
- anything sent anywhere.

Where this state is shown: [evidence](evidence.md "says: How each kind of evidence was produced"), [artifact](artifact.md "says: The usable output").

## Decision scope

This packet supports one decision: **would Omkar rely on this agent for his own search tomorrow?** The answer is in [transfer-reflection](transfer-reflection.md "says: Ship, narrow, defer or stop"). It is not a decision about any other person or use.
