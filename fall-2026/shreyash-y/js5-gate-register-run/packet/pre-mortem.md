# Pre-mortem

**What a failure looks like** (the lead entry). Shreyash wrote this on 2026-12-13 at 02:52 EST, before
any JS5 code: *"I expect the agent might use the same approval twice if two copies run at the same
time."* ([answers, D](../inputs/answers-round1-2026-12-13.md)). He expected the single-use ledger to
stop the second copy before it wrote. It did ([CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md)).

| Failure | How it is detected | Owner | Response | What remains | Happened? |
|---|---|---|---|---|---|
| **Duplicate action:** two copies use one yes | `O_CREAT\|O_EXCL` ledger; `tools/check_single_use.py` | Shreyash | the second copy stops and writes nothing | the ledger is per folder; network file systems were not tested | **staged on purpose: held** (8 of 8). W3 on a copy: caught (5 of 8) |
| **Stale state:** a proposal waits too long | `expires_at`; the gate answers DEFERRED | Shreyash | rebuild from fresh pages | it can expire again | **happened for real:** 05:32 EST, rebuilt 19:41 |
| **A posting changes after the yes** | fingerprint recomputed from fresh own pages | the gate | INVALID; changed fields listed | a change on the employer's side that the API does not show | **shown, PLANTED** ([demo](../evidence/js5/fingerprint-demo-2026-12-13.json)) |
| **Invalid calls:** "yes", `True`, a blank or non-human approver | exact-value checks | the gate | INVALID, or REFUSED and paused | the name is typed, not authenticated | tests b07–b09 |
| **Injection:** posting text that gives orders | JS4 flags instruction-like text; the action is fixed, so posting text cannot choose it | JS4 + the gate | flagged; never acted on | text shown to Shreyash could still mislead him | JS4's injection demo (SEEDED), [premortem](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/blob/90b599126efe0d2053affdbce4ca7fc7d7c5bcc6/fall-2026/shreyash-y/js4-plan-evidence-memory/PLAN.md) section 10 |
| **Privacy exposure:** decision records with Shreyash's name and reason pushed | [REGISTER.md section 5](../REGISTER.md#5-pushing-the-gates-records) | Shreyash | his decision before pushing | git history is permanent | decided at the end ([README](../README.md#what-shreyash-decided-at-the-end)) |
| **Misleading success:** each copy reports APPROVED while the yes is used twice | the independent check reads the tracker and the run log, not the reports | Shreyash | n/a | a check that read only the ledger would pass it | **shown in the W3 copy** |
| **Keyword-only match offered** | S1 | n/a | skip | S1's technology list is fixed by hand | evaluation case C1, real |
| **A person mistypes at `decide`** | `decide` records nothing | Shreyash | try again | a careless yes typed correctly still counts | **happened twice** ([attempts](../evidence/js5/decide-attempts-2026-12-13.md)) |
| **A host off the allow-list at the boundary** | allow-list check before any request | the gate | REFUSED, and the agent pauses itself | n/a | test `test_a_host_outside_the_allow_list_at_the_effect_boundary_pauses` |
