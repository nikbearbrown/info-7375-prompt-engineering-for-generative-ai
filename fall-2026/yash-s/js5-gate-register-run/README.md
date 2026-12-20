# Job-Search Agent 5 — The Gate, the Register, and the Supervised Run

*INFO 7375, Fall 2026, Yash Saraf. Drafted by Claude Code on 2026-12-13. Citations such as [C10] point to [the claim-to-evidence graph](claims/CLAIM-GRAPH.md).*

JS5 puts a human approval gate between my JS1–JS4 job-search agent's **proposal** and anything counting as **approved**. It adds a register of rules about data and people, one supervised live run with my own review, a 53-case evaluation set, and a controlled failure that I predicted, triggered on copies and recovered from. The persona is fictional: **Priya Nair**. No real résumé is used.

**Status (2026-12-13, evening):**
- **Done:** the gate, the run, my review, the evaluation, the controlled failure, and the independent review with a factual check of each of its 14 findings.
- **Confirmed by me on 2026-12-13** (drafted by Claude Code): my verdicts and Gap Account, my decision (**NARROW**), the transfer reflection, my FRICTIONAL entries.
- **Signed:** SIGNED — NARROW, by me, on 2026-12-13 ([SIGNOFF.md](SIGNOFF.md)).
- **Known defects, disclosed and not fixed:** see [Known limits](#known-limits-unresolved).

## Language and toolchain

- **Python 3, standard library only.** No third-party packages and no model API: the agent calls no model.
- **Interpreters:** run on Python 3.9.6 (`/usr/bin/python3`) and 3.13.5 (Anaconda), on macOS 26.5.
- **Network isolation:** offline checks run inside macOS `sandbox-exec`, which denies all outbound network. The tests also load their own guard ([`tests/netguard/`](tests/netguard/)).
- **History:** git 2.50, used read-only by `claim_graph_check.py` for commit order.
- **JS1–JS4 are reused in place and never changed.** JS4 is pinned by sha256 at commit `afc7b424` ([`reuse.py`](reuse.py)).

Set `PYTHONDONTWRITEBYTECODE=1` so no `__pycache__` is written. To match my checks, run offline commands under the sandbox:

```bash
SB='(version 1)(allow default)(deny network-outbound (remote ip "*:*"))'
PYTHONDONTWRITEBYTECODE=1 sandbox-exec -p "$SB" python3 -B <command>
```

## Exact commands

**Offline (no request is made):**

```bash
python3 -m unittest discover -s tests -v          # the offline tests
python3 wrong_versions.py                         # planted wrong versions: each must make a test fail
python3 claim_graph_check.py                      # every report claim against its records
python3 link_check.py [--list]                    # every relative link in the documents
python3 run_js5.py preflight                      # pins, pause and memory before a live run
python3 gate.py show   --proposal prop-js5-live-2026-12-12 --batch 1
python3 gate.py status --proposal prop-js5-live-2026-12-12
python3 pause.py status
python3 evaluation_set.py show L06                # one evaluation case, read-only
python3 evaluation_set.py run                     # only after my labels are committed
python3 independent_check.py --genuine . --control demo/controlled-failure/control --mutated demo/controlled-failure/mutated
```

**Live, or writing records. Each was run once, under supervision; do not re-run them casually:**

```bash
python3 run_js5.py live --run-id js5-live-2026-12-12 --seed 20261212                  # LIVE: allow-listed GETs only
python3 approve.py --proposal <id> --approver "Yash Saraf" --confirm <12 hex> \
        --decide <board>:<id>=approve|refuse|defer|escalate ...                        # mine only
python3 gate.py apply --proposal prop-js5-live-2026-12-12 --live                     # LIVE: P7, at most 14 GETs
python3 pm1_demo.py trigger                                                           # SYNTHETIC, on copies; runs once
python3 approve.py --root demo/controlled-failure/mutated ...                         # my decision in the copy
python3 pm1_demo.py recover                                                           # SYNTHETIC, on the copy
python3 review/run_review.py --copy-dir <new folder> [--launch]                       # dry run; --launch sends the copy to Anthropic (ran once)
python3 pause.py pause|resume --by "Yash Saraf" --reason "<why>"                      # mine only
```

## What ran

- **The order** is checked against git: predictions, then APPROVAL.md, then the gate code [C01] [C02]. The proposal came before my approval, and my approval before the gate [C12]. My labels came before scoring [C19]. My PM1 prediction came before the trigger [C25].
- **The live run (LIVE, 2026-12-12 19:24:54 EST)** [C03]:
  - Anthropic listed 718 postings (98 new, 52 no longer listed) [C04]; OpenAI listed 904 (73 new, 56 no longer listed) [C05].
  - Every request was on the allow-list [C06].
  - The 8 Anthropic postings that were looked up answered 404 [C07].
  - The S12 checks passed [C08].
  - A real stale memory write was rejected [C09].
- **The proposal:** 1,622 postings evaluated, 44 proposed (all `review`), 10 reviewed, 34 deferred [C10]. Fingerprint `f39a3a95d419…`, with 24-hour expiry [C11].
- **My review:** 2 approve, 8 refuse [C13]. The gate added the 2, using 2 allow-listed GETs [C14] [C15], and both were live when added [C16]. They stay `review`, not eligible [C17].
- **The evaluation:** 33 of 53 cases recorded as skips (**62.3%**), 16 of them by the liveness rule rather than the agent; 3 escalated; 53 of 53 agreement [C20] [C21]. In the live run the agent itself skipped 97.2% [C39]. That is **weak evidence of correctness**, explained in [evidence.md §5](packet/evidence.md#5-the-evaluation-set-live-historical-and-synthetic) [C22] [C23] [C38: unsupported].
- **The controlled failure, PM1 (SYNTHETIC):**
  - One changed location in a copy made the gate refuse the stale approval under P2 [C26] [C27]. The unchanged control was accepted [C28].
  - The independent checker agreed [C29].
  - My fresh refusal was the recovery [C30] [C31]. Nothing genuine changed [C32].
- **Tests and wrong versions:** [C33].
- **The independent review:** one fresh Claude session, read-only, with my predictions withheld [C42].
  - It made 14 findings ([verbatim](review/independent-review-2026-12-13.response.md)), each checked in [review/REVIEW-CHECK.md](review/REVIEW-CHECK.md).
  - My verdicts and Gap Account are in [packet/audit-note.md](packet/audit-note.md).
  - It led to dated corrections in APPROVAL.md §8, REGISTER.md, the pre-mortem, the action-surface map and gates.md, made without rewriting the originals.
- **My decision:** **NARROW**: supervised collection and proposals for my manual review only ([transfer-reflection](packet/transfer-reflection.md)).

## Known limits (unresolved)

- **The shortlist is not maintained** after an item is added. A later refusal or removal does not take it off, and a revocation applies only at the next apply [C41].
- **The authorization rules miss common phrasings,** such as "not able to sponsor" and "eligible for a security clearance". Such postings reach my review as "unknown" [C40].
- **P7 keeps no raw evidence** of the listings it checked (review F8).
- **A hand-deleted pause** resumes without a record (review F10).
- **The contest route is incomplete** ([REGISTER.md](REGISTER.md)).
- **Not claimed:** Priya's eligibility for any role [C37: unsupported], or that the evaluation proves the agent right [C38: unsupported].

## Where things are

| | |
|---|---|
| Policy | [APPROVAL.md](APPROVAL.md) (the gate), [REGISTER.md](REGISTER.md) (data, owners, the never-list, people, deferral) |
| The packet (Chapter 15) | [brief](packet/brief.md) · [data-boundary](packet/data-boundary.md) · [action-surface map](packet/action-surface-map.md) · [plan](packet/plan.md) · [gates](packet/gates.md) · [pre-mortem](packet/pre-mortem.md) (with the controlled-failure prediction and Results) · [evidence](packet/evidence.md) · [artifact](packet/artifact.md) · [audit-note](packet/audit-note.md) · [transfer-reflection](packet/transfer-reflection.md) |
| Claim-to-evidence graph | [claims/CLAIM-GRAPH.md](claims/CLAIM-GRAPH.md), [claims/claim-graph.json](claims/claim-graph.json), and the orphan claim I removed: [claims/orphan-removed.md](claims/orphan-removed.md) |
| Records | `runs/`, `memory/`, `proposals/`, `approvals/`, `shortlist/`, `evaluation/`, `demo/controlled-failure/` |
| Check outputs | [`checks/`](checks/), one dated folder per check |
| My log | [FRICTIONAL.md](FRICTIONAL.md) |
| Sources and Claude's contributions | [SOURCES.md](SOURCES.md) |
| Notes where the build had to be more specific than APPROVAL.md | [review/IMPLEMENTATION-NOTES.md](review/IMPLEMENTATION-NOTES.md) |
| The independent review | [prompt](review/independent-review-prompt.md), [verbatim response](review/independent-review-2026-12-13.response.md), [metadata](review/independent-review-2026-12-13.meta.json), [factual check](review/REVIEW-CHECK.md) |
| Decision and sign-off | [transfer-reflection](packet/transfer-reflection.md), [SIGNOFF.md](SIGNOFF.md) (signed, NARROW, 2026-12-13) |

## Boundaries

- **The agent never applies, emails, messages or logs in.** It sends nothing to employers, and approval only adds an entry to a local file ([REGISTER.md](REGISTER.md)).
- **Requests:** only public, allow-listed GETs to Anthropic's (Greenhouse) and OpenAI's (Ashby) job boards.
- **Data:** no real résumé, contacts or transcripts are in this folder; `review/local-only/` is git-ignored.
