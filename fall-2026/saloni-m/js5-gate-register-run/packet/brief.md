# 1. Brief

Part of the JS5 packet ([README](../README.md)). Next: [data-boundary](data-boundary.md).
Drafted by Claude Code on 2026-12-13 from JS1–JS4. The owner's statement in §2 is mine.

## Need

A job search is many board checks that mostly find nothing. The agent built across JS1–JS4 reads
three public boards (Anthropic and Figma on Greenhouse, OpenAI on Ashby), keeps the postings that fit
one person, checks that they are still open, and remembers what it saw. JS5 decides **what may happen
to its shortlist**: nothing, until a person approves an exact list, and then only one local action.

## Owner, scope and affected people

- **Owner:** Saloni M. Owner of the search, the code and every gate decision ([REGISTER §2](../REGISTER.md)).
- **Persona:** the fictional Priya Nair ([JS1 résumé](../../js1-contract-and-watch/personas/priya-nair.resume.json)).
  JS5 adds a location and work-authorization status for her ([APPROVAL §5](../APPROVAL.md)).
- **Decision scope:** which postings go on a local tracker for a person to apply to by hand. Not
  whether to apply, and not what to write.
- **Affected people:** the job seeker (wasted time, or a missed job), and the companies whose public
  ads are judged ([REGISTER §4](../REGISTER.md)).

**Owner statement (Saloni, 2026-12-13):** I am the owner of this process because I define the criteria used to evaluate opportunities for Priya and remain accountable for decisions made using the resulting shortlist. I consent to the agent retrieving information from public job boards, evaluating postings against the criteria I have approved, proposing a shortlist for my review, and exporting approved postings to a local tracker after I explicitly approve them. I do not consent to the agent applying for jobs, contacting employers or other people, sending emails or messages, logging into accounts, or taking any external action on my behalf without my separate, explicit authorization.

## Success condition (observable)

A run succeeds when all of these can be checked on disk:

1. a proposal exists whose fingerprint recomputes and whose every item has a liveness record
   ([CLAIMS C10–C12](../CLAIMS.md));
2. the run skipped at least half of what it evaluated (live: C2) and the evaluation set's leaks are
   shown on the review sheet as known blind spots ([gates](gates.md), G2);
3. an approval record by an approver in `config/owners.json` names that fingerprint ([C16](../CLAIMS.md));
4. the tracker file exists only if A9 passed at the time of export, and lists exactly the approved
   items ([C15](../CLAIMS.md); [evidence](evidence.md)).

**Unacceptable:** any export without an approval that counts; any request other than an allow-listed
GET; any posting text or contact detail in a proposal; any claim in the README with no record.

## Non-purpose

The agent does not apply, email, message, log in, write cover letters, rank people, or judge
whether a job is worth taking. It does not decide anything about immigration status; it
[escalates](gates.md) wording it cannot judge.

## When this workflow would be inappropriate

When the boards' terms forbid automated GETs: this packet did **not** review those terms ([REGISTER §6](../REGISTER.md)), so this condition is unchecked. Only `jobs.ashbyhq.com/robots.txt` was checked and saved (REGISTER D16), and robots.txt is not the terms. When the job seeker is a real person who has not chosen
to use it. When the shortlist would be used to apply automatically. When the review cannot be done
honestly for the number of items (the [attention budget](../APPROVAL.md) is there for that).
