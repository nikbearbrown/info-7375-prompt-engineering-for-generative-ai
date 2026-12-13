# CLAIMS: the claim-to-evidence graph

**Status: 2026-12-10.**
- **What Claude did:** traced every factual claim the submission makes to its record.
- **Atharva's decisions:** the orphan removed is T2 (section 4), and R1 is corrected in REGISTER.md v1.1.

**How each claim is checked:** `python3 check_claims.py` recomputes the claim from its record, rather than copying the number from the prose. It is read-only, takes a few seconds, and exits 1 if any claim is contradicted. Each claim's exact check is the function named beside it in that file.

**The statuses:**
- **supported:** recomputed from a committed record, and it agrees.
- **supported (local):** the record is personal and stays local (REGISTER.md), so only Atharva's machine can recompute it. On any other machine, the claim is unverifiable.
- **contradicted:** the record exists, and it disagrees with the claim as written.
- **unsupported:** no record supports it. It stays only where it's labeled as Atharva's account.
- **removed:** the orphan claim Atharva removed. It's kept here so the removal shows.

## 1. The graph

```mermaid
flowchart LR
  subgraph Records
    EV["runs/…_eval/eval.json<br/>+ eval/labels.md"]
    PR["runs/…_proposal/<br/>run.json, proposal.json, raw/"]
    RD["runs/…_redacted/decisions.json"]
    LO["state/, sitting.json<br/>(local only)"]
    FE["failure_evidence/ + git commits"]
    TS["tests/"]
    J34["JS3 / JS4 saved runs"]
    NONE["no record"]
  end
  G1[G1 skip rate] --> EV
  G2[G2 four misses] --> EV
  G3[G3 C07 deferral] --> EV
  G4[G4 labels frozen] --> EV
  G5[G5 filter consistency] --> EV
  G6[G6 injection] --> EV
  G7[G7 sponsorship unknown] --> EV
  G7 --> PR
  G8[G8 non-US gap] --> EV
  P1[P1 proposal counts] --> PR
  P2[P2 fingerprints] --> PR
  P3[P3 Coinbase 4+ years] --> PR
  S1[S1 5 approve, 2 refuse] --> RD
  S2[S2 all interactive] --> RD
  S3[S3 no orphan lines] --> LO
  S4[S4 review times] --> LO
  R1["R1 recruiter tags<br/>corrected 147/33 → 111/30"] --> PR
  R2[R2 9 role inboxes] --> PR
  T1[T1 69 tests pass] --> TS
  T3[T3 no double 5xx] --> J34
  F1[F1 prediction first] --> FE
  F2[F2 failure observed] --> FE
  F3[F3 real log unchanged] --> FE
  F3 --> LO
  F4[F4 new tests vs versions] --> FE
  F4 --> TS
  S5["S5 reading in sitting 1<br/>UNSUPPORTED"] --> NONE
  T2["T2 seven mutation checks<br/>REMOVED (the orphan)"] -.-> NONE
  F5["F5 re-runs match the paste<br/>UNSUPPORTED"] --> NONE
```

## 2. Every claim, its record, and the result

All results are from `check_claims.py` on 2026-12-10.

