# Decision brief: One-page checkout (S01)

*Approved at Gate 2 by ChatGPT on 2026-12-20T21:48:39+00:00 · run `r-20261220-214822-b40a` · mode **mock** · model `mock-fixtures-v1` · approved sha256 `245835556ed3f639e0c8c649838704ed017d93ae2fdfe99f223c97794f89ccb2`*

> **MOCK: not a model output.** Deterministic fixtures, shown to demonstrate workflow behaviour.

```text
DECISION BRIEF · S01 One-page checkout
Feature: Replace the multi-step checkout of an existing online shoe store with a one-page checkout.
Objective: Raise checkout completion (reduce checkout abandonment) without hurting average order value.
MOCK: not a model output. Produced by deterministic fixtures to show workflow behaviour.

Summary:
  12 findings: 9 supported by a verified quote, 3 labelled as hypotheses or unverified.
  Top risk R1 (score 12): Users do not adopt the feature
  Top risk R2 (score 10): The change hurts an existing metric
  Test first (E1): The feature improves the objective metric — metric Objective metric (e.g. completion rate), threshold +2 percentage points, p < 0.05.

MARKET FINDINGS:
  [supported] M1: Eurostat (European Commission) reports: Additionally, 12% encountered issues related to the ’website either difficult to use or worked unsatisfactorily’ — S01-E1: "Additionally, 12% encountered issues related to the ’website either difficult to use or worked unsatisfactorily’"
  [supported] M2: Nielsen Norman Group reports: 78% one-try submissions in forms compliant with usability guidelines versus only 42% one-try submissions in forms violating them — S01-N2: "78% one-try submissions in forms compliant with usability guidelines versus only 42% one-try submissions in forms violating them"
  [supported] M3: web.dev (Google) reports: users are more likely to abandon forms that look long, that are complex, and without a sense of direction. — S01-W1: "users are more likely to abandon forms that look long, that are complex, and without a sense of direction."
  [hypothesis] M4: Assumption to test: the market effect holds for this product's users.
  [unknown] No first-party market data for this product.

CUSTOMER FINDINGS:
  [supported] C1: Eurostat (European Commission) reports: Additionally, 12% encountered issues related to the ’website either difficult to use or worked unsatisfactorily’ — S01-E1: "Additionally, 12% encountered issues related to the ’website either difficult to use or worked unsatisfactorily’"
  [supported] C2: Nielsen Norman Group reports: 78% one-try submissions in forms compliant with usability guidelines versus only 42% one-try submissions in forms violating them — S01-N2: "78% one-try submissions in forms compliant with usability guidelines versus only 42% one-try submissions in forms violating them"
  [supported] C3: web.dev (Google) reports: users are more likely to abandon forms that look long, that are complex, and without a sense of direction. — S01-W1: "users are more likely to abandon forms that look long, that are complex, and without a sense of direction."
  [hypothesis] C4: Assumption to test: the customer effect holds for this product's users.
  [unknown] No first-party customer data for this product.

RISK FINDINGS:
  [supported] K1: Eurostat (European Commission) reports: Additionally, 12% encountered issues related to the ’website either difficult to use or worked unsatisfactorily’ — S01-E1: "Additionally, 12% encountered issues related to the ’website either difficult to use or worked unsatisfactorily’"
  [supported] K2: Nielsen Norman Group reports: 78% one-try submissions in forms compliant with usability guidelines versus only 42% one-try submissions in forms violating them — S01-N2: "78% one-try submissions in forms compliant with usability guidelines versus only 42% one-try submissions in forms violating them"
  [supported] K3: web.dev (Google) reports: users are more likely to abandon forms that look long, that are complex, and without a sense of direction. — S01-W1: "users are more likely to abandon forms that look long, that are complex, and without a sense of direction."
  [hypothesis] K4: Assumption to test: the risk effect holds for this product's users.
  [unknown] No first-party risk data for this product.

RISKS (score = likelihood × impact; judgement, not probability):
  R1 score 12: Users do not adopt the feature | signal: Low usage in week 1 | mitigation: Stage the rollout
  R2 score 10: The change hurts an existing metric | signal: Drop in the guardrail metric | mitigation: Guardrail metric with a rollback rule

EXPERIMENTS:
  E1: The feature improves the objective metric | method: 50/50 A/B test | cohort: New sessions, 2 weeks | metric: Objective metric (e.g. completion rate) | threshold: +2 percentage points, p < 0.05 | decision rule: Ship to 100% only if threshold met and guardrail flat

This brief supports a decision; it does not make one. The build/no-build decision stays with the PM.
```

## Sources

- **S01-E1** Eurostat (European Commission), *E-commerce statistics for individuals - Statistics Explained - Eurostat*, <https://ec.europa.eu/eurostat/statistics-explained/index.php?title=E-commerce_statistics_for_individuals> (accessed 2026-12-19): "Additionally, 12% encountered issues related to the ’website either difficult to use or worked unsatisfactorily’" *Caveat: All online purchases by EU internet users; a website-usability problem rate, not a checkout-abandonment rate, and not US or shoe retail.*<br>Credit: Source: Eurostat (European Commission), licensed under CC BY 4.0.<br>Licence: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)
- **S01-N2** Nielsen Norman Group, *Website Forms Usability: Top 10 Recommendations - NN/G*, <https://www.nngroup.com/articles/web-form-design/> (accessed 2026-12-19): "78% one-try submissions in forms compliant with usability guidelines versus only 42% one-try submissions in forms violating them" *Caveat: Web forms in general, measured as one-try submission success; not checkout completion or conversion.*<br>Credit: Kathryn Whitenton, Nielsen Norman Group, 2016-05-01.<br>Licence: Quotation permitted with proper citation and a link to the original (NN/g terms)
- **S01-W1** web.dev (Google), *Payment and address form best practices | web.dev*, <https://web.dev/articles/payment-and-address-form-best-practices> (accessed 2026-12-19): "users are more likely to abandon forms that look long, that are complex, and without a sense of direction." *Caveat: General form-design guidance from Google's web.dev; no measured effect size.*<br>Credit: Sam Dutton, web.dev (Google), licensed under CC BY 4.0.<br>Licence: CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)
- **S01-G1** GOV.UK Service Manual (UK Government Digital Service), *Structuring forms - Service Manual - GOV.UK*, <https://www.gov.uk/service-manual/design/form-structure> (accessed 2026-12-19): "Start by splitting the form across multiple pages with each page containing just one thing" *Caveat: UK government service design guidance, not e-commerce; it argues for one thing per page, which cuts against a single-page checkout.*<br>Credit: Contains public sector information licensed under the Open Government Licence v3.0.<br>Licence: Open Government Licence v3.0 (https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/)
