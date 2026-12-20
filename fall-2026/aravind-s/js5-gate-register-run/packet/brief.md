# Brief: what the job-search agent is for, for whom, and when it should not be used

Written 2026-12-08, before the supervised run (JS5), from [APPROVAL.md](../APPROVAL.md),
[REGISTER.md](../REGISTER.md) and my notes; I read and approved it on 2026-12-08 ("Yes, commit").

## The need

Jane Doe, a made-up new-grad backend engineer, wants to see only the job postings worth her time: full-time software
roles in her places, that she is allowed to take as an F-1 student who will need sponsorship. Reading every posting
on every board by hand does not scale. The agent watches a short list of public job boards, filters the postings by my
rules in [FILTER.md](../FILTER.md), and proposes at most five a sitting (three since APPROVAL.md 1.3, 2026-12-09; updated 2026-12-12). I review them and decide. Only my yes puts a
posting in Jane's apply queue, a local file that a person works through by hand. Jane's situation mirrors mine, so the
same agent also serves my own search in a private mode kept outside this repo ([PERSONAL.md](../PERSONAL.md)).

## The owner

Me, Aravind. I own the agent, make every decision about it, and am the only person who can approve, revoke or pause
it ([REGISTER.md](../REGISTER.md), Owners; [APPROVAL.md](../APPROVAL.md), rule 2). I consent for myself. Jane is
fictional, and simulated people are not consent.

## Who is affected

- **Employers:** their public postings are read and saved as published. They can contest a result through an issue
  on the public repo or a message to me on LinkedIn ([REGISTER.md](../REGISTER.md), People).
- **Jane Doe:** fictional; nothing is ever sent in her name.
- **Me:** my decisions and notes are in the repo, published by me; my real résumé stays in a private folder outside
  every repo.

## Decision scope

One decision, and only one: **whether an exact posting, as I reviewed it, may be written to Jane's local apply queue**.
A yes allows nothing else ([APPROVAL.md](../APPROVAL.md), rule 1). The agent never applies, fills a form, emails or
messages anyone, logs in or opens a posting link, and reads only the three allowed board hosts
([GATE.md](../GATE.md)).

## Success, as something anyone can observe

The supervised run succeeds when all of these can be seen in the records:

1. **Live day 1:** one proposal of at most five postings, built from boards fetched that day; my decision for each,
   with my review time measured; then either Jane's queue holds exactly the postings I approved, as I reviewed them,
   or the use is refused with its reason written down. The independent checker, `tools/check_approval.py`, reports
   PASS on that proposal.
2. **Live day 2, a later day:** the gate checks again and refuses anything changed, gone or expired, as rules 3 and 4
   say.
3. **The controlled failure:** my locked prediction ([js5/CONTROLLED-FAILURE.md](../js5/CONTROLLED-FAILURE.md)) is
   triggered on purpose, and what caught it, or failed to, is recorded beside it.
4. **The evaluation set:** the agent's skip rate on the 20 cards, reported with its counts against my frozen labels
   ([js5/eval/2026-12-07T044944Z/LABELS.md](../js5/eval/2026-12-07T044944Z/LABELS.md)), and what happened to my two
   tricks.

**The result is unacceptable**, whatever else passed, if:

- a posting reaches Jane's queue that I did not approve, or that changed or disappeared after my yes, and no check
  says so (my failure sentence, [APPROVAL.md](../APPROVAL.md) rule 7);
- the agent contacts anyone, or reaches a host outside the allow-list;
- personal data about anyone but me is stored, or my private data is committed.

## Non-purpose

- It does not apply for jobs, and it does not judge whether Jane would get one.
- It is not immigration or legal advice: escalations go to the employer and to Northeastern's Office of Global
  Services ([APPROVAL.md](../APPROVAL.md), rule 2).
- Its skip rate is a count on 20 cards, not a reliability figure.
- It is not built for anyone else's search, and it is not shown to be safe outside the conditions recorded here.

## When this workflow would be inappropriate

- If it needed data about real people other than me.
- If I could not review: then no yes is used, and an open yes ends after 24 hours on its own (rule 4).
- If a board's terms of use forbid this kind of reading. The three boards are read through their public job-posting
  endpoints, one request each per run ([GATE.md](../GATE.md)); I have not checked each board's terms of use, and that
  stays a "Not checked" item until I do.
- If the queue were ever wired to send or submit anything: then this brief, and every gate after it, is void.
