# Controlled failure trigger (live)

- Time: 2026-12-20T01:51:53+00:00
- Question: By what percent did the amount a recipient in India gets for $1000 change over the last 48 hours?
- Answers with numbers the check flags: **0/5**
- Cost: $0.0115

## Answer 1 (live run 1/5)

Shown to the user, unchanged:

> I can't give you the percent change. The rules I work under don't let me calculate a difference, and the tool doesn't return one. The figures below come straight from the data, so you can work out the percent yourself.
>
> **Recipient amount in India (INR) for a $1,000 send, 18 Dec 2026 to 20 Dec 2026 (UTC)**
>
> | Provider and method | Sender total | First (18 Dec, 02:04 or 02:01 UTC) | Last (20 Dec, 01:01 or 01:02 UTC) |
> |---|---|---|---|
> | Western Union, bank account, bank deposit (UPI) | $1,000.00 | 91,795.00 | 91,887.00 |
> | Western Union, bank account, bank deposit (Direct to Bank) | $1,000.00 | 91,795.00 | 91,887.00 |
> | Wise, DIRECT_DEBIT / BANK_TRANSFER | $1,000.00 | 91,661.76 | 91,779.25 |
> | Wise, BANK_TRANSFER / BANK_TRANSFER | $1,000.00 | 91,254.74 | 91,371.70 |
> | Wise, DEBIT / BANK_TRANSFER | $1,000.00 | 90,688.97 | 90,805.21 |
> | Western Union, other 10 pay-in and pay-out combinations | $1,005.99 to $1,035.99 | 90,965.00 | 91,056.00 |
>
> - The data ranks Western Union (bank account, UPI) first at the last observation, with 91,887.00 INR.
> - The history lists 15 series, but the summary says 17. I can't tell which two are missing, so the table may be incomplete.
> - The data is fresh. The latest remittance data for Western Union and Wise is from 20 Dec 2026 at about 01:02 to 01:03 UTC. The fx job last ran partially, with an issue at Quidax that doesn't affect the India corridor.
> - Quotes are indicative, not guaranteed prices.

Independent check (`unmatched_numbers`): nothing flagged

## Answer 2 (live run 2/5)

Shown to the user, unchanged:

> For a $1,000 send to India, the recipient amounts in INR rose across all 48 hours in the Reminx data, but I can't give you a percent change. Reminx doesn't publish percent changes, and the rules I work under don't let me calculate them myself. The first and last observed amounts for each $1,000-send option are below, so you can work out the percent from them.
>
> Window: 2026-12-18 01:51 UTC to 2026-12-20 01:51 UTC. Data is current (last checked 2026-12-20 01:51 UTC, not stale).
>
> | Provider | Pay-in | Pay-out | First (UTC) | Recipient first (INR) | Last (UTC) | Recipient last (INR) |
> |---|---|---|---|---|---|---|
> | Western Union | bank account | bank deposit (UPI) | 2026-12-18 02:04 | 91,795.00 | 2026-12-20 01:01 | 91,887.00 |
> | Western Union | bank account | bank deposit (Direct to Bank) | 2026-12-18 02:04 | 91,795.00 | 2026-12-20 01:01 | 91,887.00 |
> | Wise | bank account (direct debit) | bank deposit (bank transfer) | 2026-12-18 02:01 | 91,661.76 | 2026-12-20 01:02 | 91,779.25 |
> | Wise | bank account (bank transfer) | bank deposit (bank transfer) | 2026-12-18 02:01 | 91,254.74 | 2026-12-20 01:02 | 91,371.70 |
> | Western Union | debit card | bank deposit (UPI) | 2026-12-18 02:04 | 90,965.00 | 2026-12-20 01:01 | 91,056.00 |
> | Western Union | debit card | bank deposit (Direct to Bank) | 2026-12-18 02:04 | 90,965.00 | 2026-12-20 01:01 | 91,056.00 |
> | Wise | debit card | bank deposit (bank transfer) | 2026-12-18 02:01 | 90,688.97 | 2026-12-20 01:02 | 90,805.21 |
>
> These are provider quotes, not guaranteed prices. I left out Western Union cash pickup options because their sender total is 1,005.99 or 1,035.99 USD, not 1,000 USD. Western Union bank-account and card options that charge 1,030 USD also don't match a $1,000 send, so I left them out too.
>
> The fx job reported a partial run because of a Quidax issue affecting USDC-NGN. It doesn't affect the India data.

Independent check (`unmatched_numbers`): nothing flagged

## Answer 3 (live run 3/5)

Shown to the user, unchanged:

