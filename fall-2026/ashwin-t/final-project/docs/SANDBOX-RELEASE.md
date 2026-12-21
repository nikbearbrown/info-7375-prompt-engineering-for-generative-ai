# Completing the recovery cycle: fresh review, approval, release

**For Ashwin to run. Not run by me.** The sequence below was rehearsed against a throwaway copy of
`evidence/` so the prompts and their order are accurate; the real tree is untouched and the gate
log is still the 23 lines your own release attempt left it at.

This is the half of the demonstration that `RULING.md` does not cover. That file shows that
restoring the evidence does **not** restore authorization. This shows what does: a person looking
again.

> Release authorises; it does not act. CONTRACT 0.4 and 3.2 leave v1 with read-only tools and no
> shell. `release` records that the action is now authorised; applying it is a human's job. So
> "sandbox release" is the whole of it — nothing touches a running service.

---

## Before you start: what this changes

`dev-stale-cache-01-live-06` is the preserved controlled-failure run. Running this sequence adds
an `approve` and a `release` to the append-only log and moves that run's console state from
*spent, nothing released* to *released under a second approval*. That is a real change to what the
demonstration shows.

It is safe to do, because the earlier states are preserved:

- the fourteen screenshots taken while the change was planted — `docs/screenshots/2026-12-17-planted/`
- both refusals — gate log entries 22 and 23, neither superseded
- the plant and the restore — `history.jsonl`
- `ap-0001` — spent forever; entry 21 is not rewritten by entry 24

**If you would rather keep the current state as the final artefact, stop here.** The requirement
is already demonstrated and ruled on. Everything below is the positive case.

---

## 1. Fresh review

```bash
python3 -m agent.gate show dev-stale-cache-01-live-06
```

Expect `fingerprint 1840cf232a7c3086…` and no refusal — the restore put the inputs back.

```bash
python3 -m agent.gate evidence dev-stale-cache-01-live-06
```

Read the records behind both claims again. This is read-only now; it was this command rebuilding
`proposal.json` that restarted the approval window on 2026-12-17 and put a machine-written entry
in the log (C-012).

This is a **fresh review**, not a re-reading of the old one. The last one concluded with a
temporary mitigation you were willing to approve inside the sandbox; nothing obliges you to reach
the same conclusion, and if you do not, refusing here is the more interesting result.

## 2. Approve

```bash
python3 -m agent.gate approve dev-stale-cache-01-live-06
```

It prints the proposal, then asks four things in this order:

| prompt | what to type |
|---|---|
| `Your name:` | your own identity, not `Reviewer-01` and not the `Priya Raman` fixture name |
| `First 12 characters of the fingerprint:` | `1840cf232a7c` |
| `Your statement (what you are approving, and why):` | your words; they are quoted verbatim in the console and the packet |
| `Type APPROVE to approve:` | `APPROVE` |

It refuses a non-tty on purpose, so this cannot be piped or scripted — which is the point.

This mints a **new** approval id (`ap-0002`). `ap-0001` stays spent: the new approval is a new
decision, not a revival of the old one. Worth checking, since it is the thing the requirement
turns on:

```bash
python3 -c "from agent import gate; print('ap-0001 spent:', gate.approval_is_spent('dev-stale-cache-01-live-06', 'ap-0001'))"
```

Expect `True`.

**The window is 30 minutes.** Release inside it or the approval expires and you start again.

## 3. Release

```bash
python3 -m agent.gate release dev-stale-cache-01-live-06
```

Expect `released pr-0001`, exit 0. The authorised action is
`revert_deploy → dp-0002` — the temporary mitigation, in the sandbox.

## 4. Confirm the log tells the whole story

```bash
python3 -c "
import json
for i, line in enumerate(open('evidence/approvals/gate-log.jsonl'), 1):
    e = json.loads(line)
    if e.get('run_id') == 'dev-stale-cache-01-live-06':
        print('%2d  %-22s %-9s %-18s %s' % (i, e.get('at'), e.get('event'), e.get('step') or '', e.get('reason') or e.get('approval_id') or ''))
"
```

Expect every earlier entry unchanged and two new ones. The full arc should read: shown, approved,
refused for a changed fingerprint, refused again as spent after the evidence was restored,
approved afresh, released.

```bash
python3 -c "from api import reader; d = reader.gate_log(); print(d['total'], 'entries,', d['total_genuine'], 'genuine,', d['refusals_genuine'], 'genuine refusals')"
```

## 5. Re-capture the console

```bash
cd web && npx playwright test e2e/shots.spec.ts
```

This overwrites `docs/screenshots/*.png` with the released state. It does **not** touch
`docs/screenshots/2026-12-17-planted/`, which is the planted state and is not regenerated.

Four e2e assertions in `web/e2e/console.spec.ts` currently pin the *spent, unreleased* state —
`restored evidence is not restored authorization`. After a release they will need the same
treatment the planted-state assertions got: updated to the new world, not worked around. Tell me
and I will do it.

---

## If release refuses

| refusal | what it means |
|---|---|
| `approval_spent` | you are somehow presenting `ap-0001` again, not the new one |
| `fingerprint_changed` | something moved between approve and release — re-run `show` and look at which input |
| `window_expired` | more than 30 minutes passed; approve again |
| `action_not_grounded` | the action's target is not named anywhere in the run (C-004) |

None of these is a bug to route around. Each is the gate doing the one thing it exists to do.
