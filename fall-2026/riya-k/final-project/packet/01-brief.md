# 01 · Brief

**System:** Ground Truth SQL agent. A plain-English business question about the public Chinook music-store database
goes in; the agent writes one read-only SQLite query, runs it through a permission policy, checks the result itself,
retries within a budget, and stops. A harness grades its answers by **results** against a frozen answer key, and a
report card is published only after a person approves exactly what they saw.

**The need.** Text-to-SQL answers look confident whether or not they are right. My October pitch (films in
`../final-project-film/`) was an *evaluation harness* that tests Claude's SQL offline. This project grows it into an
**agent** that runs its own queries, with the safety and accountability parts an agent needs: a policy in code, a stop
rule that is not "the model said done", an independent check, and a human gate on publishing.

| | |
|---|---|
| **Owner** | Riya Kapadnis. I decide what the agent may do, own the answer key, approve or refuse each report card, and can stop it (it only runs when I start it). |
| **Who is affected** | Whoever would read a published report card and act on a number in it. In this project: me and my graders. Nobody's personal data is involved (Chinook is a public sample dataset with invented customers; see [02-data-boundary.md](02-data-boundary.md)). |
| **Success** | CONTRACT.md §5: the checker agrees with my hand checks, every gold answer passes the independent recompute, and every miss has a named cause; the controlled failure is caught by a check that is not the agent's own ([06-premortem.md](06-premortem.md)). |
| **Not for** | Any database other than this Chinook file; deciding anything with real money; claiming Claude's SQL accuracy in general ([CONTRACT.md §9](../CONTRACT.md)). |
| **Inappropriate if** | the database held personal or business data (the agent would show raw rows to whoever asks); a write or an action outside reading were needed; or nobody were available to review the report card before it is used. |

**Changed since October** (the brief asks me to say so): the pitch was an offline evaluation of Claude's SQL. This
version adds the agent loop, the SQL permission policy, the human gate and the controlled failure. The gold-answer
method (gold SQL + an independent plain-Python recompute) and the dataset are the same as in the film.

Next: [02-data-boundary.md](02-data-boundary.md) · plan: [04-plan.md](04-plan.md)
