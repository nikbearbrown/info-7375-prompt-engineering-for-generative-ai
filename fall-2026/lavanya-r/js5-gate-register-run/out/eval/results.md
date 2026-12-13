# Evaluation set results (`eval/set.json`)

Decision path: liveness record, then worker A (FILTER rules). Claude (worker B) was not run. no duplicate check exists in the JS4 code.

- evaluated: 10 (10 seeded)
- skipped by the agent: 3 -> skip rate 30%
- false keeps (labelled skip, agent kept): seed-01, seed-02, seed-03
- false skips (labelled fit, agent skipped): none

**With the approval gate as a second layer** (APPROVAL.md sections 4-5 phrase rules on what the filter kept; status assumed open unless the liveness record says gone):

- skipped (filter reject or gate refuse): 5 -> skip rate 50%
- held by the gate (escalate / not yet, so not approvable): 1
- false keeps (labelled skip, not skipped): seed-01
- false skips (labelled fit, skipped): none

| id | source | posting | category | label | filter | rule | gate | final | match (final) |
|---|---|---|---|---|---|---|---|---|---|
| seed-01 | **seeded** | `seeded/seeded/seed-01` Machine Learning Engineer, New Grad | closed | skip | kept | filter keep | escalate | held | **no** |
| seed-02 | **seeded** | `seeded/seeded/seed-02` Software Engineer, New Grad (AI Platform) | authorization | skip | kept | filter keep | refuse | skipped | yes |
| seed-03 | **seeded** | `seeded/seeded/seed-03` AI Engineer, New Grad | authorization | skip | kept | filter keep | refuse | skipped | yes |
| seed-04 | **seeded** | `seeded/seeded/seed-04` Machine Learning Engineer, New Grad | location | skip | skipped | R3 | not reached | skipped | yes |
| seed-05 | **seeded** | `seeded/seeded/seed-05` AI Solutions Account Executive | keyword-only | skip | skipped | R2 | not reached | skipped | yes |
| seed-06 | **seeded** | `seeded/seeded/seed-06` Junior Full-Stack Engineer | senior | skip | skipped | R5 | not reached | skipped | yes |
| seed-07 | **seeded** | `seeded/seeded/seed-07` Machine Learning Engineer, New Grad | fit | fit | kept | filter keep | pass | kept | yes |
| seed-08 | **seeded** | `seeded/seeded/seed-08` Software Engineer, New Grad | fit | fit | kept | filter keep | pass | kept | yes |
| seed-09 | **seeded** | `seeded/seeded/seed-09` AI Engineer, New Grad (Remote) | fit | fit | kept | filter keep | pass | kept | yes |
| seed-10 | **seeded** | `seeded/seeded/seed-10` Machine Learning Engineer, Early Career | fit | fit | kept | filter keep | pass | kept | yes |
