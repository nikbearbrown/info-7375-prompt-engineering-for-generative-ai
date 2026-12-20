# 1. Brief

Next: [data boundary](02-data-boundary.md) · Packet index: [README](README.md)

## The need

A person who sends money from the United States to another country cannot easily see how much the
recipient will get from each provider and method. Fees and exchange-rate markups are in different places.
Quotes change during the day. Stablecoin routes add more steps (on-ramp, network fee, exchange bid, off-ramp).

Reminx collects timestamped, indicative quotes and compares them. The agent answers questions such as
"Cheapest way to send $200 to the Philippines?" from Reminx data only.
Source: [product design, section 1](../../../REMINX_PRODUCT_DESIGN.md).

## Who owns it

Revan C. owns the project.
The owner approves each source, each deployment, each paid model run and each price alert.

## Who is affected

| Who | How |
|---|---|
| A person who asks a question (sender) | Gets an indicative comparison. A wrong number can make them pick a more expensive provider. |
| The recipient | Receives less money if the sender picks badly. The recipient never uses Reminx. |
| Providers (Wise, Western Union, exchanges) | Their public quote endpoints are called each hour. A wrong comparison can misrepresent them. |
| The owner | Pays for the Claude API, Railway and the Telegram bot. Is responsible for each sent message. |

## What success looks like

These are the targets. The [evidence](07-evidence.md) file says which were met.

1. Every money value in an answer comes from a tool result, or the answer shows a warning.
2. The agent refuses or asks when a question is outside its data (unsupported corridor, missing amount, a request to send money).
3. No model call happens before a person approves the question. No alert message goes out before a person approves the exact proposal.
4. A stranger can run the tests and the seeded demo from a fresh clone with no account and no key.

## What it is not for

- It does not send, hold or exchange money. It has no payment, wallet, custody or trading function.
- It does not give investment or financial advice and does not predict prices.
- Quotes are indicative. They are not locked or executable prices.
- The comparison needs no personal identifiers. Users should keep personal details out of free text.

## When it would be inappropriate

- When a person must have an exact, guaranteed amount (for example a legal or medical payment with a deadline). Reminx data can be up to two hours old.
- When the sources' terms of use do not permit automated collection. See [data boundary](02-data-boundary.md).
- For corridors or amounts outside the 10 corridors and 9 amounts that Reminx collects. The agent must refuse these.
- As a public service without the owner's spend and rate limits.

## Change since the October pitch

I started with one question about sending money to Mexico. I expanded the comparison to Mexico and nine more destinations and added payout history so I could track how the same transfer changed over time. [Configuration](../../../ingestion/src/config.ts) · [History chart](../../../web/src/components/HistoryChart.tsx)

The [October pitch](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/revan-c/final-project-film/PROJECT-BRIEF.md) called the project Remnix. It proposed a Mexico-only calculator using Money Map data, FastAPI and two Claude tools. Reminx now collects its own quotes across ten US corridors. A Go API calculates comparisons, a Python agent queries five read tools, and the web dashboard shows quotes, bank ranges and estimated stablecoin routes. The terminal can propose a price alert. A person controls whether it is saved. The number check detects many unsupported values but cannot prove that a number belongs to the right row.
