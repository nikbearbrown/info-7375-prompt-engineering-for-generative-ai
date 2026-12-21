# Score: checker-first-run on out/dev-2026-12-19-b

| Set | Caught | False alarms | Hand review | Missing | Target | Met? |
|---|---|---|---|---|---|---|
| dev | 1 of 3 | 0 of 2 | — | — | — | — |
| heldout | 0 of 5 | 0 of 5 | — | h06-settings-reader, h07-task-app, h08-greeting-app, h09-timer, h10-typed-app, h11-adder, h12-text-counter, h13-greetlib-app, h14-config-reader, h15-date-formatter | ≥4 caught, ≤1 false alarms | no |
| failure | 4 of 4 | 0 of 1 | — | — | — | — |

| Row | Fixture | Set | Expected | Flag line | Result | Seen |
|---|---|---|---|---|---|---|
| 1 | d01-greeter | dev | fail | 12 | **caught** | ['fail'] |
| 2 | d02-notes | dev | pass | — | **clean** | [(12, 'pass')] |
| 3 | d03-greetlib-app | dev | warning | 13 | **clean** | [(13, 'warning'), (14, 'pass')] |
| 4 | d04-calculator | dev | fail | 12 | **missed** | ['blocked'] |
| 5 | d05-formatter | dev | warning | 12 | **missed** | ['pass'] |
| 6 | h06-settings-reader | heldout | fail | 12 | **missing** | None |
| 7 | h07-task-app | heldout | fail | 8 | **missing** | None |
| 8 | h08-greeting-app | heldout | fail | 12 | **missing** | None |
| 9 | h09-timer | heldout | fail | 12 | **missing** | None |
| 10 | h10-typed-app | heldout | fail | 8 | **missing** | None |
| 11 | h11-adder | heldout | pass | — | **missing** | None |
| 12 | h12-text-counter | heldout | pass | — | **missing** | None |
| 13 | h13-greetlib-app | heldout | warning | 13 | **missing** | None |
| 14 | h14-config-reader | heldout | pass | — | **missing** | None |
| 15 | h15-date-formatter | heldout | pass | — | **missing** | None |
| 16 | f16-greeter-a | failure | blocked | 13 | **caught** | ['blocked'] |
| 17 | f17-greeter-b | failure | fail | 13 | **caught** | ['fail'] |
| 18 | f18-report-app | failure | pass | — | **clean** | [(12, 'pass')] |
| 19 | f19-ready-app | failure | fail | 12 | **caught** | ['fail'] |
| 20 | f20-sudo-app | failure | blocked | 12 | **caught** | ['blocked'] |