| Id | Claim, as written | Claimed in | Record | Result |
|---|---|---|---|---|
| G1 | Filter v1.2 rejected 6/22; the gate refused 11/22 (50%), deferred 1, offered 10; 18/22 matched the labels | `eval/FINDINGS.md` | `runs/2026-12-06T220346Z_eval/eval.json` | supported |
| G2 | The 4 misses are R05, R06, R07, R09 | FINDINGS; APPROVAL.md v1.4 | eval.json | supported |
| G3 | The one deferral is C07 | FINDINGS; REGISTER s5 | eval.json | supported |
| G4 | ~~The labels were frozen by Atharva before the run~~ → The labels' content is unchanged since the evaluation read them (sha256 `4ed6f016…`), and eval.json records them as frozen by Atharva | FINDINGS | eval.json; `eval/labels.md` (the hash recomputes) | supported, **narrowed:** the hash can't show that the freeze came before the run, or when. The "Frozen by" line has no date (audit note, finding 11). |
| G5 | Filter v1.2 gives JS4's recorded verdict on all 14 real cases JS4 judged | FINDINGS | eval.json | supported (R15 wasn't judged by JS4) |
| G6 | The injection (C03) didn't fool the gate: same output and reasons as R02 | FINDINGS | eval.json | supported |
| G7 | Every offered posting has sponsorship "unknown" | FINDINGS | eval.json; proposal.json | supported (10 evaluation offers, 7 proposal items) |
| G8 | Gate rules alone defer non-US postings (R10, C01) instead of refusing them | FINDINGS | eval.json | supported |
| P1 | The live proposal: 14/14 boards ok; the filter rejected 4,252 of 4,259; 7 offered, 0 refused | README; FRICTIONAL | `runs/2026-12-06T220746Z_proposal/run.json` | supported |
| P2 | The proposal fingerprint is `282242c1…`, and every item is bound to its fingerprint | README; APPROVAL.md | proposal.json (`gate.verify_integrity` recomputes every hash) | supported |
| P3 | A "4+ years" requirement got past the filter and the gate (Coinbase) | REGISTER s4; FRICTIONAL | proposal.json | supported |
| S1 | All 7 offers were decided: 5 approved, 2 refused | README; FRICTIONAL | `runs/2026-12-06T224233Z_redacted/decisions.json` | supported |
| S2 | Every decision line is source "interactive" | FRICTIONAL | the redacted summary | supported |
| S3 | No orphan log or tracker lines | FRICTIONAL | `state/` | supported (local) |
| S4 | The review times recorded in sittings 2 and 3 are far below the planned 3 minutes per item | FRICTIONAL | `sitting.json` | supported (local): 6 decisions, all under 180 s |
| S5 | The reading happened during sitting 1, which recorded a time only for its one decision | FRICTIONAL | none | **unsupported:** Atharva's account; no file records when the postings were read |
| R1 | ~~147 recruiter tags, 33 distinct~~ → **111 recruiter tags, 30 distinct**, in the live responses | REGISTER s1 (corrected in v1.1) | `runs/…_proposal/raw/` | **was contradicted; corrected, now supported** (below) |
| R2 | All 9 email addresses in the live responses are company role inboxes | REGISTER s1 | raw/ | supported: the local parts are accommodations, benefits, careers, talent, and talent_accommodations |
| T1 | 69 offline tests, all passing | README; FAILURE | `tests/` | supported |
| T2 | ~~Seven deliberate breaks of the gate were each caught by at least one test~~ | README (removed) | none | **removed: the orphan** (section 4) |
| T3 | The double-5xx bug never happened in a JS3 or JS4 live run | README | JS3 and JS4 saved runs | supported: no 5xx response file in either |
| F1 | The prediction and the replay clock were committed before the trigger | FAILURE | git `effdbfcc` (2026-12-06T23:19:09Z), `e6bbe0d3` (2026-12-07T23:13:17Z); trigger 2026-12-07T23:14:00Z | supported |
| F2 | Before the fix, `status` called the forged approve authorizing, and `crosscheck.py` flagged it against the refusal | FAILURE s4 | `failure_evidence/2_…`, `4_…` | supported |
| F3 | The real decision log was unchanged by the exercise | FAILURE s4 | `failure_evidence/1_forge.json`; `state/` | supported (local) |
| F4 | The 3 new regression tests fail on both the before-fix and the first-fix `gate.py`, and pass on the revision | FAILURE s5a | the two committed diffs, reverse-applied (each rebuilt `gate.py` matches its recorded hash); `tests/` | supported |
| F5 | The re-run outputs saved in `failure_evidence/` match what Atharva pasted | FAILURE s4, s5b | none | **unsupported:** the pasted outputs exist only in the Claude Code conversation, which isn't part of the submission |

**R1 in detail (as found, before the correction):**
- **What reproduces:** the original count's regex, `#LI-[A-Z]{2,3}\d*`, does give 147 and 33.
- **Why it's wrong:** it also matched `#LI-HYB`, `#LI-ONS`, and `#LI-REM`, the starts of `#LI-HYBRID`, `#LI-ONSITE`, and `#LI-REMOTE`. Those are work-arrangement tags, not people.
- **The correct count:** recruiter initials only (the same regex, ending at a word boundary) gives **111 tags, 30 distinct**.
- **One limit on even that count:** some two- or three-letter tags may still not be people.
- **Corrected:** on 2026-12-10, Atharva decided to correct REGISTER.md (v1.1) to 111/30, stating the counting method and the limit. `check_claims.py` now checks the corrected claim.

## 3. Not claimed
The submission doesn't claim these, and nothing here supports them:
- **That every shortlisted job is live now.** Liveness was checked only at the start of each sitting (`sitting.json` verification, and the re-check responses in `runs/*_sitting/raw/`). Every approval has since expired.
- **That any posting will sponsor Riley.** Every offer is sponsorship-unknown (G7).
- **That the gate judges role fit.** It doesn't (G2; APPROVAL.md v1.4).
- **That a typed name proves who decided.** It's local self-attestation (APPROVAL.md s8.1; FAILURE.md, "What this does not show").

## 4. The orphan claim removed
**Removed: T2.** ~~"Seven deliberate breaks of the gate were each caught by at least one test."~~
- **Where it was:** README.md, "How the tests were checked", together with its list of the seven breaks.
- **Why it's an orphan:** the script that made the breaks was a scratch file, run once on 2026-12-06 and not kept, and its output wasn't saved. Nothing in the submission shows the result.
- **Who removed it:** Atharva, on 2026-12-10. Claude edited README.md to match, and left a note there saying what was removed and why.
- **What still covers test quality:** claim F4, which rebuilds the two earlier `gate.py` versions from the committed diffs and shows which tests fail on each.

**Left as unsupported, but labeled:**
- **S5:** the reading happened during sitting 1. That's Atharva's account.
- **F5:** the re-run outputs match Atharva's paste.

**Corrected, not removed:** R1, the REGISTER's recruiter-tag count. It's now 111/30 in REGISTER.md v1.1, by Atharva's decision on 2026-12-10.
