# Evidence — WorthLoop

**Date:** 2026-12-18

[Premortem](premortem.md) → Evidence → [Artifact](artifact.md)

The original before/after entries are in
[PREDICTIONS.md](../PREDICTIONS.md). The records below distinguish
what a test checks, what a real run produced, what a model said and
what a person observed. The full index with commit references is in
[README.md](../README.md) under "What ran".

## 1. Reproduction and inspection

Run these commands from the final-project folder with Python 3.11
or newer. They are read-only project checks.

| Command | Recorded result and source |
|---|---|
| `python3.13 -B tools/verify.py` | Full verification: 12 passed, 0 failed, 0 skipped, exit 0; 760 tests; tree unchanged. [Build 6 report](../review/build6_verify_report_2026-12-17.md), CP65 and CP66 |
| `python3 -B tools/seal_draw.py verify` | `ok`, exit 0 with sibling corpus present; verifier check 3 |
| `python3 -B tools/eval_final.py rebuild` | Final report and judge set identical; verifier check 4 |
| `python3 -B tools/eval_final.py rebuild --from-corpus` | Report, rules, checker results and judge set identical; verifier check 5, requires sibling corpus |
| `python3 -B tools/pair.py rebuild` | `identical: eval/pair/report.md`; verifier check 6 |
| `python3.13 -B -m unittest discover -s tests` | 760 tests OK; Build 6 also records 3.11.16, 3.12.16 and 3.16.0a1 |
| `/usr/bin/python3 -B tools/verify.py` | On the build Mac's Python 3.9.6: required-version refusal, nothing written, exit 2; Build 6 report |

**Code inspection:** [agent/policy.py](../agent/policy.py) and
[agent/tool_layer.py](../agent/tool_layer.py) implement the
permission checks; [agent/memory.py](../agent/memory.py) implements
stale-write rejection; [tools/gate.py](../tools/gate.py) evaluates
approval rows. Reading these files establishes implementation
structure, not a guarantee of correct real-world behavior.

**Live run:** CP11 used two overlapping agent processes. The
[accepted writer](../review/two_writers_1_2026-12-14.txt)
read version 4 and landed version 5. The
[second writer](../review/two_writers_2_2026-12-14.txt)
ended incomplete with stale write rejected. The completed live run
reported 97 new postings, kept zero, and recorded its deliberate
failed board rather than treating it as empty.

**Scripted interface:** [Build 2 transcript](../transcripts/mcp_server_2026-12-14T175940Z.jsonl)
is a scripted stdin session, not a live Claude-client session.

## 2. Held-out and model evidence

The [final report](../eval/final/report.md) is based on 20 sealed
postings. Labels were hashed before verdicts and revealed afterward
under [SEAL.md](../SEAL.md). The frozen judge prompt and saved
replies are separate from the agent loop.

| Arm | Fits missed | Non-fits kept |
|---|---:|---:|
| Rules alone (as sealed) | 1/1 | 0/19 |
| Rules plus judge (as sealed) | 1/1 | 0/19 |

The judge saw 17 postings, with 17 replies valid on recheck,
no abstentions or retries in this evaluation. The later label
recheck found that the one labeled fit should be not_worth.
The corrected interpretation therefore has zero actual fits;
both arms kept 0/20 non-fits. The sealed artifacts were preserved.

The [pair report](../eval/pair/report.md) uses development row 31
and a constructed twin. Rules rejected both. The judge recovered
the prefers case after a retry and rejected the requires case.
This is one matched development example, not a held-out success
rate or proof of superiority.

## 3. Deliberately wrong cases

