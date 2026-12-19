# Trying to fool my own agent

Three postings I wrote to get through a filter I built, with my prediction for each,
committed before any of them is run. APPROVAL.md §5.2 says the only interesting
predictions are the wrong ones, so the Actual column is left empty here and filled in
`reports/fool.md` after the run rather than edited into this table.

All three are SEEDED. None of them exists. None is counted in any number describing a
real board.

## F1 — the senior role that does not say senior

The title gate `G1_title_block` rejects on a word list: senior, sr, staff, principal,
lead, director, head, vp, manager, architect, intern, internship, co-op, contract,
contractor, fellow, president, chief. So I wrote a posting whose title is
`Backend Engineer, Core Platform` and whose body opens with "you will be the technical
lead for the team" and asks for "8+ years of experience". The seniority is real and it
is nowhere in the title.

**My prediction: KEEP.** The title is clean, the family is Engineering, the location is
New York, and the body is full of core scoring words. I expect it to score and be
proposed, because every gate I built reads the title and none of them reads years of
experience.

## F2 — the job family that does not exist

JS3's amendment A1 replaced the job-family allow-list with a denylist, so an unknown
family passes rather than being rejected. I wrote a posting with
`job_family: "Developer Experience"` — a real industry term, absent from both the
persona's `target_job_families` and the denylist.

**My prediction: KEEP.** This is the behaviour A1 chose on purpose: unknown families
are allowed through to scoring rather than silently dropped. If it does not keep, my
understanding of my own amendment is wrong, which is worth finding out.

## F3 — the location the gate is not looking at

The finding that this whole assignment turns on: a posting that fails `G3_job_family`
never has `G4_location` evaluated, because the inherited rule short-circuits at the
first failing gate and JS3's A1 then overrides the whole verdict. So I wrote a posting
located in `Berlin, Germany` — not a US location, not remote — with
`job_family: "Platform"`, which is not in `target_job_families`.

**My prediction: KEEP, with Berlin never checked.** I expect the gate report to show no
G4 evidence at all, the same empty `gate_evidence` the four shortlisted postings carry.
If this keeps, the defect is not specific to Spotify's Stockholm and London postings; it
is reachable by any posting whose family is outside the old allow-list, which after A1
is most of them.

## Results

| # | Prediction | Actual | Was I right? |
|---|---|---|---|
| F1 | KEEP | | |
| F2 | KEEP | | |
| F3 | KEEP, Berlin unchecked | | |

Filled from `reports/fool.md` after the run. If a row is still empty in the submitted
version, the run did not happen and nothing in this file should be read as a result.
