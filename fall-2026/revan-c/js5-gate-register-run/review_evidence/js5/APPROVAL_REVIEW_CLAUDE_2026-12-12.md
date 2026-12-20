# First review of APPROVAL.md v1 (Claude, 2026-12-12)

**Reviewed:** `js5-gate-register-run/APPROVAL.md` at commit `977b97a`. Its hash matches `before.sha256` (`daa4bda7…`). I also read BRIEF, PLAN, PREMORTEM, ACTIONS and REGISTER at that commit, and the uncommitted `project.py` and `snapshot.jsonl`. I changed none of these files. Revan judges each finding, genuine or not.

Inputs I confirmed:
- `state/js4/postings.json` hashes to `8e3c9bb8…`, the hash `project.py` pins. It is memory v4, written 2026-11-29T04:07:23Z.
- `../.venv/bin/python project.py ..`, run from `js5-gate-register-run/`, reproduces `snapshot.jsonl` byte for byte (243 rows).

## What the rule selects on the real data

I applied APPROVAL.md's selection by hand: present at fetch, JS3 v1 kept, Boston or US remote, and not an explicit sponsorship conflict.

| ID | Status | Fate | Place | Auth (snapshot) | Rule result |
|---|---|---|---|---|---|
| klaviyo:7855793003 | gone_from_listing | kept | Boston, MA | unknown | skipped: not present |
| klaviyo:8041054003 (A07) | present | kept | Boston, MA | unknown | **passes**. It carries `reviewed_phrase` "3+ years…", but no condition in APPROVAL.md uses it |
| klaviyo:8199437003 | present | kept | Boston, MA | unknown | **passes**. New on day 2: no JS3 claim review, and the saved text never mentions years, sponsorship or visas |
| patchmypc:21f4037e… | present | kept | United States, remote | not_eligible_for_sponsorship | skipped: sponsorship conflict |
| patchmypc:a71b827b… | present | kept | United States, remote | not_eligible_for_sponsorship | skipped: sponsorship conflict |

So the queue is **2 items**, exactly the attention budget. Both have unknown sponsorship. 235 of the 243 rows have `auth: unknown`, because JS4 checked authorization on only 8 postings.

Reproduce:

```bash
grep '"fate": "kept"' js5-gate-register-run/snapshot.jsonl
```

## Findings, most important first

### R1 — The contract doesn't say what happens to A07 or to unknown sponsorship, and that decides the real outcome

- **A07.** APPROVAL.md lists "a keyword-only reject" among the cases meant to fool the agent, and `project.py` records A07's "3+ years" phrase. Yet no selection condition reads that phrase. As written, A07 goes into the approval queue. The fictional candidate is early-career.
- **Unknown sponsorship.** APPROVAL.md says "Missing sponsorship evidence stays unknown" and that a real eligibility decision goes to the owner. REGISTER.md says "Unknown sponsorship means ask a person before relying on it". BRIEF says the persona needs sponsorship. One reading keeps the item in the queue with a caveat. The other escalates it.

The two readings give different real runs:

| Reading | Real outcome |
|---|---|
| Unknown → caveat, A07 not excluded | `approved` is possible for A07 and 8199437003, including the known 3+ years mismatch |
| Unknown → escalate | both items escalate, the queue is empty, the run **defers**, and `approved` never happens on real data. Only the F1 run and the tests exercise it |

**Suggested change:** state one reading and write down the expected real disposition of each of the 5 kept rows before the gate runs. Either outcome is defensible. "Escalated: no posting in this batch shows sponsorship" is an honest result. It just has to be predicted, not discovered.

### R2 — "Never persist authority" conflicts with showing a change "under the old yes"

F1 and the assignment ("show what happens when one posting changes") need the old fingerprint to still exist after the change. If nothing is persisted, the replay can only be the operator retyping a fingerprint copied from an earlier screen, which leaves no record.

**Suggested change:** separate *evidence* from *authority*. Write each decision (fingerprint, decision, time, result) to an append-only run record that the gate **never reads** when deciding. The F1 replay then supplies the old fingerprint from that record, the refusal is saved, and a stored yes still cannot authorize anything.

### R3 — The F1 reader's "source" is the snapshot, but the snapshot is not pinned or committed

The binding includes a "source digest" without saying which file it covers. `snapshot.jsonl` and `project.py` are uncommitted and are not in `before.sha256`. F1 edits a title *after filtering*, so a snapshot-based reader catches it. But an edit made to the snapshot itself, or in `project.py`, would be agreed with by every check downstream.