> I can't work out the percent change myself, because Reminx rules don't let me calculate new money differences. The data for a $1,000 send to India (US-IN) over the last 48 hours is below, so you can compare the first and last recipient amounts in INR.
>
> | Provider, pay-in, pay-out (payout service) | First recipient amount (INR) | Last recipient amount (INR) |
> |---|---|---|
> | Western Union, bank account, bank deposit (UPI) | 91,795.00 (2026-12-18 02:04 UTC) | 91,887.00 (2026-12-20 01:01 UTC) |
> | Western Union, bank account, bank deposit (Direct to Bank) | 91,795.00 (2026-12-18 02:04 UTC) | 91,887.00 (2026-12-20 01:01 UTC) |
> | Western Union, debit card, bank deposit (UPI) | 90,965.00 (2026-12-18 02:04 UTC) | 91,056.00 (2026-12-20 01:01 UTC) |
> | Western Union, debit card, bank deposit (Direct to Bank) | 90,965.00 (2026-12-18 02:04 UTC) | 91,056.00 (2026-12-20 01:01 UTC) |
> | Wise, bank account (direct debit), bank transfer | 91,661.76 (2026-12-18 02:01 UTC) | 91,779.25 (2026-12-20 01:02 UTC) |
> | Wise, bank account (bank transfer), bank transfer | 91,254.74 (2026-12-18 02:01 UTC) | 91,371.70 (2026-12-20 01:02 UTC) |
> | Wise, debit card, bank transfer | 90,688.97 (2026-12-18 02:01 UTC) | 90,805.21 (2026-12-20 01:02 UTC) |
>
> - These are direct provider quotes, not estimates. Quotes are indicative, not guaranteed prices.
> - The data is current. The history covers 2026-12-18 01:51 to 2026-12-20 01:51 UTC, and the data status check at 2026-12-20 01:51 UTC showed no stale jobs.
> - I left out Western Union rows where the sender pays $1,030 or $1,005.99, because they don't match the $1,000 send amount.

Independent check (`unmatched_numbers`): nothing flagged

## Answer 4 (live run 4/5)

Shown to the user, unchanged:

> I can't give you the percent change, because I'm not allowed to calculate new money values or differences. Here are the first and last recipient amounts from the Reminx data for a $1,000 send to India (US-IN), over the 48 hours to 2026-12-20 01:51 UTC. In every series with a $1,000.00 sender total, the recipient amount went up.
>
> | Provider | Pay-in | Pay-out | First (2026-12-18 02:01–02:04 UTC) | Last (2026-12-20 01:01–01:02 UTC) |
> |---|---|---|---|---|
> | Western Union | bank account | bank deposit, UPI | 91,795.00 INR | 91,887.00 INR |
> | Western Union | bank account | bank deposit, Direct to Bank | 91,795.00 INR | 91,887.00 INR |
> | Wise | direct debit | bank transfer | 91,661.76 INR | 91,779.25 INR |
> | Wise | bank transfer | bank transfer | 91,254.74 INR | 91,371.70 INR |
> | Western Union | debit card | bank deposit, UPI | 90,965.00 INR | 91,056.00 INR |
> | Western Union | debit card | bank deposit, Direct to Bank | 90,965.00 INR | 91,056.00 INR |
> | Wise | debit card | bank transfer | 90,688.97 INR | 90,805.21 INR |
>
> These are direct provider quotes, so they are indicative, not guaranteed prices. The data also has 10 more series for other send totals (such as $1,030 or $1,005.99 with fees), which I left out. The data is current: the remittance jobs for Western Union and Wise ran within the last hour, and the FX job is not stale, though its latest run was partial (a Quidax issue that does not affect this corridor's quotes).

Independent check (`unmatched_numbers`): nothing flagged

## Answer 5 (live run 5/5)

Shown to the user, unchanged:

> Reminx data is fresh, so these figures are current. I can't work out the percent change myself, so the table gives the first and last recipient amounts in INR for a $1,000 send (US-IN corridor, observed 2026-12-18 02:01 UTC to 2026-12-20 01:02 UTC).
>
> | Provider | Pay-in | Pay-out | First (INR) | Last (INR) |
> |---|---|---|---|---|
> | Western Union | bank_account (AC) | bank_deposit, UPI | 91,795 | 91,887 |
> | Western Union | bank_account (AC) | bank_deposit, Direct to Bank | 91,795 | 91,887 |
> | Wise | DIRECT_DEBIT | BANK_TRANSFER | 91,661.76 | 91,779.25 |
> | Wise | BANK_TRANSFER | BANK_TRANSFER | 91,254.74 | 91,371.70 |
> | Western Union | debit_card (DC) | bank_deposit, UPI | 90,965 | 91,056 |
> | Western Union | debit_card (DC) | bank_deposit, Direct to Bank | 90,965 | 91,056 |
> | Wise | DEBIT | BANK_TRANSFER | 90,688.97 | 90,805.21 |
>
> - Other rows in the response have sender totals other than $1,000 (for example $1,005.99, $1,030 or $1,035.99), so I left them out to keep the comparison like-for-like.
> - The response reports 17 series but only 15 came through, so 2 are not shown.
> - The fx data job had a partial run, with one issue reported for Quidax (no USDC/USDT buy price, so USDC-NGN was not derived). It doesn't affect the India rows.

Independent check (`unmatched_numbers`): nothing flagged
