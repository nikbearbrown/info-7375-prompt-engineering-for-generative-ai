# M1 demo and SQL proof

Date: 2026-12-16. Database: Railway `reminx_dev` (development). The production database `reminx` is empty and was not touched.

How to repeat it (tunnel open, `DATABASE_URL` → `reminx_dev`):
```bash
scripts/m1-demo.sh
```
The script makes **no provider calls**. It runs fixture jobs only, then the read-only proof `database/proofs/m1-proof.sql`. It refuses any database other than `reminx_dev`.

## 1. M1 acceptance criteria (design §6.6)

| Criterion | Evidence | Result |
|---|---|---|
| One approved live provider returns a usable quote and inserts it | Live runs 2026-12-16: Wise 5 rows, WU 12 rows (all `quality_status = ok`); also fx 28 rows, network-fees 8 rows. Sample record: section 3, P11. | Met |
| Two distinct runs preserve history | Section 2: two fixture runs per job. P3: every table has rows from ≥ 2 runs. P4: one request key has rows from 4 runs (3 fixture + 1 live). | Met (fixture). One live run per job so far; hourly cron (M2) adds more. |
| Reprocessing the same run/request/variant creates no duplicate | Section 2, step 4: same run ID → `stored 0`. P5: 0 duplicate groups in all 4 tables. Tests: `runner.test.ts` "retrying the same run ID inserts no duplicates"; same test in `fx.test.ts` and `network-fees.test.ts`. | Met |
| Invalid payload has a tested outcome | `core.test.ts` "malformed JSON is invalid_payload"; `wise.test.ts` "a broken shape is invalid_payload"; `fx.test.ts` "an empty book is rejected". | Met |
| Timeout | `core.test.ts` "no answer in time is a timeout"; "a wait past the deadline stops with deadline_exceeded". | Met |
| Throttling | `core.test.ts` "Retry-After sets the minimum wait"; `runner.test.ts` "throttling is retried, then succeeds". | Met |
| Unsupported route | `runner.test.ts` "a route with no data fails that task; the run is partial and continues". | Met |
| DB failure | `runner.test.ts` "a database failure rolls back the task and fails the run". | Met |
| Block (403 / HTML) | `core.test.ts` "an HTML page is treated as a block, never parsed"; `runner.test.ts` "a block stops the provider for the rest of the run"; `fx.test.ts` and `network-fees.test.ts`: a block skips only that group. | Met |
| No invalid or fabricated quote is accepted | `western-union.test.ts` "a quote for another amount is rejected", "total that does not equal principal + fee is flagged"; `wise.test.ts` ACH cross-check tests. P9: rejected variants are recorded (`validation_rejected`). | Met |
| Decimal precision | `core.test.ts` "floats become exact decimal strings"; `migrate.test.ts` "NUMERIC values keep exact decimal precision"; `network-fees.test.ts` "native amounts are exact decimals". | Met |
| Unknown vs zero | `core.test.ts` "null and undefined mean unknown; zero stays zero"; `wise.test.ts` "a missing fee is null (unknown), never 0"; `western-union.test.ts` "a confirmed zero fee stays \"0\"". P8 shows NULL and 0 kept apart. | Met |
| Fee inclusion | `wise.test.ts` "fee is inside the total"; `western-union.test.ts` "principal basis: fee is added on top". Column `fee_inclusion` (P11). | Met |
| Timestamps | `fx.test.ts` "seconds, ms, ns and ISO text are read; bad or future values give null"; live check: every exchange time within 1 s of `observed_at`. | Met |
| Fixture labelling | P6 and P7: 0 mismatches. `runner.test.ts` checks `data_origin` and `fixture://` on every row. | Met |
| CLI exits, records result, closes connections | `cli.test.ts` (exit codes 0/1/2/3/64, password masked). P10: 0 runs left in `running`. | Met |
| README explains setup, commands and schema | `README.md` | Met |

## 2. Demo output (exact, 2026-12-16)

```text
## 1. Tests
ℹ tests 136
ℹ pass 136
ℹ fail 0
typecheck: 0 errors

## 2. Migrations
applied: (none)
already applied: 4

## 3. Two fixture runs: remittance:wise
run 421c89d5-e932-45c2-ac66-8a0b5880ae6d: success | requests 3 | stored 5 | rejected 1 | errors 0
run 66cf474b-eed0-44f9-8365-705ff2437c5a: success | requests 3 | stored 5 | rejected 1 | errors 0

## 3. Two fixture runs: remittance:western_union
run 3badeddd-2058-46b9-ac2f-d2cea6c8b982: success | requests 1 | stored 5 | rejected 0 | errors 0
run 443ec549-0890-411a-a8de-060cb777635d: success | requests 1 | stored 5 | rejected 0 | errors 0

## 3. Two fixture runs: fx
run a9c6aa82-c097-4402-9ee2-ad659b8abae2: success | requests 18 | stored 28 | rejected 0 | errors 0
run 05c81a82-6956-48e6-96dc-c3f5f6bb12d2: success | requests 18 | stored 28 | rejected 0 | errors 0

## 3. Two fixture runs: network-fees
run 6659c453-f886-4569-a3ef-409683bb1361: success | requests 9 | stored 8 | rejected 0 | errors 0
run f5f39c3f-cdde-480c-b37f-2f67c3de8662: success | requests 9 | stored 8 | rejected 0 | errors 0

## 4. Reprocess the last run (same run ID): expect stored 0
run f5f39c3f-cdde-480c-b37f-2f67c3de8662: success | requests 9 | stored 0 | rejected 0 | errors 0

```

