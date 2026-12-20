# Brief

**Need.** Shreyash wants a job-search agent he can let run on public postings for a fictional
person. It should bring him a few checked postings to add to a tracker. It must never act outside his
machine, and it must never act without his yes.

- **Consenting owner:** Shreyash Yadav. He is the only approver, and the only person who may pause or
  resume the agent ([REGISTER.md section 2](../REGISTER.md#2-who-decides-who-can-pause-and-what-the-agent-may-never-do)).
- **Persona:** Alex Morgan, who is fictional. JS1 defined the persona and the agent's in/out/refuses
  contract in [CONTRACT.md](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/blob/bb193d9e4fb2959a45164558a2b375a363888027/fall-2026/shreyash-y/js1-contract-and-watch/CONTRACT.md),
  sections 1–4.

**Affected people** (see [REGISTER.md section 3](../REGISTER.md#3-people-consent-and-how-to-contest-a-result)).

- **Alex:** fictional, so no consent is possible and none is counted.
- **The employers:** their public postings are read, and they were not asked. There is no contest
  route yet.
- **Shreyash:** his name and typed reasons are in the decision records.

**Success, as a state anyone can inspect.**

- A row **written by `python3 -m js5 act`** is in `tracker/alex-morgan.jsonl` only if all of these hold.
  Anyone with access to this folder can still edit the file by hand; see the
  [action-surface map](action-surface-map.md) (narrowed after review finding R8):
  - filter v1.1 kept the posting;
  - the stage checks S1–S5 passed it;
  - its five JS4 claims were verified;
  - Shreyash's recorded yes matched the proposal's fingerprint when the agent asked each posting's
    own page again, within two hours, and was used once.
- Today that state is 2 rows under decision `d-20261214T004233Z-4c91d50b-3d72fa`, and
  `tools/check_single_use.py` passes 8 of 8 on it ([CONTROLLED-FAILURE.md](../CONTROLLED-FAILURE.md)).
- **Unacceptable outcomes:**
  - anything sent, applied for or contacted;
  - a row without a matching yes;
  - one yes used twice;
  - a row whose posting changed after the yes.

**Non-purpose.** The agent does not:

- apply, email, message, log in, upload a résumé or contact anyone;
- judge whether a job is good;
- rank people;
- read a real résumé or a real tracker.

[APPROVAL.md section 8](../APPROVAL.md#8-what-this-gate-may-claim) lists what the gate may not claim.

**Decision scope.** One action, `add-to-tracker-as-to-apply`, for one run, `20261213-day4-LIVE`, and
the six boards of Day 3 (A1, A3 in [APPROVAL.md section 1](../APPROVAL.md#1-what-a-yes-approves-a1-a3)).

**What would make it inappropriate.**

- Running it on a real résumé or a real person's data. That needs a sensitive-data review, which has
  not been done.
- Adding any external action.
- Letting anyone but Shreyash approve without changing the register.
- Reading boards outside the allow-list.

JS2's [GATE.md](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/blob/177d5a8616304efabb44efaaf3ec76cbfbabdcc6/fall-2026/shreyash-y/js2-loop-tools-diff/GATE.md)
set the boards and the permission policy that still bound this work.
