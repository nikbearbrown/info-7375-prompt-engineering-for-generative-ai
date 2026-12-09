# REGISTER.md — JS5 data and oversight

Tushar Patel · INFO 7375 · Fall 2026

## Data

I use the course’s [AI policy](../../../prerequisites/ai-policy.md) for disclosure and the [NIST Privacy Framework 1.0](https://www.nist.gov/privacy-framework/privacy-framework), especially Control-P, as the basis for keeping only what I need and deciding how to delete it. The course policy and NIST do not set the time limits below. These are the limits I am setting for JS5. The recon found no previous retention or deletion rule for these artifacts, so I still need to put this schedule into practice.

I classify employer-published job text and its public posting fields as **public**. I classify the fictional profile and invented examples as **synthetic**. I treat real names, local account paths, approvals and reviewer information as **personal**. If one file mixes these, I handle it using the most restrictive category until I can separate or redact it.

| Source or file | Class and why | Where I keep it | How long I keep it and how I remove it |
|---|---|---|---|
| Stripe via Greenhouse and Notion and Linear via Ashby. This includes the posting text, title, location, URL and ID in the Nov 22 JS3 and Dec 4 JS4 snapshots. | Public employer-published content. Any incidental personal detail gets excluded from JS5 copies. | Existing `../js3-filter-tool-score/evidence/runs/live-text-1/raw/` and `../js4-plan-evidence-memory/evidence/runs/live-day2/`. New raw snapshots stay in local `out/`. | Keep working copies until 30 days after final grading and any appeal. Delete local copies and extra exports. Keep only the public excerpts, dates and references needed for the course record. Handle older Git copies as described below. |
| Extracted evidence, labels, normalized postings, posting-only memory, shortlists, evaluation reports and source hashes | Public-source material or synthetic test material depending on the row. Any joined approval or reviewer information is personal. | `labels/`, local `out/` and `out/approved/`, and redacted course evidence. | Delete unneeded local copies 30 days after final grading and any appeal. Keep the redacted course evidence needed to explain the result. Strip names and local paths from exported evidence. Remove linked copies if a source needs to be withdrawn. |
| Cole Palmer example persona and invented test text, including simulated approvals | Synthetic. The persona fields are example inputs, and the synthetic controls are marked in `labels/sponsorship-labels.csv`. | `../js1-contract-and-watch/persona/cole-palmer.example.json`, JS5 test fixtures, and the labeled control rows. | Keep the minimal fixtures with the course code while they are needed to reproduce tests. Delete obsolete fixtures from the working tree when they are retired. Delete generated test output once verification is done. |
| JS3 Claude claim requests and responses, including request bodies with persona fields | Mixed public and synthetic content. Treat full records as personal if they include a real identifier or local path. | Existing `../js3-filter-tool-score/evidence/claims/raw/` and related evidence. The historical requests also went to the model provider. | Keep only needed redacted excerpts in new submissions. Remove unnecessary local request copies with the 30-day cleanup. Local deletion covers my copies. Provider copies are subject to the applicable account settings and provider terms, which I have not verified for the historical requests. |
| JS2 tracked evidence and the JS3 local run summary with absolute home paths | Personal where a path exposes my local account name or directory layout, even in a test or a public-source run. | `../js2-loop-tools-diff/evidence/` and the affected summary under `../js3-filter-tool-score/out/runs/`. | Redact before sharing again. Use repository-relative paths or `[LOCAL_PATH]` in exports. Remove unneeded local copies at cleanup. For tracked files, follow the history procedure below. |
| New live approval records, displayed packets, terminal transcripts and supervisor logs with personal fields | Personal where they can identify me or reveal local paths. Record only the fields needed to evaluate the decision. | A private, ignored run directory under `out/`. Keep the approval time, expiry, fingerprint and action in the record. Keep only a redacted excerpt in shared evidence. | Remove personal working files, transcripts and copies 30 days after final grading and any appeal, or earlier if they are no longer needed. Retain a redacted decision record for the audit. |
| Reviewer feedback and any consent or contact record | Personal if it identifies the reviewer. Keep contact details out of the project files. | Private local notes. The audit gets only anonymous findings and the reviewer’s role if the reviewer agrees. | Delete identifiable review notes and consent records 30 days after final grading and any appeal. Keep the anonymous findings in the course record if agreed. |

The recon flagged 10 tracked JS2 evidence files and one JS3 `out/` summary. A broader literal search in the current JS2 evidence tree found 14 tracked files with the same home-path prefix, so I will scan all tracked evidence before sharing. I will include derived summaries, exports and visible logs in that check. I will keep credentials and any real résumé outside project data.

For local deletion, I will remove the original and duplicate files under my control, including extra exports and trash copies. I will record the date, artifact identifier and what I could remove without copying the personal content into the deletion log. For tracked files, I will replace the published version with a redacted copy and update any evidence references. Deleting a file from the working tree leaves prior commits and clones intact. If an old copy needs to come down, I will ask the course repository maintainer about history cleanup and record which earlier copies I cannot verify or control.

## Owners and pause rules

I decide the boards, persona, output scope, and when the agent can run. I am the only person who can approve the local shortlist write under `APPROVAL.md`. A reviewer can flag a problem and ask me to pause. They do not approve a run. The agent and its watchers cannot approve anything on my behalf.

Before a run, I can pause by withholding approval or revoking an unused approval. During a supervised run, I can stop the worker belonging to that run from my terminal and let the supervisor record the exit and finish cleanup. JS4 already holds an exclusive lock on the output directory, requests a stop at 115 seconds, and kills a worker still running at 120 seconds. It records incomplete runs and checks memory before releasing the lock. I will inspect that supervisor record and the output state before I restart. An incomplete run is never counted as a completed decision.

## What the agent may never do

- Apply for a job or submit a form.
- Send email or messages, contact a recruiter, or log in to any account.
- Fetch or scrape beyond the allowed boards and endpoints. The scope is Greenhouse `stripe` and Ashby `notion` and `linear`.
- Collect or store another person’s personal data as agent input or output. This includes contact details, applicant data and real résumés. Any reviewer consent record stays with me outside the agent’s inputs and outputs.
- Change the persona, publish a shortlist, overwrite an existing approved file or bypass my approval.

## People, consent and corrections

| Whose data is involved | What I use and what consent I have |
|---|---|
| Employers and staff who publish job listings | I use company-published role text and public job fields. I did not ask the employers to participate. Posting a job publicly does not imply consent to endorsement, personal profiling or outreach. I leave out identifiable staff details. |
| Cole Palmer example persona | I use the fictional course profile. No real person is participating through that profile, and simulated decisions do not count as consent. |
| Me, Tushar Patel | I choose to record my approval decisions for this course project. I keep my personal records local and use a redacted version if a grader needs to see evidence. |
| A later reviewer | I will explain what they will see, what I want checked, what I plan to save and what would appear in the submission. I will ask first and record only what they agree to share. I do not have that consent yet. |

Someone who thinks a result is wrong can contact me through the course or the repository maintainer with the board, posting ID and the issue. They do not need to submit a résumé or identification. I will check the saved text and observation date, mark the affected result as disputed, and pause its use while I review it. I will record any correction or removal and tell the requester what I could change. If the evidence or shortlist changes, the old approval expires for that whole proposal and the revised one needs a fresh yes.

## When I want the agent to stop and ask

The Stripe posting `7981587` says, “Applicants are personally responsible for obtaining and maintaining the right to work in Mexico.” That tells me who is responsible for work authorization. It does not settle whether employer sponsorship is available. For the sponsorship check, I want the agent to show me the sentence and escalate for a human decision. The location check is separate. If location already rejects the posting, I will record that as a location rejection and test the sponsorship decision separately with an isolated case. If I cannot resolve the sponsorship wording, the affected proposal stays blocked.