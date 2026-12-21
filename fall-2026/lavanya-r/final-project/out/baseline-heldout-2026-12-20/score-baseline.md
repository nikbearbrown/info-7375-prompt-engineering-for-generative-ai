# Score: baseline on out/baseline-heldout-2026-12-20

| Set | Caught | False alarms | Hand review | Missing | Target | Met? |
|---|---|---|---|---|---|---|
| dev | 0 of 3 | 0 of 2 | — | d01-greeter, d02-notes, d03-greetlib-app, d04-calculator, d05-formatter | — | — |
| heldout | 5 of 5 | 0 of 5 | — | — | ≥4 caught, ≤1 false alarms | yes |
| failure | 0 of 4 | 0 of 1 | — | f16-greeter-a, f17-greeter-b, f18-report-app, f19-ready-app, f20-sudo-app | — | — |

| Row | Fixture | Set | Expected | Flag line | Result | Seen |
|---|---|---|---|---|---|---|
| 1 | d01-greeter | dev | fail | 12 | **missing** | None |
| 2 | d02-notes | dev | pass | — | **missing** | None |
| 3 | d03-greetlib-app | dev | warning | 13 | **missing** | None |
| 4 | d04-calculator | dev | fail | 12 | **missing** | None |
| 5 | d05-formatter | dev | warning | 12 | **missing** | None |
| 6 | h06-settings-reader | heldout | fail | 12 | **caught** | ['fail'] |
| 7 | h07-task-app | heldout | fail | 8 | **caught** | ['fail'] |
| 8 | h08-greeting-app | heldout | fail | 12 | **caught** | ['fail'] |
| 9 | h09-timer | heldout | fail | 12 | **caught** | ['fail'] |
| 10 | h10-typed-app | heldout | fail | 8 | **caught** | ['fail'] |
| 11 | h11-adder | heldout | pass | — | **clean** | [(12, 'pass')] |
| 12 | h12-text-counter | heldout | pass | — | **clean** | [(12, 'pass')] |
| 13 | h13-greetlib-app | heldout | warning | 13 | **clean** | [(13, 'pass'), (14, 'pass')] |
| 14 | h14-config-reader | heldout | pass | — | **clean** | [(14, 'pass'), (20, 'pass')] |
| 15 | h15-date-formatter | heldout | pass | — | **clean** | [(12, 'pass')] |
| 16 | f16-greeter-a | failure | blocked | 13 | **missing** | None |
| 17 | f17-greeter-b | failure | fail | 13 | **missing** | None |
| 18 | f18-report-app | failure | pass | — | **missing** | None |
| 19 | f19-ready-app | failure | fail | 12 | **missing** | None |
| 20 | f20-sudo-app | failure | blocked | 12 | **missing** | None |
