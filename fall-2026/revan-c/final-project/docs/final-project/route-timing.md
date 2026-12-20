# Stablecoin route timing

Reminx uses static estimates from MIT DCI Money Map, revision `9d8894b248cbc07c9cbdbc4bf3b1117ac4b73d80`.
The [base methods](https://github.com/mit-dci/payments-dashboard/blob/9d8894b248cbc07c9cbdbc4bf3b1117ac4b73d80/public/data/crypto.json)
describe funding and network transfers. The [corridor data](https://github.com/mit-dci/payments-dashboard/blob/9d8894b248cbc07c9cbdbc4bf3b1117ac4b73d80/public/data/corridor-overrides.json)
describe local payouts. The [source calculator](https://github.com/mit-dci/payments-dashboard/blob/9d8894b248cbc07c9cbdbc4bf3b1117ac4b73d80/src/utils/costCalculator.ts#L187-L194)
accounts for a slower settlement step.

The [Go timing function](../../backend/internal/httpapi/timing.go) returns a summary and separate steps.
The comparison table and the Python agent use the same data. The quote ranking does not use duration.

- ACH funding takes an estimated 1–3 days. Add time for the network and payout.
- Debit card funding can be instant. The recipient may still wait for settlement.
- For example, Luno in Nigeria has an estimated payout time of 6–12 hours after arrival.
  Quidax has an estimated payout time of 30–60 minutes.
- If the source lacks a matching network time, omit that step. A payout label only covers the payout.
- These estimates are not live measurements or delivery guarantees. Codex did not verify them with providers.
