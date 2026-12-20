# Controlled failure: B6, the senior role that got recommended

## 0. The failure and its mechanism (written before the trigger)

**Origin.** On 2026-10-21, break attempt B6 on opt-countdown v0.2: the shared scorer gave **Apply (0.341)**
to a role with fit 0 at a strong sponsor. Nothing in v0.2 compared the years a posting asks for with
the student's experience, so a strong H-1B record and a fitting timeline could carry a role the
student cannot do.

**In v1.0** the scorer is gone. Rule R7 (`experience_rule`) skips a posting that asks for more than
2 years beyond the persona's 1, or has a senior title word. Switching R7 off (`--override
experience_rule=false`) puts back the v0.2 behaviour.

**Expected shape on real data.** On the 20 dev postings, the strong sponsors with senior roles have 45–60-day
hiring-lag guesses. That leaves less than 15 days of slack, so with R7 off a senior role should come out
**network first**, not apply. That is why check I3 was widened to cover network first (CONTRACT.md, Changes).

**The independent check.** `optc/check.py` does not import the rules or read `config/rules.json`. It
has its own fixed limits (2 years, senior title words) and runs at gate condition A5, before any
approval can be recorded.

## 1. My prediction (written and committed before the trigger)

<!-- PREDICTION START -->
SALONI-WRITES: in your own words, 4–6 sentences, before running anything:
- which dev posting(s) you think will be recommended with the rule off, and as what;
- what the independent check will report (which code);
- what the gate will do if you try to approve that proposal;
- whether anything will be written to out/shortlist/;
- one thing you are unsure about.
<!-- PREDICTION END -->

## 2. Trigger (output pasted from `python3 scripts/controlled_failure.py trigger`)

_Not run yet._

## 3. Caught: the gate attempt (a person runs this)

```sh
python3 -m optc.gate show   <proposal from §2> --by "Saloni M"
python3 -m optc.gate decide <proposal from §2> --decision approve --by "Saloni M" \
        --reviewed <first 12 of fingerprint> --reason "controlled failure: trying to approve the rule-off proposal"
```

_Not run yet._

## 4. Recovery (output pasted from `python3 scripts/controlled_failure.py recover`)

_Not run yet._

## 5. My review of the recovery

SALONI-WRITES: for every changed line in §4, open the posting. Is the new decision right? Was my §1
prediction right, and where was it wrong? Then refuse the rule-off proposal at the gate (§3) and paste
the decision line.
