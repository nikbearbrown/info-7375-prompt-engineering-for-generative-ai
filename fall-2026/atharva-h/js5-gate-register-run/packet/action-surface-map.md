# 3. Action-surface map

**Where the choice of surface was made (JS1, Chapter 3):** [JS1 ACTION_SURFACE.md](../../js1-contract-and-watch/ACTION_SURFACE.md) — says: "the least autonomy that is enough"

**Every action, and who may take it:**

| Action | Who | Enforced by |
|---|---|---|
| GET a public board response | the agent (`propose.py`, the sitting-start re-check) | [policy.py](../policy.py) — says: "only GET is allowed" |
| Write under `runs/` and `state/` | the agent | [policy.py](../policy.py) — says: "WRITE_DIRS = ("runs", "state")" |
| Filter, score, and offer, refuse, or defer | the agent (`filter.py`, `gate.py`) | the gate never approves: [APPROVAL.md](../APPROVAL.md) — says: "Refuse, defer, escalate" |
| **Approve or refuse an offer** | **Atharva only**, in an interactive sitting | [gate.py](../gate.py) — says: "no interactive terminal: nothing was shown and nothing was recorded" |
| Add to Riley's tracker | the sitting, in the same process as an approval | [gate.py](../gate.py) — says: "the tracker is written here, in the same process, after the decision" |
| Revoke an approval | Atharva only | [README.md](../README.md) — says: "revoke one approval" |
| Pause everything | Atharva (`state/PAUSED`) | [REGISTER.md](../REGISTER.md) — says: "while that file exists, nothing is collected and nothing enters the tracker" |
| Apply, email, message, submit a form, log in | **nobody: no such function exists** | [REGISTER.md](../REGISTER.md) — says: "No such function exists." |
| Advice about a specific visa status | a DSO or an immigration attorney, never the agent | [REGISTER.md](../REGISTER.md) — says: "Advice about a specific status goes to a qualified person" |

**The honest limit:** "no such function exists" limits what this build can do. No check prevents a future change from adding one (REGISTER.md, section 3).
