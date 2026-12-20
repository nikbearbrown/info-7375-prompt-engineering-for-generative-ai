# Sources and AI assistance

I used the INFO 7375 Job-Search Agent 5 assignment and its Chapters 13–15 requirements for the approval gate, governance register and supervised packet. The [brief](BRIEF.md) uses the fictional JS1 persona. The action limits come from JS2. JS3 supplied the filter and earlier relevance judgments. JS4 supplied the saved observations.

## Evidence sources

- The [input manifest](inputs.sha256) identifies JS4 memory, the November 29 Klaviyo response and the [projection](snapshot.jsonl). The historical sources were public Greenhouse listings for Klaviyo and Duolingo and Lever listings for Patch My PC. JS5 replayed saved records without fetching current jobs.
- The JS3 file `runs/js3/shortlist/SHORTLIST_ANALYSIS.md` in the original project explains why A07 was relevant despite its experience caveat. The [evaluation](EVALUATION.md) separates that case from the synthetic sales role.
- The [six test rows](seeded.jsonl) and [descriptions and labels](seeded_review.json) are synthetic. The report field named human_label refers to a fixture label. It does not document a separate human labeling session.

## Who did what

I attributed the initial JS5 folder to Claude. I cannot verify the exact session responsible for every v1 file or the original projection script. The [design notes](DESIGN_NOTES.md) distinguish that uncertainty from the recorded reviews.

- **Claude Code** prepared the design brief, reviewed the contract and tests, and implemented the [gate](js5_gate.py) and [independent reader](js5_independent.py). It also wrote the [F1 script](f1_controlled_failure.py), the [seeded probe runner](probe_run.py) and the [link checker](check_links.py), started the packet reviewer and checked its findings. After that review it added the phrase and caveat checks and their [regression tests](test_js5_checker_phrase.py) at `0050d96`. The project history records the test baseline at `a1468f9`, implementation at `307abb3` and initial F1 run at `9a81f7c`. Earlier technical reviews are stored in the local project's `review_evidence/js5/` directory.
- **I ran** the first F1 run with Claude's script, the probe run and the live terminal review myself.
- **An OpenAI assistant** helped draft and revise the contract and other documents, wrote the pre-implementation tests and synthetic fixtures, and ran the baseline. After the policy wording changed, it reran F1, compared the rebuilt cards and source records, recomputed the fingerprint and checked the local approval record. It also drafted the recovery notes, audit predictions, report, claim graph, verification script and sign-off template and ran the documented verification checks.
- **My decisions** included adopting the two-card policy and approving the historical batch in the terminal. My [recovery note](runs/f1/2026-12-13T03-58-09Z/RECOVERY_REVIEW.md) identifies the reviewed cards. I distinguish my decision from the AI-assisted comparisons and simulated responses. I confirmed the qualified verdicts, chose to narrow use and signed the final sign-off.

The [register](REGISTER.md) covers data handling. Private conversations, the owner decision log and raw personal records stay outside the submission.

## Final review and writing

A fresh Claude subagent reviewed the archive at `a7b4d42` without my predictions, Git history, private decision log or JS4 originals. The [condensed report](PACKET_REVIEW.md) includes separate checks by the parent Claude Code session. The project revision `0050d96` contains the checker fix and eight regression cases.

I used an OpenAI assistant to compare the premortem across revisions, rerun both suites, and draft my audit verdicts, Gap Account, transfer reflection, friction log and sign-off. The assistant’s draft withheld the sign-off; I chose to sign it. I confirmed my choices before they were recorded. The assistant inspected the time, outcome and fingerprint fields of the local approval record. The raw log is excluded. The [audit](AUDIT.md) explains what that access could and could not establish.
