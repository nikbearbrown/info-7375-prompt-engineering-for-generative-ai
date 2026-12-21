# Held-out set — labelled by me before anything is tuned

> **Status 2026-12-19: labelled (H1–H5, D1–D5) and frozen at the commit that adds this line.** Earlier status: pre-evaluation
> planning draft (2026-12-13). Nothing has been run on this set. Changes after the commit go under a dated Revisions
> heading and do not count as held out.

Arundhati K · INFO 7375 · Final Project

> Sheet layout by Claude Code, 2026-12-13. Every name, label and source below is mine. **Rule:** I pick and label these
> rows myself, from sources I open myself, *before* Claude changes any matcher code, and I commit this file first. Its
> commit hash goes in packet/plan.md. Claude does not see or search these names before that commit.
>
> The 25 companies from the October–November eval (final-film) are the **development** set: I tuned on them, so they
> cannot be held out.

**What Professor Bear asked for (12-03 feedback, paraphrased):** an independently labelled holdout with look-alike names,
parent/subsidiary pairs and former names; report entity precision separately from second-source coverage; ambiguity
goes to a human, never a silent auto-match.

**Question for me first:** how many rows can I honestly label and check by hand this week?

*My answer, pasted verbatim by Claude Code; sent 2026-12-13 16:38 EST:*

> I can honestly label and verify five companies by hand this week. I will open the original sources myself, record the URLs and dates, and decide the correct legal employer before Claude makes any changes to the matcher. I will not use the 25 companies from my earlier development evaluation as held-out examples

*Rows pasted verbatim by Claude Code from Arundhati's message, sent 2026-12-19 14:27 EST. `kind` and `why this row is hard` pasted verbatim from my message sent 2026-12-19 14:28 EST (my column header there read "Suggested kind").*

| # | name as a job listing shows it | kind (look-alike / parent-subsidiary / former name / brand / not in data / other) | my label: correct legal employer, or "should be unknown" | source I opened (URL + date) | why this row is hard |
|---|---|---|---|---|---|
| H1 | Apple | other | APPLE INC (CIK 0000320193) | https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0000320193 (2026-12-19) | The company has several historical names, including Apple Computer Inc.; a matcher could miss a listing using an older name. |
| H2 | Apple Hospitality | look-alike | APPLE HOSPITALITY REIT INC (CIK 0001418121) | https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001418121 (2026-12-19) | Shares the Apple name with Apple Inc. but is a separate legal entity in a different industry. |
| H3 | Facebook | former name | META PLATFORMS INC (CIK 0001326801) | https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001326801 (2026-12-19) | Facebook Inc. is a former name of Meta Platforms; a matcher using only current names could miss the connection. |
| H4 | Microsoft | other | MICROSOFT CORP (CIK 0000789019) | https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0000789019 (2026-12-19) | A straightforward corporate-name control case; the matcher should identify the exact legal entity without confusing it with another employer. |
| H5 | Akamai | other | AKAMAI TECHNOLOGIES INC (CIK 0001086222) | https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=0001086222 (2026-12-19) | Two EDGAR records use the Akamai name, and their different CIKs make it important not to assume they represent the same legal entity. |

## Deliberate failure cases (at least five)
Rows built to make the system fail on purpose. For each: what I expect the system to do, and what would be wrong.

*Pasted verbatim by Claude Code from Arundhati's message, sent 2026-12-13 16:39 EST. Where this text came from (my own, or an AI tool): my own words (I answered "own word" when asked, 2026-12-13 16:40 EST). Each row still needs a concrete input name before it is a test.*

| # | Case | Expected behavior | What would be wrong | concrete input (name) |
|---|---|---|---|---|
| D1 | Similar company names | Mark as ambiguous and request human review. | Automatically selecting the wrong company. || NORTHSTAR TECHNOLOGIES INC (SYNTHETIC) |
| D2 | Parent and subsidiary companies | Preserve the distinction between legal entities. | Treating both as the same employer without evidence. || ACME PAYMENTS LLC (SYNTHETIC) |
| D3 | Former company name | Match only when a reliable source establishes the relationship. | Assuming two names are equivalent based on similarity. || BLUEPEAK SYSTEMS INC (SYNTHETIC) |
| D4 | Brand name versus legal employer | Request human review if the relationship is unclear. | Automatically assigning the brand to a legal entity. || QUICKPAY (SYNTHETIC) |
| D5 | Employer absent from dataset | Return unknown. | Claiming that the employer has never sponsored visas. || CEDARBRIDGE TECHNOLOGIES INC (SYNTHETIC) |


*Concrete names and the expected behaviour below pasted verbatim from my message sent 2026-12-19 14:29 EST.*

| Case | Concrete input name | Expected behavior (my 2026-12-19 wording) |
|---|---|---|
| D1 – Similar names | NORTHSTAR TECHNOLOGIES INC (SYNTHETIC) | Flag ambiguity between similarly named unrelated entities. |
| D2 – Parent/subsidiary | ACME PAYMENTS LLC (SYNTHETIC) | Keep the subsidiary separate from its parent, ACME HOLDINGS INC. |
| D3 – Former name | BLUEPEAK SYSTEMS INC (SYNTHETIC) | Match the former name only when a verified alias exists. |
| D4 – Brand/legal employer | QUICKPAY (SYNTHETIC) | Request human review if the legal employer behind the brand is unverified. |
| D5 – Absent employer | CEDARBRIDGE TECHNOLOGIES INC (SYNTHETIC) | Return unknown rather than inventing a match. |

**My D3 rule:** Match the former name only when a verified alias exists.

**My D3 rule when no alias exists** (verbatim, sent 2026-12-19 14:30 EST): If no verified alias or authoritative source establishes the relationship between the former name and a legal entity, return unknown or request human review. Do not infer an alias from name similarity alone.

## What this sample can and cannot show [ARUNDHATI]

*Pasted verbatim by Claude Code from Arundhati's message, sent 2026-12-13 16:39 EST.*

This sample can help me check whether the matcher correctly identifies legal employers when names are similar, when parent and subsidiary companies are involved, or when companies have changed names. It can also show whether the system handles uncertain matches safely instead of automatically choosing an employer.

The sample can provide evidence about entity-matching precision and how often the matcher finds a record in the dataset. I will report these two measurements separately.

However, five examples cannot prove that the matcher works correctly for every employer or every possible company-name variation. It cannot establish that an employer will sponsor visas in the future, and the absence of a record does not prove that an employer has never sponsored anyone.

The results will only describe how the matcher performed on the examples I independently labelled and checked. A larger evaluation would be needed before making broader claims.
