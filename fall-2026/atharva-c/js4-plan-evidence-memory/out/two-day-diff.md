# Two-day memory diff: v1 → v2

- v1: written by `run seeded-20261130-044216Z-of-run-20261123-185425Z` at 2026-11-30T04:42:16Z, from seeded-20261130-044216Z-of-run-20261123-185425Z (SEEDED)
- v2: written by `run run-20261130-044309Z` at 2026-11-30T04:43:25Z, adds run `run-20261130-044309Z` captured 2026-11-30T04:43:09Z
- Gap between the two observations: 2026-11-23T18:54:25Z → 2026-11-30T04:43:09Z

| | count |
| :--- | ---: |
| remembered in v1 | 400 |
| remembered in v2 | 422 |
| new uids (not in v1) | 22 |
| listed → not listed | 23 |
| listed in both, re-observed (new observed_at) | 377 |
| liveness facts added | 20 |
| **fresh is not true**: listed in v1, own page 404 now | 5 |

## Fresh is not true

Memory v1 said these were listed. Their own API pages returned 404 on Day 2.

- `affirm:8005408003` Staff Software Engineer, Backend (Search)
  - v1 listed: `True` from out/seeded-20261130-044216Z-of-run-20261123-185425Z/raw/02-affirm-a1.json @ 2026-11-23T18:54:25Z (seeded)
  - v2 listed: `False` from absent from out/run-20261130-044309Z/raw/02-affirm-a1.json @ 2026-11-30T04:43:09Z
  - v2 live: `gone` from GET https://boards-api.greenhouse.io/v1/boards/affirm/jobs/8005408003 -> 404 @ 2026-11-30T04:43:22Z
- `affirm:8012584003` Manager, Software Engineering (Identity)
  - v1 listed: `True` from out/seeded-20261130-044216Z-of-run-20261123-185425Z/raw/02-affirm-a1.json @ 2026-11-23T18:54:25Z (seeded)
  - v2 listed: `False` from absent from out/run-20261130-044309Z/raw/02-affirm-a1.json @ 2026-11-30T04:43:09Z
  - v2 live: `gone` from GET https://boards-api.greenhouse.io/v1/boards/affirm/jobs/8012584003 -> 404 @ 2026-11-30T04:43:24Z
- `affirm:8013700003` Product Support Specialist I (Merchant Care)
  - v1 listed: `True` from out/seeded-20261130-044216Z-of-run-20261123-185425Z/raw/02-affirm-a1.json @ 2026-11-23T18:54:25Z (seeded)
  - v2 listed: `False` from absent from out/run-20261130-044309Z/raw/02-affirm-a1.json @ 2026-11-30T04:43:09Z
  - v2 live: `gone` from GET https://boards-api.greenhouse.io/v1/boards/affirm/jobs/8013700003 -> 404 @ 2026-11-30T04:43:23Z
- `robinhood:8164943` Senior Software Engineer, Developer Experience (DevX)
  - v1 listed: `True` from out/seeded-20261130-044216Z-of-run-20261123-185425Z/raw/01-robinhood-a1.json @ 2026-11-23T18:54:25Z (seeded)
  - v2 listed: `False` from absent from out/run-20261130-044309Z/raw/01-robinhood-a1.json @ 2026-11-30T04:43:09Z
  - v2 live: `gone` from GET https://boards-api.greenhouse.io/v1/boards/robinhood/jobs/8164943 -> 404 @ 2026-11-30T04:43:23Z
- `robinhood:8402939` Senior Technical Recruiter, GenEng
  - v1 listed: `True` from out/seeded-20261130-044216Z-of-run-20261123-185425Z/raw/01-robinhood-a1.json @ 2026-11-23T18:54:25Z (seeded)
  - v2 listed: `False` from absent from out/run-20261130-044309Z/raw/01-robinhood-a1.json @ 2026-11-30T04:43:09Z
  - v2 live: `gone` from GET https://boards-api.greenhouse.io/v1/boards/robinhood/jobs/8402939 -> 404 @ 2026-11-30T04:43:25Z

