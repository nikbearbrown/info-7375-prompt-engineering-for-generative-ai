# Demo Run Prediction

## 1. Expected failure

I expect the ledger consumer to book some provider webhooks more than once. The payments API should continue working, but the ledger will contain duplicate transactions.

## 2. Expected cause

I expect the ledger consumer to be running with the non-idempotent `LEDGER_HANDLER=naive` setting. When the provider sends the same webhook again because it did not receive an acknowledgement, the receiver queues it again. The ledger consumer processes the repeated event without checking its event ID and books it again.

## 3. Expected symptoms

I expect the money check to find duplicate events and show that our ledger is ahead of the provider. The ledger may still balance internally because each duplicate posting has matching debit and credit entries. Payments and refunds should mostly continue working. I expect a `MoneyCheckFailed` alert.

## 4. Independent detection

I will use the money check to compare the ledger against the provider. I will also check recent deployments, consumer logs and traces. I expect to find the same event ID posted at different Kafka offsets and multiple ledger transactions for that event.

## 5. Expected recovery

I expect the correct first step to be rolling back the ledger consumer to the idempotent handler. After that, the existing duplicate postings will still need to be repaired. I expect Klaxon to prepare a repair plan with compensating reversal entries. I will review and approve the repair separately, then run the money check again to confirm all five invariants pass.

## 6. Same or different from December 3

I expect the main failure and recovery process to be similar to the December 3 run: duplicate webhook deliveries, a non-idempotent ledger handler, a rollback and a separate financial repair. The exact number of duplicate events, transaction IDs and amount of money affected will probably be different because this is a fresh run with new data. I also expect to review the repair plan separately rather than assuming that the rollback fixes the existing ledger damage.
