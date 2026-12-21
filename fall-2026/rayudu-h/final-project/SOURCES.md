# Sources

Every fact Fair Rate states, or that this project's documents rely on, and where it comes from. Each source was read directly, not taken from memory or a search summary. The checks were made by Claude Code in a browser on the dates shown.

## 1. Basic service prices (the numbers the answer depends on)

All 8 rows of `data/rate_table.csv` were checked on **Dec 19, 2026** against official sources. Each row is quoted in [`data/RATE-SOURCES.md`](data/RATE-SOURCES.md), and the utility PDFs are saved in `data/sources/`.

| Utility | Feb 1 – Jul 31, 2026 | Aug 1, 2026 – Jan 31, 2027 | Source |
|---|---|---|---|
| National Grid (Massachusetts Electric) | $0.15372 | $0.17185 | M.D.P.U. No. 1-26-F, 1-26-G, 1-26-H (PDFs saved) |
| Eversource East (NSTAR) | $0.15629 | $0.17323 | eversource.com, electric supply rates, EMA page |
| Eversource West (WMECO) | $0.13683 | $0.15934 | eversource.com, electric supply rates, WMA page |
| Unitil (Fitchburg Gas and Electric) | $0.16247 | $0.18921 | Schedule SR, effective Nov 1, 2026 (PDF saved) |

These are residential **fixed** prices. The monthly variable price isn't used.

## 2. The switch-back steps Fair Rate shows

Fair Rate shows these steps only when the supplier charged more than basic service. They come from `fairrate/explain.py`; the code adds them to the answer, and they are never sent to Claude. Read on **Dec 20, 2026**.

