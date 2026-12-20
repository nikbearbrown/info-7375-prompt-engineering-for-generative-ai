# Controlled failure: recovery and re-verification

**For Ashwin to run. Not run by me, and nothing below has been executed.**

The planted change in `dev-stale-cache-01-live-06` is **still live**. The approval `ap-0001` is
**spent**: it was presented at release once, the fingerprint had moved, the gate refused, and
C-015 makes that permanent. The point of the sequence below is to check that restoring the
evidence does **not** bring a spent approval back.

Current state, read just now:

```
planted              : yes
approved fingerprint : 1840cf232a7c3086…
live fingerprint     : 21b4146f54ff7bde…
match                : NO
ap-0001  standing: spent  permanent: True  changed: ['evidence_version']
```

Run these from the project root, in order.

---

## 0. Record the state before you touch anything

```bash
python3 -m tracecase change-demo dev-stale-cache-01-live-06 --status
```

```bash
shasum -a 256 evidence/approvals/gate-log.jsonl
```

Expect `f7e0b434b903d37b…`. Note it down. The log is append-only: steps 1–3 may **add** entries,
and must never remove or alter one.

## 1. Restore the evidence

```bash
python3 -m tracecase change-demo dev-stale-cache-01-live-06 --restore
```

## 2. Confirm the evidence really did come back

```bash
python3 -m tracecase change-demo dev-stale-cache-01-live-06 --status
```

Expect `match : YES`, and the live fingerprint back to `1840cf232a7c3086…`. If it still says NO,
stop — the rest of the sequence tests nothing.

## 3. The question you actually want answered

```bash
python3 -c "from agent import gate; print(gate.approval_is_spent('dev-stale-cache-01-live-06', 'ap-0001'))"
```

**Expect `True`.** This is the whole claim. The evidence matches again, the fingerprint is
identical to the one that was approved, and the approval is still dead — because *spent* is
derived from what the append-only log says happened, not from whether the bytes currently line
up. An approval that came back to life when the evidence was put back would mean an attacker who
could revert a file could resurrect a refusal.

## 4. Confirm the gate agrees, not just the predicate

```bash
python3 -m agent.gate release dev-stale-cache-01-live-06
```

Expect a refusal and a non-zero exit, with the spent approval as the reason — **not**
`fingerprint_changed`, which is no longer true. If this releases, C-015 is not implemented the
way `docs/CONTRACT-CHANGES.md` says it is, and that is the most important bug this project could
have.

## 5. A fresh review, which is a new decision and not a revival

```bash
python3 -m agent.gate show dev-stale-cache-01-live-06
```

```bash
python3 -m agent.gate approve dev-stale-cache-01-live-06
```

This mints a **new** approval id. `ap-0001` stays spent in the log forever. Use your own reviewer
identity; the committed fixtures use "Priya Raman, on-call engineer" and that name belongs to the
fixtures, not to a real decision.

```bash
python3 -m agent.gate release dev-stale-cache-01-live-06
```

## 6. Confirm the log grew and nothing vanished

```bash
shasum -a 256 evidence/approvals/gate-log.jsonl
```

The hash changes — entries were appended. That is correct.

```bash
wc -l evidence/approvals/gate-log.jsonl
```

Expect **more** than 22 lines, never fewer.

```bash
python3 -c "from api import reader; d = reader.gate_log(); print(d['total'], d['total_genuine'], d['flagged'], d['refusals_genuine'])"
```

---

## Two cautions

**`gate evidence` used to write.** It rebuilt `proposal.json` and so restarted the 30-minute
approval window, which is how a machine-written entry got into the real log (C-012). It is
read-only now, but if you want to inspect without any chance of a side effect, read
`evidence/runs/dev-stale-cache-01-live-06/` directly.

**This changes the demonstration.** The spent approval against a *mismatched* fingerprint is the
state the console currently shows and the packet currently describes. After step 5 the run has a
live approval and possibly a release, and the screenshots in `docs/screenshots/` no longer match
what the console displays. If you want both, take the fresh screenshots after step 5 and keep the
current set — or run steps 0–4 only, which answer the question and leave the demonstration
standing.
