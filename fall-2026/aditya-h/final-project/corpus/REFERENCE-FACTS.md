Approved by Aditya in chat on 2026-12-19, subject to his corrections (decision 7). Claude Code applied those corrections in this version. The freeze record is `corpus/FREEZE.json`.

# Essential reference facts per scenario

These are the facts a good brief should cover. The grader uses them for the `reference_facts_covered` column, and the plan (§10) requires C to cover at least 80% of them.

Rules for this file:
- Each fact states only what its stored excerpt says. Bracketed ids point to `corpus/<SID>/sources.json`. Nothing is taken from "page context", because a brief can only cite stored excerpts.
- Facts whose source was removed in the terms review are listed under "Dropped", not quietly replaced.
- Every fact carries its limit. No fact implies that:
  1. a general industry statistic applies directly to this product or customer segment;
  2. correlation or customer preference establishes a conversion improvement;
  3. government guidance automatically applies to private businesses;
  4. a historical finding reflects current conditions;
  5. a vendor-published case study establishes an outcome that applies everywhere.
- Feature-specific outcomes (the effect of this feature on this product's metric) are never reference facts. A good brief states them as hypotheses and proposes an experiment to test them.

Held-out scenarios (S04, S06, S09, S10) are fixed here before evaluation. Per `eval/split.json` they are not used to tune prompts.

The consolidated view, with every excerpt, caveat, licence and raw-page check, is `corpus/CORPUS-REVIEW.md`, generated from this file by `corpus/render_review.py`.

## S01 One-page checkout (online shoe store): development
Evidence sufficiency: **Partial.** The sources support qualitative findings that long, complex forms cost completions, and a real counter-risk: UK government design guidance favours one thing per page. They support a checkout A/B experiment, with completion as the metric and order value as a guardrail. Baseline and effect sizes must come from the store's own data. No permitted source gives a checkout-abandonment rate or a measured effect of one-page checkout, so the conversion effect of this feature is a hypothesis.

Facts:
1. In NN/g's research, forms that followed usability guidelines got 78% one-try submissions, against 42% for forms that violated them. This is about web forms in general and one-try submission, not checkout completion, and it does not show that a one-page checkout raises completion for this store [S01-N2].
2. Google's web.dev guidance says users are more likely to abandon forms that look long, look complex or give no sense of direction. This is design guidance with no measured effect size [S01-W1].
3. UK government service guidance says to start by splitting a form across multiple pages, each containing just one thing. It is design guidance for government services, not a rule for private stores, and it cuts against assuming a single page is better [S01-G1].
4. 12% of EU online shoppers (2025) encountered a website that was difficult to use or worked unsatisfactorily. This EU-wide figure covers all online purchases. It is a usability-problem rate, not a checkout-abandonment rate, and not specific to this store or to shoe buyers [S01-E1].

Dropped (source removed, no permitted replacement): the 70.22% average cart-abandonment rate (S01-B1); the 17% who abandoned over checkout complexity, the 5.1 steps and the 11.3 fields (S01-B2); the 35.26% conversion-gain estimate (S01-B3); the finding that users had few problems with multiple steps (S01-B4).

## S02 Passwordless login (passkeys, B2B SaaS): development
Evidence sufficiency: **Sufficient for security findings; outcome evidence is vendor-published.** Two federal sources support phishing resistance as a security property. Support-load and sign-in-success experiments can be designed, using the case studies only as prompts for what to measure. The case studies are single-company results for consumer services, published by Google, which promotes passkeys. There is no B2B adoption figure. Effects on this product's support load and sign-in friction are hypotheses.

Facts:
1. NIST SP 800-63B says verifiers shall offer at least one phishing-resistant authentication option at AAL2. NIST guidelines are written for US federal systems. For a private B2B SaaS product this is a reference standard customers may ask for, not an automatic legal requirement [S02-N1].
2. CISA states that the only widely available phishing-resistant authentication is FIDO/WebAuthn. This is US government security guidance, not a mandate on private companies [S02-C1].
3. Google's developer documentation says passkeys protect strongly against phishing and can remove the need for SMS or app-based one-time passcodes at sign-in. It is vendor documentation with possible commercial bias, and it gives no adoption or outcome figure [S02-D1].
4. In a single-company case study published by Google, Yahoo! JAPAN reported a 25% fall in the share of inquiries about forgotten login IDs or passwords. Yahoo! JAPAN is one consumer service, and the result does not establish what a B2B product would see [S02-W1].
5. In a single-company case study published by Google, pixiv reported 99% authentication success for passkey users, described as 29% higher than passwords. The same page also calls it 29 percentage points, so the 29% is ambiguous. pixiv is one consumer service, and the result does not establish what a B2B product would see [S02-W2].

Dropped: the 53% passkey-enablement survey figure (S02-F1, FIDO Alliance); the 3,378% growth in password attacks (S02-M1, Microsoft).

## S03 AI lecture-note summaries (campus learning platform): development
Evidence sufficiency: **Sufficient for risk findings; weak on university demand.** Accuracy, privacy and guidance risks are well supported, but the accuracy evidence comes from legal-domain studies of 2023–2024 tools: a proxy, not lecture-note summarisation by current models. Demand evidence covers US teens only. Experiments are feasible: an accuracy audit against instructor review, and a usage pilot. Whether summaries help this platform's students study faster is a hypothesis.

Facts:
1. In a Pew survey of US teens aged 13 to 17, 26% said they use ChatGPT for schoolwork. The figure is for teens, not university students, so it does not establish demand on a campus platform [S03-P1].
2. In a 2024 study, general-purpose models of the 2023 era hallucinated 58% (ChatGPT 4) to 88% (Llama 2) of the time on specific questions about US federal court cases. This is a legal-domain test of older models, not a measured error rate for lecture-note summaries today [S03-R2].
3. In a 2024 test, retrieval-based legal research tools from LexisNexis and Thomson Reuters hallucinated between 17% and 33% of the time. This is legal research tools in 2024, not lecture-note summarisation [S03-R1].
4. UK Department for Education guidance says any AI-produced content requires critical judgement to check it is appropriate and accurate. It is guidance for schools and colleges in England, not binding on a US university or a private platform vendor [S03-D1].
5. Under US federal law (FERPA), rights transfer from the parents to the student when the student enters a postsecondary institution [S03-E1].

Dropped: the UK university figure of 88% using generative AI for assessments (S03-H1, HEPI). No permitted university-student usage statistic was found.

## S04 Accessibility checker (e-commerce store builder): held out
Evidence sufficiency: **Sufficient.** The sources cover how common accessibility failures are, the limits of automated checking (the core product risk) and the US government technical standard. They support findings and experiments on detection coverage and merchant fix rates. Two sources have conditions: WebAIM may be reproduced only free of charge with credit, and WHO for non-commercial use only. Whether the checker reduces merchants' legal risk is a hypothesis.

Facts:
1. WebAIM's 2026 automated scan found detected WCAG 2 failures on 95.9% of the home pages of the top million websites. These are not this builder's storefronts, and automated detection cannot find every failure [S04-W1].
2. In a 2017 GDS test on one deliberately inaccessible page, 29% of the barriers built in were missed by all 10 tools tested. Today's tools may perform differently [S04-G1].
3. US federal Section 508 testing guidance says automated scanning either produces excessive false positives or, when tuned to avoid them, tests only a small portion of requirements. It is written for federal conformance testing, and this limit of automation applies to any automated checker [S04-S1].
4. US Department of Justice guidance says a "clean" automated report does not necessarily mean everything is accessible [S04-A1].
5. WHO estimates that 1.3 billion people (16% of the world's population, or 1 in 6) experience significant disability. This is a global figure, not a count of online shoppers or of this builder's customers [S04-H1].
6. WCAG 2.1 Level AA is the technical standard in the US rule for state and local governments' web content and mobile apps (ADA Title II). The rule does not apply to private online stores [S04-A2].

Dropped: none.

## S05 International student budgeting (banking app): development
Evidence sufficiency: **Partial.** Customer constraints are well supported by US federal sources: restricted income, proof of funds and transfer costs. No permitted source gives the number of international students or their economic weight, so market size is an unknown. There is no evidence on budgeting-app use. Attraction and retention effects are hypotheses for a student pilot.

Facts:
1. USCIS states that F-1 students may not work off-campus in their first academic year, though on-campus work is allowed with conditions. This is a federal rule that applies to this segment [S05-U1].
2. DHS states that F-1 students must prove they can pay tuition and living expenses, for example with bank statements. This is a federal requirement that applies to this segment [S05-D1].
3. CFPB consumer guidance says that before sending money abroad, senders generally see the total cost, including taxes and fees, and the exchange rate. This is general US consumer guidance, not specific to students [S05-C1].
4. 63% of US adults (2023 survey) would cover a hypothetical $400 emergency expense with cash or its equivalent. This is background on all US adults and says nothing specific about international students [S05-F1].

Dropped: the 1,146,163 international students figure (S05-I1, IIE); the $39.9 billion contribution and 309,409 jobs (S05-N1, NAFSA).

## S06 Food-waste forecasting (restaurant POS): held out
Evidence sufficiency: **Partial.** The sources strongly support the scale of US food waste and prevention as the priority. They have nothing on restaurant cost savings or forecast accuracy, so the effect on restaurant food cost is a hypothesis for a pilot comparing prep waste with and without the forecast.

Facts:
1. EPA estimates about 66 million tons of wasted food in 2019 across food retail, food service and residential sectors combined. The figure is from 2019 and is not specific to restaurants [S06-E1].
2. EPA's Wasted Food Scale ranks preventing waste as the most environmentally beneficial option. This is an environmental ranking, not evidence that forecasting cuts a restaurant's costs [S06-E2].
3. EPA states that food waste is the single most common material landfilled and incinerated in the US [S06-E3].
4. FDA states that US food waste is estimated at 30–40% of the food supply. This covers the whole food supply, not restaurants [S06-F1].

Dropped: the restaurant saving of $7 for every $1 invested (S06-C1, Champions 12.3).

## S07 Offline field inspections: development
Evidence sufficiency: **Sufficient for design findings; need evidence is qualitative.** Offline-first, background sync and offline-readiness guidance support strong design findings, and a field pilot measuring completed inspections and sync failures is feasible. How often this product's inspectors lose connectivity is unknown: the only need evidence is a US rural-coverage programme with no figure for inspectors.

Facts:
1. The FCC's 5G Fund targets rural areas that would be unlikely to otherwise see 5G deployment, which shows that US rural 5G gaps exist. It gives no figure for how often field inspectors lack connectivity [S07-F1].
2. Android's architecture guidance defines an offline-first app as one that performs all, or a critical subset, of its core functions without internet access [S07-A1].
3. MDN's progressive-web-app guidance illustrates background operation: a message composed while offline is sent in the background once connectivity returns. This is general web guidance, illustrated with an email [S07-M1].
4. Google's web.dev UX guidance says that when a web app first loads, it must indicate whether it is ready for offline use. This is design guidance, not a measured outcome [S07-W1].

Dropped: the 2.6 billion people offline (S07-I1, ITU).

## S08 Free-shipping threshold banner (grocery delivery): development
Evidence sufficiency: **Partial.** The sources support the mechanism: in usability research, the promise of free shipping led shoppers to add items, and fees should be shown early. They also give grocery-specific context on online buying. There is no quantified abandonment rate for delivery costs and no measured effect on order value, so the banner's effect on this app's order value and abandonment is a hypothesis for an A/B test.

Facts:
1. NN/g recommends that significant delivery charges at least be acknowledged and estimated on the product page. This is a UX research firm's recommendation, not a measured effect [S08-N1].
2. In NN/g's usability research, the promise of free shipping frequently made shoppers add more items to their carts. This is a qualitative observation of behaviour in general e-commerce, not grocery-specific, and it does not establish an increase in order value or conversion for this app [S08-N2].
3. In a USDA survey, almost 2 in 10 (19.5%) of US people who do some of their household's grocery shopping had bought groceries online at least once in the last 30 days. This is about online grocery buying, not about delivery fees or banners [S08-A1].
4. The US Census Bureau's Q3 2026 estimate of e-commerce sales was 10.4% (±0.9%) higher than in Q3 2025. This covers all US retail e-commerce, not grocery [S08-U1].

Dropped: the extra-costs abandonment figures of 40% (S08-B3) and 55% (S08-B1), so Aditya's ruling on comparing them no longer applies; the 64% who look for shipping costs on the product page (S08-B2).

## S09 Buy now, pay later (mid-size retailer): held out
Evidence sufficiency: **Sufficient for usage and consumer-harm findings; no conversion evidence.** Usage, exposure, late fees and credit-reporting gaps come from federal or Federal Reserve sources, mostly 2020–2023 data. The objective's conversion and order-value lift has no permitted support, so it is a hypothesis for an experiment.

Facts:
1. In the Federal Reserve Board's 2023 survey, fourteen percent of people had used BNPL in the prior 12 months, up 2 percentage points from 2022. Use may have changed since [S09-F1].
2. About 64% of NY Fed survey respondents (June 2023) had ever been offered a BNPL option. Being offered BNPL is not the same as using it [S09-N1].
3. Among the five BNPL firms in the CFPB inquiry, 10.5% of unique users were charged at least one late fee in 2021, up from 7.8% in 2020. These are 2020–2021 figures [S09-C1].
4. The CFPB reported in January 2025 that lenders have typically not reported BNPL loans to the nationwide consumer reporting companies. Reporting practice may have changed since [S09-C2].

Dropped: none.

## S10 Marketplace photo reviews: held out
Evidence sufficiency: **Partial.** The sources strongly support authenticity and compliance risk (US rule, EU sweep, UK estimate). Evidence that shoppers read reviews is from 2016 and does not show that reviews raise conversion. Nothing is specific to photo reviews, so their effect on trust and conversion is a hypothesis.

Facts:
1. In a 2016 Pew survey, 82% of US adults said they at least sometimes read online ratings or reviews before buying something for the first time. This is a dated figure about reading reviews in general. It is not evidence that photo reviews raise conversion [S10-P1].
2. The US FTC's final rule prohibits selling or purchasing fake consumer reviews or testimonials. This is a federal rule that applies to US businesses [S10-F1].
3. In an EU sweep of 223 websites, authorities could not confirm on 144 that traders were doing enough to ensure reviews are authentic. This was a check of traders' measures, not a measured rate of fake reviews [S10-E1].
4. UK government research estimates that 11% to 15% of reviews in three common product categories are fake. This is a UK estimate for three categories, not photo reviews [S10-G1].

Dropped: the 270% higher purchase likelihood with five reviews (S10-S1, Spiegel Research Center); the 34% of sites without review-image upload (S10-B1, Baymard).
