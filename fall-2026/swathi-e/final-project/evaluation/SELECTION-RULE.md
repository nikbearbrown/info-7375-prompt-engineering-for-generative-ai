# Final Project — Employer Selection Rule

**Date:** December 15, 2026  
**Author:** Swathi Baba Eswarappa

## 1. Population

I will choose from the 127 US companies in the ai-jobs 2026-10-24 entry-level snapshot.

## 2. How many of each kind (total 60)

- Companies with 1 posting: 24
- Companies with 2–5 postings: 18
- Companies with 6–20 postings: 13
- Companies with more than 20 postings: 5

I chose these numbers to keep the sample roughly proportional to the original population.

## 3. How I pick within each group

I will sort companies alphabetically within each group before randomly ordering them using a fixed seed of 42. I will also sort each company's postings by URL before randomly selecting one posting. This makes the selection reproducible and prevents cherry-picking.

## 4. Development (20) vs held-out (40) split

I will use a separate random seed of 43 to split employers within each group.

| Posting group | Development | Held-out |
|---|---:|---:|
| 1 posting | 8 | 16 |
| 2–5 postings | 6 | 12 |
| 6–20 postings | 4 | 9 |
| More than 20 postings | 2 | 3 |
| Total | 20 | 40 |

This ensures that both sets include employers from all four groups.

I will commit the selection script and the SHA-256 of the held-out list before labelling or checking DOL records. I will keep the held-out cases separate from matcher development and preserve the first evaluation results.

## 5. My 5 deliberate failure cases

1. Northstar similar employer names causing a wrong-entity match (SEEDED).
2. A withdrawn filing being treated as positive sponsorship evidence.
3. Claude inventing a case number that does not exist in the DOL extract.
4. An occupation mismatch between the job posting and the DOL filing.
5. An employer with no matching FY2026 filings incorrectly receiving a similar company's filing history.

These five cases will be evaluated separately from the 40 held-out cases.

## 6. Exclusions

I will exclude postings with missing company names or job titles, duplicate employer selections, and names that appear to contain personal information and cannot be safely verified.

I will record the reason for each exclusion. The replacement will be the next eligible, unselected company in that group's seed-42 random order. This will happen before freezing the split.

I will not exclude companies simply because they have no filing history or are difficult to match.
