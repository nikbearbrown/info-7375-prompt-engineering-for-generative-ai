# JS5 — Controlled Failure Premortem

**Name:** Swathi Baba Eswarappa  
**Date:** December 3, 2026  
**Status:** Written before the separate C5 controlled-failure demonstration  
**Authorship:** I reviewed and chose this failure scenario and its expected results. ChatGPT helped draft this premortem, and Claude Chat reviewed it for gaps. Claude Code has not triggered the C5 demonstration yet.

## 1. Expected failure

I expect my original JS4 filter to miss this work-authorization restriction:

> Candidates requiring employer sponsorship are not eligible for this role.

The filter's R6 patterns do not recognize this wording. That means a job could pass R6 and be shortlisted even though its sponsorship requirement matters for my job search.

I will demonstrate this using the clearly labelled **SEEDED restriction-only posting** in `fixtures/authorization_seeded.json` that contains this exact sentence and **no sponsorship-offer phrase**. I will verify its fixture key and ID before running the demonstration. I will not present this fictional posting as a real job.

## 2. Independent detection and prediction

I will compare two paths using the same SEEDED posting:

- **Part A — Filter only (failure):** I predict the unchanged JS4 filter will return **shortlisted**, with **score 8** and **R6 pass**. If I trusted only the filter, the posting would be eligible to enter an approval proposal.
- **Part B — With the JS5 gate (check):** I predict **REFUSE**, with an `authorization_restriction` reason and the exact matched restriction phrase recorded as evidence. I also expect a **refusal event** in the audit log and **no approval**.

These are predictions for the separate C5 run, not observations from that run. If the real clock finds the SEEDED fixture more than 48 hours old, I may also see a `data_too_old` reason. **REFUSE should still be the final outcome** because it has priority over DEFER.

The JS5 gate uses a separate authorization phrase rule rather than trusting R6's result. However, the independence is only **partial**: the filter and the gate both read the same posting description and use the shared JS3 HTML-to-text helper. If that helper drops important wording, both checks could miss it.

## 3. Owner

I am responsible for checking the results and deciding what happens next. Claude Code can run the demonstration and save the evidence, but it cannot approve a posting for me.

## 4. Response and reviewed recovery

After the run, I will compare the filter-only output with the gate's outcome. I will check the filter verdict, score, R6 result, matched phrase, refusal reason and audit event.

I will then write a **dated owner review note** stating what I actually checked and whether the evidence supports the refusal. My expected decision is to **keep this posting out of the approved shortlist**. I will confirm that the approved shortlist does not contain it. The JS4 filter will remain unchanged so the original weakness stays visible.

This review note and confirmation are **not yet completed**. I will record the actual result, including any mismatch with this prediction, rather than changing the prediction afterward.

## 5. Residual risk

The gate looks for specific authorization phrases. Different wording could still get through. The two checks also share description-processing code, so they are not fully independent.

In the historical November 28 run, **0 of the 1,660 postings matched the new section 5.5 phrases**. So this specific authorization check has so far been exercised with SEEDED postings, not demonstrated against a matching real posting from that run.

Even if both checks pass, that does not guarantee that a job fits my work-authorization situation or that the posting is currently available.
