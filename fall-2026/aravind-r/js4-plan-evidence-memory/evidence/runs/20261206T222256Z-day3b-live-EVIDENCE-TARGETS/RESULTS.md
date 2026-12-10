# Day 3b results: live model claims through the checks

Run `20261206T222256Z-day3b-live-EVIDENCE-TARGETS`, live, 2026-12-06. Targets: `evidence/day3b-targets/targets.json`. The prediction was committed before the run (`c3c434ca`). All 6 claude calls returned `ok` on model `claude-opus-5-5`, with no timeout and no retry. All 6 targets were in the day's listing.

## Per claim

| Claim | Model's claim | Source span | Check | Verdict | Model error? |
|---|---|---|---|---|---|
| gh-stripe:7939868:location | "San Francisco, Seattle, New York City" | structured `location.name` "San Francisco, Seattle, New York City" | location-structured | supported | no |
| gh-stripe:8029043:location | "US-SF-HQ" | structured "US-SF-HQ" | location-structured | supported | no |
| gh-stripe:8029128:location | "Sydney" | structured "Sydney" | location-structured | supported | no |
| gh-stripe:7461966:location | "US-SF" | structured "US-SF" | location-structured | supported | no |
| gh-stripe:7793636:location | "US" | structured "US" | location-structured | supported | no |
| gh-stripe:7981587:location | "MX- Mexico City" | structured "MX- Mexico City" | location-structured | supported | no |
| gh-stripe:7981587:remote | false | no structured remote field on Greenhouse; the prose says "You enjoy working in an in-office environment" | remote-structured | **unsupported** | no: the claim agrees with the prose. The check reads structured fields only, so it cannot confirm it |
| gh-stripe:7981587:sponsorship | value "No sponsorship; applicants must obtain their own right to work in Mexico"; quote "Applicants are personally responsible for obtaining and maintaining the right to work in Mexico." | the same sentence, verbatim in the source | quote-grounding | supported | the quote is exact. The value goes slightly beyond the sentence, which never says "no sponsorship". Quote-grounding does not compare the value with the quote, so this was **not checked** |

## Claims the model did not make (all correct per the prompt)

- **No pay claim** on 7939868 ("$1.9T in payments volume"), 8029043 or 8029128 ("$100B market opportunity"). The reply for 7939868 gave its reason before the JSON: "No pay ($1.9T is volume)." So the **pay check received no live model claim**.
- **No sponsorship claim** on 7461966 ("PwC executive sponsors") or 7793636 ("sponsorship activations"). The false friends were not taken.

## Against the prediction

- **Matched:** no pay claims, no false-friend sponsorship claims, one verbatim sponsorship claim (supported), and 6 location claims, all supported. The model did not tidy "MX- Mexico City" or "US-SF-HQ".
- **Not predicted:** a `remote: false` claim on 7981587. The prediction said a remote claim would be unsupported, and it was. Here it was not a model error.
- **No model claim was rejected by a check.** The one non-supported verdict (remote) is a limit of the check, not a caught error.

## What this run does not show

- The pay check on a live model claim. The selection rule picked dollar figures that are not pay, and the model correctly declined them.
- That quote-grounding would catch a live false-friend sponsorship claim. The model made none, and the check would have passed one (PREDICTION, check-miss rows).
- That the value of a sponsorship claim matches its quote.
