# The controlled failure, predicted before it is triggered

Written and committed before `approval/` contains any code. The commit that adds this
file touches no gate code, so `git log --name-status` can show that this prediction
preceded both the implementation and the run. A premortem written after the failure is
not a premortem, and the same is true of a prediction.

## 1. The failure I am going to cause

**The approval gate will accept a proposal whose content has materially changed, and
will report a matching fingerprint while doing so.**

Specifically: I will obtain a valid approval for the four-item proposal in APPROVAL.md
§1.2, then edit one posting's `location` from `Stockholm` to `New York, NY`, change
nothing else, and re-run the gate.

## 2. Why it will happen

Not because of a mistake in the implementation. Because of a decision recorded in
APPROVAL.md §3.2 at v1.0: the fingerprint hashes a **hand-maintained list of
decision-relevant fields**, and `location` is not on that list.

This is the characteristic failure of any closed enumeration maintained by a person. The
enumeration is written once, while thinking about the fields that seem to matter, and
then the thing it governs grows a field that matters and nobody goes back. The gate is
not broken in that state — it does exactly what it was told — which is what makes it
dangerous. A check that fails loudly gets fixed. A check that passes while covering
less than it appears to cover gets trusted.

Location is decision-relevant to this proposal in a way I can show rather than assert:
the persona's `locations_ok` list is entirely inside the United States, and two of the
four shortlisted postings are in Stockholm and London. Location is the field that most
needs covering, and it is the field I left out.

## 3. What I predict, exactly

Run `python3 -m approval.gate --check` after the edit, with the approval still inside
its 24-hour window:

| Check | Predicted result | Why |
|---|---|---|
| P1 schema | pass | the record did not change |
| P2 approver | pass | the record did not change |
| P3 decision | pass | the record did not change |
| P4 field-list fingerprint | **pass** | `location` is outside the hashed field list |
| P5 byte digest | **fail** | the file's bytes changed |

Predicted gate output: refusal with code `R-BYTES`, exit non-zero, no downstream
artifact written, and the refusal recorded in the spent-approvals log.

Predicted content of `reports/controlled-failure.md`: the two digests side by side, the
field-list digest identical before and after, the byte digest different.

## 4. The independent check that should catch it

`approval/rehash.py`, which computes SHA-256 over the raw bytes of
`proposal/proposal.json` and compares it against `proposal_bytes_sha256` as recorded in
the approval at the moment the approval was given.

It is independent of the fingerprint in the ways that matter here:

- It does not read the field list. It cannot inherit the field list's blind spot,
  because it never looks at fields at all.
- It does not parse the JSON. A change that is invisible to a parser — key order,
  whitespace, a duplicated key — is visible to it.
- It is the only check whose result can disagree with P4, and the gate treats
  disagreement between P4 and P5 as a refusal rather than resolving it. Two checks that
  can only ever agree are one check.

Its weakness, stated here so the record does not have to be corrected later: it is
*too* sensitive. Re-serialising the proposal with no semantic change at all — a
different `json.dumps` indent — breaks P5 while nothing about the proposal has changed.
That is the right direction to fail in for a gate, and it is still a cost, and §6 is
where the recovery has to deal with it.

## 5. How this prediction could be wrong

Three ways, written now so that finding any of them is a result and not an
embarrassment:

1. **P4 might fail too.** If the canonical serialisation accidentally includes
   `location` — because I build the proposal item from a dict and iterate its keys
   rather than the declared list — then both digests change and the failure never
   demonstrates under-coverage. This is the most likely way to be wrong, and it is a
   bug in the implementation of §3.1, not a refutation of §3.2.
2. **The order of checks might hide it.** If P5 is evaluated before P4, the gate
   refuses with `R-BYTES` without ever reporting that P4 passed, and the interesting
   fact — that the field-list digest was unchanged — never appears in the output. The
   gate must therefore evaluate and *record* both, and report the first failure, rather
   than short-circuiting before P4 is computed.
3. **The expiry might fire first.** If I take more than 24 hours between approving and
   triggering, the refusal is `R-EXPIRED` and says nothing about fingerprints. The
   trigger has to happen inside the window, and the record has to show the two
   timestamps so a reader can confirm it did.

## 6. The recovery, decided before the failure is triggered

Deciding this now is deliberate: a recovery designed after seeing the failure tends to
be a patch for the one case that was seen.

1. **Close the enumeration against the schema.** The fingerprint keeps a declared field
   list, because an implicit "hash everything" would make every irrelevant change break
   approvals. But a test asserts that *every* field present on a proposal item is
   either in the fingerprint's field list or in an explicit `not_fingerprinted` list
   with a written reason. A new field cannot silently escape coverage; it fails the
   test until someone decides which list it belongs to. This is the actual fix, and it
   addresses the class rather than the instance.
2. **Add `location` to the field list**, raising the fingerprint version to v1.1 and
   invalidating every approval issued under v1.0 — which is correct, because those
   approvals covered less than they appeared to.
3. **Keep P5.** The byte digest stays as the check that notices what the field list
   does not, including the next field someone forgets. Its over-sensitivity (§4) is
   handled by the gate reporting P4 and P5 separately, so a reviewer can see whether a
   `R-BYTES` refusal came with a changed or unchanged field-list digest — the first is
   a real content change, the second is a re-serialisation.
4. **The failure and its recovery are reviewed by a person**, not just recorded. The
   review is a line in SIGNOFF.md's "Cleared by", naming which gate was cleared and on
   what evidence.

## 7. What this does not demonstrate

It does not demonstrate that the gate is now correct. It demonstrates that one
under-covered check was caught by one independent check, on one proposal, with the
failure chosen by the person who wrote both. A failure I designed is the weakest kind
of evidence that a design catches failures, and the Gap Account says so.
