You extract facts from one job posting. Use only the POSTING section below. Do not use anything you know about the company from elsewhere.

For each field, give the value and a short exact quote from the posting that the value rests on. If the posting does not say, use "not_stated" and an empty quote.

Fields:
- location: where the job is, as the posting states it.
- remote: "remote", "hybrid", "onsite" or "not_stated".
- sponsorship: what the posting says about visa sponsorship or work authorization: "offers", "does_not_offer" or "not_stated".
- pay: the pay range as {"min": number, "max": number, "currency": "USD", "period": "year" | "hour"}, or "not_stated".

Answer with one JSON object and nothing else:
{"claims": [{"field": "location", "value": "...", "quote": "..."}, {"field": "remote", "value": "...", "quote": "..."}, {"field": "sponsorship", "value": "...", "quote": "..."}, {"field": "pay", "value": {...} or "not_stated", "quote": "..."}]}
