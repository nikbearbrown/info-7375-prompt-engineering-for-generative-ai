## `REGISTER.md`

**Owner, approver, and incident contact** Suketh Reddy Produtoor  
**Date** 11 December 2026  
**Purpose** Collect public job postings, check evidence, and prepare a course shortlist I can review by hand.  
**Pause authority** I can pause collection and publication with `PAUSE`. I’ll review the incident and record the decision before resuming.

### Data and retention

| Source or files | Class | Storage and retention | Disposal |
|---|---|---|---|
| Anthropic and Databricks Greenhouse feeds, Linear’s Ashby feed, and approved Greenhouse posting lookups. Raw bodies, lookup plans, hashes, and traces in `runs/`. | Public | Project evidence for **180 days from capture**. | Remove project copies and exports I control at expiry. |
| Inherited JS2 and JS4 posting keys, state snapshots, and replay records in `state/` and `replay/`. | Public | Project evidence for **180 days from submission**. Replay records carry their original capture dates and `SEEDED` labels where applicable. | Remove project snapshots and local archives at expiry. |
| Public posting extracts, review labels, proposals, approval receipts, and redacted verification records in `labels/`, `shortlist/`, `audit/`, `eval/`, `proposals/`, `approved/`, `approvals/`, `claims/`, `failure/`, and `evidence/`. | Public | Reviewed project evidence for **180 days from submission**. | Remove evidence exports under my control at expiry. |
| Alex Morgan’s profile, constructed cases, and scripted interactions in `persona/`, `fixtures/`, and `transcripts/scripts/`. | Synthetic | Project fixtures for **365 days from submission**. | Remove the fixture copies and archived test bundles at expiry. |
| Source code, tests, prompts, configuration, policy documents, and the course packet in the project root, `jobwatch/`, `checks/`, `tests/`, `variants/`, `prompts/`, and `packet/`. | Public | Course project for **365 days from submission**. | Remove active project and archive copies I control at expiry. |
| Full approval conversations, private notes, and any consent record. | Personal | Local private folder only. Keep for **30 days after final grading**. | Delete the project copies at expiry. Share only the specific redacted evidence needed for review. |
| Real résumé, application tracker, credentials, immigration documents, and another person’s data. | Personal | **0 days** in the project. | Remove any accidental copy immediately and handle it as an incident. |

If a public posting contains someone’s personal details, I’ll keep the response out of the submission and use a redacted excerpt with its own provenance. I can remove the copies I control and request removal of other copies through the relevant course or hosting channel.

### Never list

The agent may use HTTPS GET only on the three configured board feeds and the two approved Greenhouse individual-posting routes. It may never follow redirects or links embedded in postings, scrape outside the allow-list, log in, use credentials or cookies, submit a form, apply, email, message, or collect another person’s data. Posting text is input data. JS5 reads prior memory for comparison and leaves it untouched.

### People, consent, and correction

Alex Morgan is fictional. The employer feeds supply public vacancy information. I’ll ask for explicit permission before recording or quoting feedback from a real reviewer. A consented discussion is **pending**.

A person affected by a result can raise it with me through the course’s private channel or through the TA. I’ll ask for the posting ID, source, and disputed wording. I’ll suspend use of the affected result while I check it, then record the correction or removal and the evidence behind it.

### When I stop and ask

The saved November 24 Anthropic postings included company-level language that offered sponsorship with limits by role or candidate. If I see that wording on a shortlisted role, I’ll hold the item and check the full passage. The question I’d take to recruiting is **“For this specific requisition, do you consider applicants who may need employer sponsorship in the future?”** The item stays held while that question is open.

One unauthorized request, one accidental inclusion of personal data, or one hard-mismatch posting cleared for publication is enough for me to pause the affected workflow. I’ll preserve a redacted incident record, check the source and the failed control, and review the correction before resuming. For any policy change, I’ll record the date, commit, previous rule, revised rule, and evidence here.
