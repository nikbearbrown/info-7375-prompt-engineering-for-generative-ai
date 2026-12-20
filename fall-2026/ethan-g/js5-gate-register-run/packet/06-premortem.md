# 6. Premortem

Ethan Gomes · INFO 7375 · 2026-12-12

Each premortem was predicted first, then triggered on purpose:

| Premortem | Prediction | Result |
|---|---|---|
| JS4: a lost update in the shared notes | [PLAN §7](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/ethan-g/js4-plan-evidence-memory/PLAN.md) <!-- says: "My prediction is a **lost update**." --> | Lost with the revision rule off; rejected and recomputed with it on |
| JS4: a worker killed mid-write | [PLAN §15](https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/blob/main/fall-2026/ethan-g/js4-plan-evidence-memory/PLAN.md) <!-- says: "a worker is killed in the middle of writing the notes file" --> | All 7 predictions right |
| JS5: a stale approval | [FAILURE.md §1](../FAILURE.md) <!-- says: "The failure I expect: a stale approval." --> | The gate refused, and the recovery was released only after my new approval ([FAILURE.md §2](../FAILURE.md) <!-- says: "every point held" -->) |
| JS5: a release-time lookup that times out (my own prediction, written before the trigger) | [FAILURE.md §4](../FAILURE.md) <!-- says: "At release time, the job board doesn't answer one of the lookups" --> | The gate deferred and released nothing; my re-run released all 8 on the same approval. One point held only partly: timeouts were recorded as "connection", a bug fixed test-first ([FAILURE.md §5](../FAILURE.md) <!-- says: "I didn't predict this bug." -->) |
