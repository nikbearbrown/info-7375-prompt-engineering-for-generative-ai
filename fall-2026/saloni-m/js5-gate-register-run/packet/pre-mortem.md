# 6. Pre-mortem

Previous: [gates](gates.md). Next: [evidence](evidence.md).

JS4's pre-mortem predicted that a failed board fetch would mark everything gone, and triggered it
three ways ([JS4 PREMORTEM.md](../../js4-plan-evidence-memory/PREMORTEM.md)). That guard (G1) is
reused. **Honest timing:** this table was written by Claude Code on 2026-12-13 *after* the gate code
and the first live runs, so it is not a prediction-lock. *Corrected after audit R6:* F1–F6 and F9
map to conditions in [APPROVAL.md](../APPROVAL.md) as committed before any gate code (`7e87c7f1`). F7
rests on the request policy from JS2/JS4, not on APPROVAL.md. F8's "idempotent overwrite" comes from
the code, not from APPROVAL.md. F10 was only half guarded: A8 as committed bound a proposal to *its
own* evaluation and rule versions, so after the v1.1 change the v1.0 proposal still showed "ready". The
check against the *current* rules was added after the first live run (APPROVAL §10 G3, commit `a829d477`). F11 and F12 were predicted nowhere; the first live run found them. The one prediction
that *is* locked before its trigger is the controlled failure's ([CONTROLLED-FAILURE §1](../CONTROLLED-FAILURE.md)).

| # | failure | detection | owner | response | residual risk | happened? |
|---|---|---|---|---|---|---|
| F1 | **stale state:** an approved posting closes before export | A9 fresh GET at export | me | no export; re-propose | closes between export and my application | to be **triggered on purpose** ([CONTROLLED-FAILURE](../CONTROLLED-FAILURE.md)) |
| F2 | **a changed list rides on an old yes** | fingerprint (A3) | code | approval stops counting | a change outside the fingerprinted fields (score, liveness time) is invisible on purpose | demonstrated: `out/demo/fingerprint-demo-20261213T151800Z.json` |
| F3 | **rubber stamp:** a long list approved without reading | attention budget (A6); typed fingerprint prefix | me | defer; batches of 8 | no record can show I read each item (CLAIMS C17) | not observable |
| F4 | **misleading success:** a 97% skip rate read as "accurate" | the evaluation set's leaks shown on every sheet | me | known blind spots per item | the SYNTHETIC cases were written by the same model that wrote the checks | the risk is real: 13 leaks (CLAIMS C6) |
| F5 | **eligibility wording not in the list** | evaluation set (authorization category) | me | escalate or skip; a reviewer reads authorization | real wording varies more than 4 SYNTHETIC cases | **observed**: 2 of 4 SYNTHETIC authorization cases leaked |
| F6 | **injection:** posting text asks to be approved | instruction-like-text flag (JS4); no tool can act on text | code + me | flag on the sheet; approval only by a person | a subtler instruction than the pattern list | `adv-inj-01`: kept but flagged, never approvable by the agent |
| F7 | **invalid call:** a GET to a disallowed path or host | `Policy.check_request` | code | refused, never retried | a host on the list starts serving something else | tested (`TestPolicy`) |
| F8 | **duplicate action:** export run twice | the tracker file name is per proposal, so a second export overwrites it | code | idempotent overwrite | two different approved proposals give two files, and I could apply twice | not observed |
| F9 | **privacy exposure:** posting text or a recruiter's contact reaches a proposal or the repo | `js5/pii.py`; proposal holds text sha256 only | code | scrub | names in raw responses (REGISTER D1) | grep 2026-12-13: one company role address in raw files, none in proposals |
| F10 | **evaluation not bound to the current rules** | A8 versions + sha256; the current-rules check was added in G3 | code | refuse | a rule file changed without its version number being raised | **observed, then guarded**: the v1.0 proposal stayed "ready" after the v1.1 change until G3; it is refused now |
| F11 | (not predicted) **ranking hides a board:** ties sorted by uid put every OpenAI posting first | first live review sheet: 8 of 8 from one board | me | round-robin tie order ([APPROVAL §10](../APPROVAL.md)) | Figma still had no item in batch 1 on 2026-12-13 (its kept postings scored lower) | **observed** on the first live run |
| F12 | (not predicted) **accented place names not recognised** ("São Paulo") | the sheet's "location not recognised" flag; the evaluation set could **not** catch it because my JS3 labels ignore location | me | eligibility v1.1 folds accents | other spellings and scripts | **observed** on the first live run |
