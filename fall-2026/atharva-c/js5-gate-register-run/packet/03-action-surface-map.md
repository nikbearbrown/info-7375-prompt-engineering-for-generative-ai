# 03 · Action-surface map

JS1 chose "the least autonomy that suffices" ([JS1 ACTION_SURFACE](../../js1-contract-and-watch/ACTION_SURFACE.md#the-choice-the-least-autonomy-that-suffices) <!-- says: "Mode 1, with my own code around it." -->). JS5 keeps that and adds one human-only step.

| Action | Who | Bound | Enforced by |
| :--- | :--- | :--- | :--- |
| GET a board list | agent | allow-listed hosts, `https`, ≤ 15 requests a run | [policy.py](../agent/policy.py), [budget.json](../budget.json) <!-- says: "max_requests" --> |
| GET one posting (liveness) | agent | ≤ 20 a run | [budget.json](../budget.json) <!-- says: "max_liveness_requests" --> |
| GET one posting (recheck) | agent, when the gate is asked | ≤ 8 a batch | [recheck.py](../agent/recheck.py) <!-- says: "refusing: more than 8 items in one recheck" --> |
| Write run files, memory, notes | agent | `out/`, `state/`, `notes/` | [policy.py](../agent/policy.py) <!-- says: "WRITABLE_DIRS" --> |
| Write an approved batch | gate, only after APPROVED | `approved/<fingerprint>.json` | [gate.py](../agent/gate.py) <!-- says: "the agent does nothing further; applying is mine to do by hand" --> |
| **Approve / reject a batch** | **a person in owners.json** | one fingerprint, before expiry | [approve.py](../agent/approve.py), [APPROVAL.md P1](../APPROVAL.md#2-the-approval-predicate) |
| **Revoke a yes, pause the agent** | **a person in owners.json** | `--revoke`, `PAUSE` file | [REGISTER.md section 2](../REGISTER.md#2-owners) <!-- says: "Pausing means creating a file named" --> |
| Apply, email, message, log in | **nobody through this agent** | no code exists for it | [REGISTER.md section 3](../REGISTER.md#3-never) <!-- says: "It has no code that sends anything." --> |
