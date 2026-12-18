# Controlled Failure — Prediction

## 1. Expected failure

I expect the ledger consumer to process the same provider webhook more than once. This could cause duplicate transactions to be recorded in the ledger even though the provider only recorded one payment.

## 2. Expected cause

The likely cause is that the ledger consumer is not correctly checking whether a provider event has already been processed. When the provider retries a webhook, the receiver may put the same event into Kafka again. Without proper event-ID deduplication, the ledger consumer could book it a second time.

## 3. Expected symptoms

The payments API may continue working normally, so customers might not notice an immediate problem. However, the ledger could show more money than the provider because of duplicate postings.

The ledger may still balance internally because each duplicate transaction contains both debit and credit entries. The difference would appear when comparing the ledger against the provider.

I expect the money check to report a failure in `posted_exactly_once` and `matches_provider`, potentially triggering `MoneyCheckFailed`.

## 4. Independent detection

I would use the money check to compare provider events with ledger transactions. I would also inspect consumer logs and traces to identify whether the same event ID was processed at different Kafka offsets.

The important confirmation would be finding one provider event associated with multiple ledger transactions.

## 5. Expected recovery

First, restore the ledger consumer to its idempotent handler so that repeated events are not booked again.

Next, identify the duplicate ledger transactions and prepare compensating reversal entries. Since these are financial ledger writes, they must be reviewed and approved before execution.

Finally, run the money check again and confirm that every provider event is posted exactly once, the ledger remains balanced, and the ledger matches the provider.
