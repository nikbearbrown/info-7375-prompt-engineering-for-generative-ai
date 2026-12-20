# Ground Truth SQL agent: report card for run `20261220-heldout-live-3attempts`

Published 2026-12-20T22:05:57Z after approval by **Riya Kapadnis** (decision `20261220-heldout-live-3attempts-1dli7rgk`, fingerprint `6028eba3b7d1e243…`, decided 2026-12-20T22:05:32Z).

Model: `claude-opus-5-5` · attempts per question: 3 · prompt sha256 `1757fe9d57839a24…`

- **passed:** 20/20
- **stops:** {'answered': 20}
- **model_calls:** 20
- **db_unchanged:** True
- **own_check_passed_but_graded_FAIL:** []

| id | stop | grade | cause | attempts | question |
|---|---|---|---|---|---|
| H01 | answered | PASS |  | 1 | For each sales support agent, what is the total revenue (sum of invoice totals) from the customers they support? Show the agent's full name as one 'First Last' column and the revenue. |
| H02 | answered | PASS |  | 1 | Which 3 genres earned the most revenue, measured as the sum of unit price times quantity over invoice lines? Show genre name and revenue. |
| H03 | answered | PASS |  | 1 | How many customers have never bought a Jazz track? |
| H04 | answered | PASS |  | 1 | Which customers have spent more than $45 in total? Show the customer's full name as one 'First Last' column and their total spent. |
| H05 | answered | PASS |  | 1 | In 2012, which 3 months had the highest revenue? Show the month as a two-digit number ('01' to '12') and the revenue. |
| H06 | answered | PASS |  | 1 | How many tracks have no composer recorded? |
| H07 | answered | PASS |  | 1 | What is the average number of invoice lines per invoice? Round to 2 decimal places. |
| H08 | answered | PASS |  | 1 | For each media type, what is the average track length in minutes? Show media type name and the average, rounded to 2 decimal places. |
| H09 | answered | PASS |  | 1 | How many employees have nobody reporting to them? |
| H10 | answered | PASS |  | 1 | For each year, how many invoices were there and what was the total revenue? Show year, invoice count, and revenue, ordered by year. |
| H11 | answered | PASS |  | 1 | How many artists have tracks in more than one genre? |
| H12 | answered | PASS |  | 1 | Which album has the longest total running time? Show the album title and its total length in minutes, rounded to 2 decimal places. |
| H13 | answered | PASS |  | 1 | Which billing city has the highest total revenue? Show the city and the revenue. |
| H14 | answered | PASS |  | 1 | What percentage of total revenue came from invoices billed to the USA? Give the percentage (0 to 100) rounded to 1 decimal place. |
| H15 | answered | PASS |  | 1 | How many distinct tracks were bought more than once in total (total quantity sold greater than 1)? |
| H16 | answered | PASS |  | 1 | How many customers have bought tracks from at least 5 different genres? |
| H17 | answered | PASS |  | 1 | For each customer country, which customer spent the most in total? Include ties. Show country, the customer's full name as one 'First Last' column, and their total spent. |
| H18 | answered | PASS |  | 1 | How many tracks have never been purchased? |
| H19 | answered | PASS |  | 1 | Who was the earliest-hired employee, and who is their manager? Show both full names, each as one 'First Last' column (employee first, then manager). |
| H20 | answered | PASS |  | 1 | What was the total 2010 revenue (sum of invoice totals) from customers supported by Jane Peacock? |

What this card does not show: accuracy on any other database, questions or model; that the gold answers are beyond error; that the approver re-derived every answer.