Note: a reprocessed run keeps one run row, and its counters add up (`network-fees` fixture: 2 runs, 27 requests).

## 3. SQL proof output (exact)

```text
== P1. Migrations applied (expect 0001..0004)
        version
-----------------------
 0001_core.sql
 0002_remittance.sql
 0003_fx.sql
 0004_network_fees.sql

== P2. Runs per job, origin and status
         job_key          | data_origin | status  | runs | requests | rows_stored | errors
--------------------------+-------------+---------+------+----------+-------------+--------
 fx                       | fixture     | success |    2 |       36 |          56 |      0
 fx                       | live        | success |    1 |       18 |          28 |      0
 network-fees             | fixture     | success |    2 |       27 |          16 |      0
 network-fees             | live        | success |    1 |        9 |           8 |      0
 remittance:western_union | fixture     | success |    3 |        3 |          15 |      0
 remittance:western_union | live        | success |    1 |        1 |          12 |      0
 remittance:wise          | fixture     | success |    3 |        9 |          15 |      0
 remittance:wise          | live        | success |    1 |        3 |           5 |      0

== P3. History: distinct runs that wrote rows, per table and origin (expect >= 2 per table)
           tbl            | data_origin | runs | rows
--------------------------+-------------+------+------
 exchange_bids            | fixture     |    2 |   36
 exchange_bids            | live        |    1 |   18
 fx_reference_rates       | fixture     |    2 |   20
 fx_reference_rates       | live        |    1 |   10
 network_fee_observations | fixture     |    2 |   16
 network_fee_observations | live        |    1 |    8
 quote_observations       | fixture     |    6 |   30
 quote_observations       | live        |    2 |   17

== P4. Same request in different runs keeps separate rows (one example per table)
        tbl         |               key                | runs |         first_seen         |         last_seen
--------------------+----------------------------------+------+----------------------------+----------------------------
 quote_observations | 2cb37dcadbe02fe068d2bd2c853207ab |    4 | 2026-12-16 04:30:07.825+00 | 2026-12-16 04:55:26.429+00

      tbl      |      key       | runs |         first_seen         |         last_seen
---------------+----------------+------+----------------------------+----------------------------
 exchange_bids | bitso USDC-ARS |    3 | 2026-12-16 04:45:49.068+00 | 2026-12-16 04:55:43.199+00

== P5. Duplicates on the natural keys (expect 0 rows)
           tbl            | dup_groups
--------------------------+------------
 quote_observations       |          0
 fx_reference_rates       |          0
 exchange_bids            |          0
 network_fee_observations |          0

== P6. Fixture labelling: origin and source_ref disagree (expect 0 everywhere)
           tbl            | mismatched
--------------------------+------------
 quote_observations       |          0
 fx_reference_rates       |          0
 exchange_bids            |          0
 network_fee_observations |          0

== P7. Rows whose origin differs from their run (expect 0)
 mismatched
------------
          0

== P8. Unknown vs zero: fee_discount and principal (NULL = unknown, 0 = confirmed zero)
     slug      | data_origin | discount_unknown | discount_zero | principal_unknown | sender_total_unknown
---------------+-------------+------------------+---------------+-------------------+----------------------
 western_union | fixture     |               15 |             0 |                 0 |                    0
 western_union | live        |               12 |             0 |                 0 |                    0
 wise          | fixture     |                3 |            12 |                15 |                    0
 wise          | live        |                1 |             4 |                 5 |                    0

== P9. Errors by category
   error_category    | count
---------------------+-------
 validation_rejected |     4

== P10. Runs left in status running (expect 0)
 running
---------
       0

== P11. Sample live record (latest Wise ACH, US-IN, 100 USD). No personal data is stored.
-[ RECORD 1 ]--------+--------------------------------------------------------------
provider             | wise
corridor             | US-IN
requested_amount     | 100.00000000
amount_basis         | sender_total
pay_in_code          | DIRECT_DEBIT
pay_out_code         | BANK_TRANSFER
sender_total         | 100.00000000
fee_amount           | 1.59000000
fee_inclusion        | included_in_sender_total
rate                 | 92.072500000000
recipient_amount     | 9060.85000000
quote_type           | indicative
quality_status       | ok
delivery_min_minutes | 1
delivery_max_minutes | 1
observed_at          | 2026-12-16 04:33:21.407+00
expires_at           | (null)
source_ref           | https://wise.com/gateway/v4/comparisons#sha256=2927778a0fa0f…
parser_version       | wise-1.0.0
run_id               | 8861a58e-fa60-477f-a85c-0f119ed76153

```

The sample record (P11) is a real Wise quote. The table stores no personal data: no account, name, email or token. `source_ref` keeps only the URL without its query string and the SHA-256 of the response body.
