# PARTIAL — NOT APPROVED

Run `r-20261220-052729-51ab` · scenario S04 · mode live
Stopped because: 1 unresolved critical issue(s) after the revision limit
Incomplete sections: none

These findings were not approved at Gate 2 and must not be used as a final brief.

## market
- [supported] M1: Automated detection found WCAG 2 failures on 95.9% of home pages in WebAIM's sample of the top one million websites. This measures the share of pages with at least one detected failure, not the share of failures. It does not cover store-builder storefronts, and automated tools miss some failures, so the true rate is likely higher.
- [supported] M2: The US Department of Justice guidance says a clean automated report does not mean a site is fully accessible. For this feature, a checker that shows a pass result could create false confidence, so the product should not market a pass as compliance.
- [hypothesis] M3: In a 2017 UK government test, 29% of deliberately created barriers were not picked up by any of 10 automated tools. The test used one page built by GDS, so it is an indication of tool limits, not a measure for store storefronts or for current tools.
- [supported] M4: Section508.gov states that automated scanners either produce many false positives or, when tuned to remove them, test only a small portion of requirements. A built-in checker therefore faces a trade-off between noise and coverage, which bears on how it should be positioned against standalone scanners (hypothesis: the same trade-off applies to a store-builder checker).
- [hypothesis] M5: Hypothesis: a checker built into the store builder could differentiate from standalone scanners by offering template-level fixes that apply across all of a merchant's storefront pages. None of the four sources tests or describes this approach.

## customer
- [supported] C1: Automated detection found WCAG 2 failures on 95.9% of home pages in the WebAIM Million sample. This measures the share of home pages with at least one detected failure. It does not measure shopper experience, and it covers general websites, not store-builder storefronts.
- [supported] C2: The WHO estimates 1.3 billion people experience significant disability, about 16% of the world's population. This is a global population figure. It does not tell us how many of these people shop online or use merchant storefronts.
- [supported] C3: The DOJ guidance warns that a passing automated report does not establish full accessibility. For this feature, a checker that shows a clean result could give merchants false assurance. This implication is our inference and is not stated in the source.
- [hypothesis] C4: Hypothesis: merchants may over-trust a passing checker score and stop testing, so shoppers with disabilities could still hit barriers on their storefronts. No source here measures this.
- [hypothesis] C5: Hypothesis: merchants may deprioritise accessibility fixes unless they see evidence of shopper demand or legal exposure. None of the three sources measures merchant motivation or willingness to act.

## risk
- [supported] K1: WebAIM reports that 95.9% of home pages had detected WCAG 2 failures. This is automated detection on home pages of the top million websites, not store-builder storefronts, and automated tools cannot detect all failures.
- [supported] K2: The US DOJ guidance says a clean automated report does not prove that a site is accessible. A built-in checker that reports a pass could therefore create false confidence for merchants.
- [supported] K3: In a UK government test of 10 tools on one deliberately inaccessible page built by GDS, 29% of the barriers were not picked up by any of the tools. This is one test on one page, so it does not give a miss rate for a store-builder checker.
- [supported] K4: Section508.gov states that automated scanners either produce many false positives or, when tuned to remove them, test only a small part of the requirements. This is a general trade-off the checker must manage, not a measured rate for this product.
- [supported] K5: The DOJ rule names WCAG 2.1 Level AA as the technical standard for state and local government web content and mobile apps. The rule covers government, not private online stores, so it does not set the legal standard for a merchant's storefront directly.