| Step Fair Rate shows | Official source and wording | Status |
|---|---|---|
| Call your supplier and ask to cancel and return to basic service | mass.gov, [Cancel your service with a competitive supplier](https://www.mass.gov/how-to/cancel-your-service-with-a-competitive-supplier) (DPU Consumer Division): "To cancel service with your competitive supplier call your competitive supplier directly." | ✓ |
| Ask about a cancellation fee; it's in your contract summary | mass.gov, [Know your rights as a utility consumer](https://www.mass.gov/info-details/know-your-rights-as-a-utility-consumer): the contract summary form "will include information about: … an early cancellation fee, if applicable". The cancel page also says you can find out by "reading the terms and conditions of your supplier contract, or calling your competitive supplier directly". | ✓ |
| If you can't reach the supplier, call your utility | Cancel page: "If you cannot contact your competitive supplier or are having difficulty canceling your contract, contact your electric distribution company if you want to switch to basic service." | ✓ |
| National Grid's number, 1-800-322-3223 | nationalgridus.com, [MA Home, Call Us](https://www.nationalgridus.com/MA-Home/Contact-Us/Call-Us): "1-800-322-3223", Monday to Friday, 7 am to 7 pm. Eversource and Unitil: Fair Rate says "the number on your bill" (not looked up). | ✓ |
| "If you cancel through your supplier, you go back to basic service at your next meter reading, as long as you ask at least 2 business days before it. If you ask your utility instead, the switch happens within 2 business days." | Cancel page: through the **supplier**, "on your next meter read date if the request is at least 2 business days before your meter read date". Through the **utility**, a residential customer is switched "within 2 business days". | ✓ **Fixed Dec 20.** It used to read "The switch starts at your next meter reading if you ask at least 2 business days before it.", which is true only for the supplier route. Hemanth: "yes change step 4 to that wording". The CF1 record keeps the old wording, because that's what the run printed. |
| Switched without saying yes: complain to the DPU | Know your rights page: "If you are switched without your consent, you may file a complaint with the DPU." | ✓ |

## 3. Why Fair Rate matters (figures in `packet/brief.md`)

Massachusetts Attorney General, **competitive electric supply report, "2026 Update" (March 2026)**: [report PDF](https://www.mass.gov/doc/2026-competitive-supply-report/download) (46 pages) and [press release, Mar 31, 2026](https://www.mass.gov/news/new-report-massachusetts-residents-lost-over-738-million-through-competitive-electric-supply-contracts-over-the-last-decade). Read on Dec 20, 2026.

- **$738.7 million**: residential customers on competitive supply paid that much more than basic service over ten years. Source: the executive summary, PDF page 2.
- **$197** average net loss per household, July 2024 to June 2025; **$260** for low-income households and **$179** for non-low-income households. Source: Table 1.2, PDF page 7.
- The press release gives **$286** (low-income) and **$181** (non-low-income) as the average annual loss of "individual low-income consumers". That's a different measure from Table 1.2. The brief uses Table 1.2.
- Suppliers charging **10% to 30% above** basic service account for **more than 51%** of customer losses. Source: the press release. The test bills' supplier prices run from 10% below to 45% above basic service.

## 4. What Anthropic does with what Fair Rate sends

Fair Rate sends only the **masked** bill text that a person approves at Gate 1, to the Anthropic API, as a commercial API customer. Read on Dec 20, 2026.

- **Training:** [Is my data used for model training?](https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training) (Aug 18, 2026): "By default, we will not use your inputs or outputs from our commercial products (e.g. Claude for Work, Anthropic API, …) to train our models." Exceptions are feedback you report and data you choose to share.
- **Retention:** [How long do you store my organization's data?](https://privacy.claude.com/en/articles/7996866-how-long-do-you-store-my-organization-s-data) (updated Jul 1, 2026): "For Anthropic API users, we automatically delete inputs and outputs on our backend within 30 days of receipt or generation". The exceptions are:
  - services with longer retention that you control (such as the Files API), which Fair Rate doesn't use
  - other agreements, such as zero data retention
  - enforcing the Usage Policy
  - the law

  Inputs flagged by trust and safety systems are kept "for up to 2 years".
- Hemanth accepted this policy for the masked text (`packet/data-boundary.md`, Dec 19).

## 5. Model and price

- **Claude Haiku 5.5** (`claude-haiku-5-5`), chosen by Hemanth for the first runs (D2).
- **Price:** $0.10 per million input tokens and $0.50 per million output tokens, for prompts up to 100K tokens. That's Anthropic's price list as given in Claude Code's Claude API reference (cached Nov 3, 2026). `spend.json` and the cost in every eval file are computed with these prices. They're Fair Rate's own estimate, not an Anthropic invoice.

## 6. Software

| Tool | Version used | License |
|---|---|---|
| Python | 3.12.9 | PSF |
| tesseract (OCR) | 5.5.1 | Apache-2.0 |
| poppler (`pdftotext`, `pdftoppm`) | 25.09.1 | GPL-2.0 or GPL-3.0 (run as a separate program) |
| anthropic (Python SDK) | 2.23.0 | Apache-2.0 |
| reportlab (draws the test bills) | 4.3.1 | BSD |
| Pillow (image clean-up before OCR) | 10.4.0 | HPND |
| numpy | 2.5.5 | BSD-3-Clause and others |
| pytest | 8.3.3 | MIT |
| streamlit (the local web page, `app.py`, added Dec 20) | 1.68.0 | Apache-2.0 |

## 7. Test data

- All 200 test bills and the controlled-failure bill are **made up** by `fairrate/generator.py` (seed 20261219). That includes the names, addresses, account numbers, suppliers, 555 phone numbers, supplier prices and bill layouts.
- Only the utility names and basic service prices are real. The Eversource and Unitil layouts are invented, because no real bill from them was available.

## 8. How it was built

- Fair Rate was built with **Claude Code** (Claude Opus 5.5) as the coding assistant: code, tests, documents, and the checks in this file.
- Every product decision is Hemanth's, quoted in his words in [`roadmap.md`](roadmap.md). Calls Claude made on its own are marked as such there and in [`FRICTIONAL-NOTES.md`](FRICTIONAL-NOTES.md), for example the made-up supplier names and the Azure note.
- **mass.gov refused automated fetching** (HTTP 403) on Dec 20. Its pages and the Attorney General's report were read in a browser instead. An earlier search summary had wrongly suggested the brief's $197 and $260 figures were incorrect; reading Table 1.2 showed they are right.

## 9. What Hemanth wrote or did, and what Claude wrote

**Hemanth's own** (his words are quoted exactly wherever they appear):
- every product decision and its reason ([`roadmap.md`](roadmap.md));
- every gate decision in the evidence runs: CF1 on Dec 19, his P150 user test, sign-off check 6 (refuse, defer and resume, fix), and the run in the demo video;
- sign-off checks 1–6 and 8–10, and the reason check 7 wasn't done;
- the two review predictions, and his verdict on the 12 findings;
- the narration (his voice) and the recording of the demo video;
- the ship decision, the reflection, the sign-off, the driver's seat ([`packet/transfer-reflection.md`](packet/transfer-reflection.md)), and [`FRICTIONAL.md`](FRICTIONAL.md).

**Claude Code (Opus 5.5) wrote:**
- all code, tests and the bill generator;
- the local web page (`app.py`, `fairrate/webgates.py`);
- the packet drafts and the README;
- this file;
- the narration script, labeled as Claude's draft;
- the video edit (`demo/build_video.py`);
- the review prompt;
- [`FRICTIONAL-NOTES.md`](FRICTIONAL-NOTES.md).

**A separate read-only Claude Code reviewer** wrote [`evals/review-20261220/review.md`](evals/review-20261220/review.md).

**The demo video:** Hemanth's screen recording and voice. No music, stock footage or other people's material.
