# Final Project — Labelling Guide

**Date:** December 15, 2026
**Author:** Swathi Baba Eswarappa

## 1. What I label

For each of the 60 employers, I will check whether it has FY2026 LCA filings under its own legal entity and whether the occupation is relevant to the selected job posting.

## 2. My three labels

- **Match:** I can confirm the employer's legal identity using its company name or DBA, and I find a relevant certified filing.
- **No match:** I cannot find a relevant certified filing belonging to the employer within the FY2026 dataset after completing my search.
- **Ambiguous:** I find multiple possible legal entities, unclear name differences, or uncertain occupation matches that I cannot confidently resolve.

## 3. How I search

I will search using the original company name, common name variations, and possible legal names with suffixes such as Inc., LLC, or Corp. I will try up to five distinct search terms per employer and record each one. If I cannot resolve the match, I will not guess.

## 4. Withdrawn and denied filings

I will record withdrawn, certified-withdrawn and denied filings as historical records, but I will not count them as positive sponsorship evidence. Even a certified filing does not guarantee sponsorship for a current job.

## 5. Occupation check

I will compare the posting's job title with the filing's job title, SOC code and SOC title. If they represent similar work, I will consider them relevant. If the occupations are clearly unrelated, I will mark the case as no match and record occupation as the reason. If the relationship is unclear, I will mark it as ambiguous.

## 6. What I record for each employer

I will record the assigned label, legal entity name, search terms used, filing counts by status, and up to three example relevant case numbers with their decision date, visa class and job title. I will also record a short reason for my decision.

## 7. Independence

I will label employers independently using `search_dol.py` and the original posting information, never the matcher's output. I will preserve my original labels before evaluating the matcher.
