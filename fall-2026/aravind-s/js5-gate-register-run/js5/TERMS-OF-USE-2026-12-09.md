# The three boards' terms, read 2026-12-09

The outside review's finding 10: nobody had read the job boards' terms of use. On 2026-12-09 a Claude Code web-fetch
subagent read each provider's public API documentation and its terms page. It sent no personal data and only
fetched public pages. Below is its report, condensed by Claude Code. Quotes are the subagent's, each under 15 words;
everything else is paraphrase.

| Provider | Pages read (HTTP 200) | What the API docs say | What the terms page says |
|---|---|---|---|
| Ashby | developers.ashbyhq.com/docs/public-job-posting-api; ashbyhq.com/terms ("Ashby Customer Terms of Service", updated 2025-09-29) | the endpoint lists an organization's published postings, for careers pages; no key in the example; no rate limit or caching rule stated; unlisted postings "should only be available via direct link" | governs Ashby's paying customers: no getting around security, no overburdening the service, no competing product. Silent on public readers of the posting API, scraping and bots |
| Greenhouse | docs.greenhouse.io/job-board.html (redirected from developers.greenhouse.io); greenhouse.com/legal (a hub); greenhouse.com/master-subscription-agreement (updated 2026-02-01; the second part seen only as a summary) | the list endpoint needs no auth (only applying does); "Requests may be rate limited for security and traffic reasons", with no number; no caching rule | the agreement governs customers with an order form; its API-usage and fair-use clauses are about customers. It does not say whether they reach the public, unauthenticated job board API |
| Lever | github.com/lever/postings-api; lever.co/legal/terms-of-service (updated 2023-08-25) | the API is "designed to help you create a job site"; GET needs no key; the only rate limit stated is for applying (two per second); the docs state "These jobs may be scraped by third parties." | governs customers and users of Lever's website: no reverse engineering, competitors barred. Silent on public readers of the postings API |

## What this changes, and what it does not

- **Found:** none of the three terms pages addresses an unauthenticated reader of the public posting endpoints. The
  docs of all three describe those endpoints as public, need no key to read them, and set no reading limit that the
  agent's once-or-twice-a-day reading of a fixed allow-list comes near. Lever's docs say outright that its postings
  may be read by third parties.
- **Against the docs, checked by Claude Code:** Ashby asks that unlisted postings stay behind a direct link. The agent
  already reads Ashby's `isListed` (`job_agent/search.py`); in the day-2 saved answer, 0 of OpenAI's 881 postings
  were unlisted.
- **Still not checked:** the providers' other legal pages (AI terms, product terms, developer sandbox terms), the
  second half of Greenhouse's agreement word for word, robots.txt on any host, and each employer's own terms. This is
  a reading by a model, not legal advice; whether the reading is allowed stays a "Not checked" item in the sign-off,
  narrowed to these gaps.