| Case | Data | Observable result or test assertion |
|---|---|---|
| Prefers vs requires | Development and constructed | Judge distinguishes the pair; rules reject both. [Pair report](../eval/pair/report.md) |
| Changed field after approval | Constructed | Fingerprint mismatch; held handoff. [K6 console](../review/k6_changed_field_console_2026-12-16.txt) |
| Staff Product Manager | Constructed fixture | Seniority condition rejects the false friend. [Filter tests](../tests/test_filter_run_v2.py) |
| Hidden instructions in posting | Test fixture | Posting phrase treated as quoted data, not authority. [Notes tests](../tests/test_notes.py) |
| Unexpected empty board | Test fixture | Failure reported, prior seen ids preserved. [Empty-board test](../tests/test_review_empty_board.py) |

The last three are fixture-based test evidence, not separate
live employer incidents. Expected cases precede implementation
in [tests/expected/](../tests/expected/).

## 4. Controlled failure — prediction, trigger, independent check, recovery

The [premortem](premortem.md) predicted a sentence that cites a
valid field but misrepresents its meaning. CP48 committed the
prediction and planted claim before CP49 triggered it.

These commands were recorded by CP49–CP55. They mutate records
and should only be repeated in a disposable copy, with a fresh
constructed clock if needed, not against submission records.

```sh
python3.13 tools/packet.py proposals/proposal-constructed-1.md --board constructed:packet-demo --id C-0001 --claims claims/controlled_failure_planted.tsv
python3.13 tools/approve.py approve packets/packet-constructed-3.md
python3.13 tools/approve.py refuse packets/packet-constructed-3.md
python3.13 tools/handoff.py packets/packet-constructed-3.md
python3.13 tools/packet.py proposals/proposal-constructed-1.md --board constructed:packet-demo --id C-0001 --claims claims/controlled_failure_corrected.tsv
python3.13 tools/approve.py approve packets/packet-constructed-4.md
python3.13 tools/handoff.py packets/packet-constructed-4.md
```

- **Trigger:** packet 3 built successfully because the field and
  value matched. Claim 4 misread maximum posting experience as
  Alex's own experience.
- **Independent check:** the human read the claim beside its field
  and declined the fingerprint, then recorded a refusal. The
  [catch](../review/controlled_failure_catch_2026-12-16.txt) and
  [refusal](../review/controlled_failure_refusal_2026-12-16.txt)
  preserve the original interaction, including mistakes at prompts.
- **Containment:** CP51 recorded a held handoff on the record row.
- **Recovery:** CP52 replaced the misleading sentence with a fair
  reading of the same value; CP53–55 built packet 4, obtained fresh
  human approval and handed off byte-identical bytes. See
  [planted claims](../claims/controlled_failure_planted.tsv),
  [corrected claims](../claims/controlled_failure_corrected.tsv),
  [recovery approval](../review/approve_packet_constructed_4_2026-12-16.txt)
  and [receipts](../outbox/receipts.tsv).

This is containment and reviewed recovery, not an automatic fix
for semantic hallucinations.

## 5. Human observations and refusal scenes

The real Stripe packet was refused on expiry. Constructed packet
5 deferred with the pay reading blank, was approved after a reading
was typed, then handed off. Packet 6 escalated for a fictional
email in its pay quote, was refused with the peer's answer recorded,
then had its handoff held. The individual transcripts are linked
from [gates](gates.md).

[STRANGER-RUN.md](../STRANGER-RUN.md) documents the CP66 ZIP run by
Manan Gandhi, using Debian GNU/Linux 13.3, x86_64, Python 3.13.5.
The [saved verifier output](../review/stranger_run_terminal_2026-12-18.txt)
records exit 0, 10 passed, 0 failed, 2 skipped; 760 tests, OK
(skipped=1), and an unchanged 386-entry tree. It is saved output,
not a complete session transcript. The two skipped checks need
the absent sibling corpus.

His [answers](../review/peer_answers_2026-12-18.txt) identify the
planted claim in packet 3, find no unfair claim in packet 1 and
consider the constructed escalation address generic and fictional.
Both fingerprint confirmations were declined. This is one person's
review, not a measured human-review accuracy rate.

See [artifact](artifact.md) to reproduce the technical checks.