## Listed → not listed (all)

- `affirm:7749580003` Staff Software Engineer (Continuous Integration) — live check: **not checked** (liveness budget); absent from list only
- `affirm:7749582003` Staff Software Engineer (Continuous Integration) — live check: **not checked** (liveness budget); absent from list only
- `affirm:7994549003` Compliance Lead, Testing — live check: **not checked** (liveness budget); absent from list only
- `affirm:8005406003` Staff Software Engineer, Backend (Search) — live check: **not checked** (liveness budget); absent from list only
- `affirm:8005408003` Staff Software Engineer, Backend (Search) — live check: gone (GET https://boards-api.greenhouse.io/v1/boards/affirm/jobs/8005408003 -> 404)
- `affirm:8012584003` Manager, Software Engineering (Identity) — live check: gone (GET https://boards-api.greenhouse.io/v1/boards/affirm/jobs/8012584003 -> 404)
- `affirm:8013700003` Product Support Specialist I (Merchant Care) — live check: gone (GET https://boards-api.greenhouse.io/v1/boards/affirm/jobs/8013700003 -> 404)
- `robinhood:7871254` Senior Software Developer, Kubernetes Compute — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8060600` Senior PM, International Trading — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8060703` Senior Compensation Analyst — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8083818` Senior Software Developer, Developer Experience (DevX) — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8164943` Senior Software Engineer, Developer Experience (DevX) — live check: gone (GET https://boards-api.greenhouse.io/v1/boards/robinhood/jobs/8164943 -> 404)
- `robinhood:8167971` Customer Care, Program Manager — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8189213` Crypto Onchain Attorney — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8240638` Product Designer, International — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8287392` Futures Risk Program Manager — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8303977` Clearing Operations Program Manager — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8304315` Customer Experience Associate — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8334429` Senior Software Engineer, AI Security — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8356278` Customer Experience Associate, Prediction Markets — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8367410` Futures Compliance Senior Specialist — live check: **not checked** (liveness budget); absent from list only
- `robinhood:8402939` Senior Technical Recruiter, GenEng — live check: gone (GET https://boards-api.greenhouse.io/v1/boards/robinhood/jobs/8402939 -> 404)
- `wealthfront:c90dc246-578c-42a0-a322-6400f47e97dc` Senior Data Scientist, Home Lending — live check: **not checked** (liveness budget); absent from list only

## New on Day 2 (all)

- `affirm:8199161003` Senior Software Engineer, Backend (Trust Infra) (Remote US) — A keep `False`, B keep `False`
- `affirm:8199163003` Senior Software Engineer, Backend (Trust Infra) (Remote Canada) — A keep `False`, B keep `False`
- `affirm:8200669003` Compensation Analyst I (Remote US) — A keep `False`, B keep `False`
- `affirm:8202736003` Affirm Bank Accounting Lead (Remote US) — A keep `False`, B keep `False`
- `affirm:8205833003` Capital Markets Specialist I (2027 Early Career Program) (New York, New York, United States) — A keep `False`, B keep `False`
- `affirm:8206173003` Internal Auditor I (2027 Early Career Program) (New York, New York, United States) — A keep `False`, B keep `False`
- `affirm:8207048003` Senior Counsel Marketing (Remote US) — A keep `False`, B keep `False`
- `robinhood:7950769` Senior Full Stack Engineer, Credit Cards & Banking (Bellevue, WA; Menlo Park, CA; New York, NY) — A keep `False`, B keep `False`
- `robinhood:8211366` Social Media Manager, Brand & Influencers (Menlo Park, CA; New York, NY) — A keep `False`, B keep `False`
- `robinhood:8331424` Crypto Compliance Lead, DeFi (Menlo Park, CA; New York, NY) — A keep `False`, B keep `False`
- `robinhood:8346570` Creative Director, Brand (Art) (Menlo Park, CA; New York, NY) — A keep `False`, B keep `False`
- `robinhood:8346575` Creative Director, Brand (Copy) (Menlo Park, CA; New York, NY) — A keep `False`, B keep `False`
- `robinhood:8346658` Senior Product Manager, Brokerage Platform (Chicago, IL; Menlo Park, CA; New York, NY) — A keep `False`, B keep `False`
- `robinhood:8355577` Software Engineer, Web, Government Products (Menlo Park, CA; New York, NY) — A keep `True`, B keep `True`
- `robinhood:8355584` Senior Software Engineer, Full Stack, Government Products (Menlo Park, CA; New York, NY) — A keep `False`, B keep `False`
- `robinhood:8355591` Software Engineer, Full Stack, Government Products (Menlo Park, CA; New York, NY) — A keep `False`, B keep `True`
- `robinhood:8375545` Sourcing Manager (Chicago, IL; Menlo Park, CA; New York, NY) — A keep `False`, B keep `False`
- `robinhood:8381244` Staff Software Engineer, Customer Care Platforms (SupportX & Agentic Systems) (Menlo Park, CA) — A keep `False`, B keep `False`
- `robinhood:8402660` Manager of Crypto Accounting (Chicago, IL; Menlo Park, CA; New York, NY) — A keep `False`, B keep `False`
- `robinhood:8404511` Finance & Strategy Senior Manager (Menlo Park, CA) — A keep `False`, B keep `False`
- `robinhood:8411973` Senior Performance Marketing Manager (Menlo Park, CA; New York, NY) — A keep `False`, B keep `False`
- `robinhood:8412800` Staff Software Engineer, Observability (Menlo Park, CA) — A keep `False`, B keep `False`

## Example: one remembered posting, every fact with its source

```json
{
  "affirm:7749755003": {
    "a_keep": {
      "observed_at": "2026-11-30T04:43:09Z",
      "source": "notes/notes.json v4 (rules-v1.2)",
      "value": true
    },
    "ats": "greenhouse",
    "b_keep": {
      "observed_at": "2026-11-30T04:43:09Z",
      "source": "notes/notes.json v4 (title-loc-v1)",
      "value": false
    },
    "board": "affirm",
    "first_listed": {
      "observed_at": "2026-11-23T18:54:25Z",
      "seeded": true,
      "source": "out/seeded-20261130-044216Z-of-run-20261123-185425Z/raw/02-affirm-a1.json",
      "value": "2026-11-23T18:54:25Z"
    },
    "id": "7749755003",
    "listed": {
      "observed_at": "2026-11-30T04:43:09Z",
      "source": "out/run-20261130-044309Z/raw/02-affirm-a1.json",
      "value": true
    },
    "live": {
      "observed_at": "2026-11-30T04:43:11Z",
      "source": "GET https://boards-api.greenhouse.io/v1/boards/affirm/jobs/7749755003 -> 200",
      "value": "live",
      "verified": true
    },
    "location": {
      "observed_at": "2026-11-30T04:43:09Z",
      "source": "out/run-20261130-044309Z/raw/02-affirm-a1.json",
      "value": "Remote US",
      "verified": true
    },
    "pay": {
      "observed_at": "2026-11-30T04:43:09Z",
      "quote": "$165,000 - $225,000 ",
      "source": "out/run-20261130-044309Z/raw/02-affirm-a1.json",
      "value": {
        "max": 225000,
        "min": 165000
      },
      "verified": true
    },
    "sponsorship": {
      "observed_at": "2026-11-30T04:43:09Z",
      "quote": null,
      "source": "out/run-20261130-044309Z/raw/02-affirm-a1.json",
      "value": "not stated",
      "verified": true
    },
    "title": {
      "observed_at": "2026-11-30T04:43:09Z",
      "source": "out/run-20261130-044309Z/raw/02-affirm-a1.json",
      "value": "Software Engineer II, Fullstack (Capital Orchestration)"
    }
  }
}
```

