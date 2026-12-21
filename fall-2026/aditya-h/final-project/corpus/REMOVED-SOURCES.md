# Removed corpus sources

Sources taken out of the frozen corpus during the 2026-12-19 corpus review, with the reason and the replacement. Entries are appended; nothing here is overwritten.

## S03 (recorded 2026-12-19)

| Removed id | Publisher | Verdict | Evidence | Terms URL | Replacement id |
|---|---|---|---|---|---|
| S03-H1 | Higher Education Policy Institute (HEPI) | UNCLEAR | The only rights statement found is the footer "© Copyright HEPI, 2025". No terms-of-use or copyright page was found: the site's page sitemap lists only Cookies and Privacy Notice; /terms-and-conditions/, /terms-of-use/ and /copyright/ return 404. The linked report PDF (HEPI Policy Note 61) has no licence text. Owner rule: unclear permission means replace. | https://www.hepi.ac.uk/privacy-notice/ (only policy page linked from the source page) | S03-D1 (UK Department for Education, OGL v3) |
| S03-M1 | MIT Sloan Teaching & Learning Technologies | Not assessed (removed because it was a secondary citation, not because of its terms) | The page relays a Stanford study (cited there as a 2025 Journal of Empirical Legal Studies paper). The original was found on arXiv under CC BY 4.0, so the secondary page was replaced by the originals. The page's "58–82%" figure is the cited paper's summary of earlier work; that earlier work's own abstract gives 58% to 88%. | n/a | S03-R1 (the study MIT Sloan cited) and S03-R2 (the earlier study behind the 58% figure) |

## S01, S02, S05, S06, S07, S08, S10 (recorded 2026-12-19)

Terms pages were fetched with curl on 2026-12-19 and read as text. Clauses are quoted exactly (25 words or fewer). No paywall, login or bot challenge was bypassed. No source was kept on the grounds of fair use.

| Removed id | Publisher | Verdict | Clause / evidence | Terms URL | Replacement id |
|---|---|---|---|---|---|
| S01-B1 | Baymard Institute | PROHIBITED | Paraphrased (the publisher forbids copying, so its wording is not quoted here): citations of Baymard content need Baymard's approval on request; articles are among content that may not be copied or republished; automated extraction from the website is banned. The terms are written for subscribing clients, so permission for a public reader is at best unclear. | https://baymard.com/terms-and-conditions | S01-E1 (Eurostat, CC BY 4.0) |
| S01-B2 | Baymard Institute | PROHIBITED | As S01-B1 | https://baymard.com/terms-and-conditions | S01-N2 (NN/g) and S01-W1 (web.dev) |
| S01-B3 | Baymard Institute | PROHIBITED | As S01-B1 | https://baymard.com/terms-and-conditions | none (the 35.26% estimate has no permitted equivalent) |
| S01-B4 | Baymard Institute | PROHIBITED | As S01-B1 | https://baymard.com/terms-and-conditions | S01-G1 (GOV.UK Service Manual, OGL v3) |
| S08-B1 | Baymard Institute | PROHIBITED | As S01-B1 | https://baymard.com/terms-and-conditions | S08-N2 (NN/g) |
| S08-B2 | Baymard Institute | PROHIBITED | As S01-B1 | https://baymard.com/terms-and-conditions | S08-A1 (USDA ERS) |
| S08-B3 | Baymard Institute | PROHIBITED | As S01-B1 | https://baymard.com/terms-and-conditions | none (see S08-B2 row) |
| S10-B1 | Baymard Institute | PROHIBITED | As S01-B1 | https://baymard.com/terms-and-conditions | S10-G1 (GOV.UK fake-reviews research, OGL v3) |
| S02-F1 | FIDO Alliance | PROHIBITED | Paraphrased (not quoted, for the same reason): FIDO's terms forbid copying text from its site verbatim. The 2026-12-17 note said no quotation clause was found by keyword search; that note was wrong. | https://fidoalliance.org/terms-of-use/ | S02-W2 (web.dev pixiv case study, CC BY 4.0) |
| S02-M1 | Microsoft (Security Blog) | PROHIBITED | Paraphrased: Microsoft's permissions page allows copying, distributing or displaying its content only with explicit permission; for articles it allows only linking. | https://www.microsoft.com/en-us/legal/intellectualproperty/permissions (and https://www.microsoft.com/en-us/legal/terms-of-use) | S02-W1 (web.dev Yahoo! JAPAN case study, CC BY 4.0) |
| S02-G1 | Google (blog.google) | UNCLEAR | The blog footer links only to the Google Terms of Service. Those terms say "You may use Google’s content as allowed by these terms", but grant no quotation right for blog text. No licence notice was found on the page. | https://policies.google.com/terms | S02-D1 (Google for Developers, CC BY 4.0) |
| S05-I1 | Institute of International Education (Open Doors) | PROHIBITED | Paraphrased: IIE's terms forbid copying, distributing or adapting material from its websites without prior written consent, and also ban automated download. | https://www.iie.org/terms-and-conditions/ | S05-D1 (DHS Study in the States, US federal) |
| S05-N1 | NAFSA | PROHIBITED | Paraphrased: NAFSA's terms forbid copying, reproducing or displaying its content without prior written consent, except one copy for personal, non-commercial use. | https://www.nafsa.org/legal-information/terms-use-and-acceptance-terms | S05-U1 (USCIS, US federal) |
| S06-C1 | Champions 12.3 (secretariat hosted by WRI) | UNCLEAR | champions123.org has no terms page: /terms-of-use returns 404, and the footer links only to a WRI privacy policy. The publication page has no licence notice. WRI's General Terms of Use list WRI domains but not champions123.org. WRI's open-data commitment names CC BY 4.0 as its standard licence, but no licence was found on this page. The report PDF was not downloaded. | https://www.wri.org/about/legal/general-terms-use (nearest; scope unclear) | S06-F1 (FDA, US federal) |
| S07-I1 | International Telecommunication Union | UNCLEAR | The terms allow copying "for personal, educational, or non-commercial purposes". The next sentence says "You may not modify, reproduce, distribute ... without obtaining prior written permission". The Facts and Figures 2024 page says "Copyright © ITU 2024 All rights reserved". The clauses conflict for a repository that is shared. | https://www.itu.int/en/about/Pages/terms-of-use.aspx | S07-F1 (FCC, US federal) |
| S10-S1 | Medill Spiegel Research Center (Northwestern University) | UNCLEAR | The page shows only "© 2021 Northwestern University" and has no terms link. The university disclaimer page says nothing about reuse or quotation. | https://www.northwestern.edu/disclaimer.html | S10-P1 (Pew Research Center) |

Owner decisions that no longer apply because their sources were removed: the S08 40%/55% pair (both Baymard), the bias disclosures for S02-M1 and S02-G1, and the FIDO-commissioned disclosure for S02-F1. Removed sources' local raw copies (corpus_raw, gitignored) were moved out of the project folder, not deleted.