**Suggested change:**
- Name the source digests in the binding: memory `8e3c9bb8…`, the Klaviyo body `66e6f898…`, and the snapshot's own hash.
- Have the independent reader recheck the snapshot rows it uses against `state/js4/postings.json` directly, without importing `project.py`.
- Commit `project.py` and `snapshot.jsonl` before any gate code, so the order of work is visible.

### R4 — The "out-of-area role" can't come from the real Lever postings through the location rule

"US remote" admits both Patch My PC postings on location. The Massachusetts omission sits in the description text, and the projection drops descriptions on purpose (PREMORTEM: "excludes descriptions"). The real out-of-area cases are rejects (Duolingo New York and Pittsburgh, and others). JS3 already rejected those, so they test JS3, not the gate.

**Suggested change:** for each case meant to fool the agent, name the row (real ID, or synthetic and labeled), the expected disposition, and the condition expected to cause it, before the run. Include the valid control (A07 or 8199437003?). If the out-of-area case is a synthetic posting, label it seeded.

### R5 — No order of precedence among refuse, escalate and defer, and no testable trigger for "disputed"

Some inputs meet several conditions: an expired window plus an over-budget queue, or an edited title plus unknown sponsorship. Tests need one answer for each. "Escalate disputed authority or evidence" has no condition a program can evaluate.

**Suggested change:** a fixed order, for example refuse (integrity: edit, digest, window, scope, wrong fingerprint, "no") → escalate (named conditions, e.g. auth unknown for a persona that needs sponsorship) → defer (missing input, empty or over-budget queue) → approve. List the escalation triggers explicitly.

### R6 — The skip-rate stop can't fire, and most skips are inherited

With at most 4 kept rows out of 243, "stop if fewer than half skip" can't fail on this data. Of the skips:
- 236 are JS3 rejects;
- the 58 gone rows are counted too;
- the conditions new in JS5 cause 3 skips (two sponsorship conflicts and the gone keep).

The expected rates are 241/243 overall and 181/183 present-only. PREMORTEM already predicts a "historical denominator" criticism.

**Suggested change:** report the skips by source (JS3 fate / not present / JS5 condition). Say plainly that the embarrassment test comes from the evaluation set, not from the threshold.

### R7 — Pin the exact encoding, the time instants and the sort order

- **Encoding:** name the exact call, e.g. Python `json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")`, so the independent reader can reproduce it. There is no Unicode normalization. A title edited with a lookalike character (Cyrillic "е") changes the hash, which is good. But in a freshly hashed lie it **displays identically**, so the owner's visual check can't see it. Consider showing non-ASCII characters escaped in the card, or flagging them.
- **Time:** ET in December is UTC−5, so the window is `2026-12-12T05:00:00Z` ≤ t < `2026-12-14T05:00:00Z`. Say which clock is used, and let tests inject it.
- **Sort:** "Sort by board and ID" sorts strings. Lever IDs are UUIDs and Greenhouse IDs are digits; sorting the `board:id` string is fine if that is what is meant.

### R8 — "Recheck at decision time" doesn't say what is rechecked

There are zero requests, so liveness can't be rechecked. Present means "present at the 11-29 fetch". A recheck can cover the memory and snapshot hashes, the policy text hash, the window, and the fingerprint recomputed from the displayed items. Name those.

### R9 — Links

APPROVAL links `ARTIFACT.md`; BRIEF links `EVIDENCE.md` and `TRANSFER.md`; PLAN links `AUDIT.md`. None exist yet. That is expected now, but each has to resolve, and say what its link claims, before submission.

## Step 1 coverage (assignment text vs. APPROVAL.md v1)

| Requirement | v1 | Gap |
|---|---|---|
| Exact proposal content, scope (boards, date), expiry | yes: boards, 11-29 04:07:22Z, window to Dec 14 | content is "the exact ordered JSON" in ARTIFACT.md, not yet written |
| Predicate: what counts, who, what stops it | yes | "disputed" is not testable (R5); old yes vs not persisting (R2) |
| Fingerprint, and a changed posting | yes, F1 | the source digest is not named (R3); encoding (R7) |
| Refuse / defer / escalate | yes | no precedence (R5) |
| Evaluation set, skip rate ≥ half, what fooled it | named categories | rows and expected outcomes not fixed (R1, R4); the threshold can't fire (R6) |
| Attention budget and overflow | 2 cards, ~5 min each, defer and rescope | none |

## Counterexample

On the current data, under the "unknown → escalate" reading that REGISTER.md implies, the real run produces **no approvable item**. The gate's `approved` path, which is the subject of Step 1, would then be shown only on synthetic or edited input. That is acceptable only if APPROVAL.md says so before the run.
