# Gates

Every human approval in this system, and what the approver was looking at when
they gave it.

There is exactly one gate. It has three commands — `show`, `approve`,
`release` — and they live in [agent/gate.py](../agent/gate.py). Nothing else in
the project asks a person for permission.

---

## 0. State of the record

**Updated 2026-12-19.** This section read, from 2026-12-14 until 2026-12-17:

> **No approval has ever been granted.** `evidence/approvals/` contains one file,
> [gate-log.jsonl](../evidence/approvals/gate-log.jsonl), and its single line is a `show` event
> for run `demo-integration` on 2026-12-14. There is no `ap-0001.json` and no `approve` event
> anywhere in this repository.

That is no longer true, and the paragraph is kept because a document that quietly updates its own
history is not evidence of anything. **One approval has been granted**, by Ashwin at a real
terminal on 2026-12-17, and the interesting part is what happened to it afterwards:

| | event | outcome |
|---|---|---|
| 1 | `approve` | `ap-0001` granted against fingerprint `1840cf23…` |
| 2 | `release` after an unrelated deploy landed | **refused**, `fingerprint_changed` — the world moved under the approval |
| 3 | `release` after the evidence was restored byte for byte | **refused**, `approval_spent` — restoring evidence is not restoring authorization |

All three are in [gate-log.jsonl](../evidence/approvals/gate-log.jsonl), which is append-only. No
`release` has ever succeeded for any run, and the happy path of `approve` is still not scripted
anywhere: it refuses when stdin is not a terminal, deliberately, so nothing in this repository can
produce an approval without a person.

---

## 1. What the approver sees

`gate approve` prints six lines before it asks anything
([agent/gate.py:508-514](../agent/gate.py)):

```python
stdout.write("\n")
stdout.write("Proposal   %s   (run %s)\n" % (proposal["proposal_id"], run_id))
stdout.write("Diagnosis  %s\n" % proposal["diagnosis"])
stdout.write("Action     %s\n" % json.dumps(proposal["action"], sort_keys=True))
stdout.write("Claims     %s\n" % ", ".join(proposal["claims"]))
stdout.write("Fingerprint %s\n" % expected)
stdout.write("Window closes %s\n\n" % iso(built_at + WINDOW))
```

Then it asks for four things, in order
([agent/gate.py:516-557](../agent/gate.py)):

| Prompt | Refusal if empty or wrong | Line |
|---|---|---|
| `Your name: ` | "an approval needs a name" | [agent/gate.py:516-519](../agent/gate.py) |
| `First 12 characters of the fingerprint: ` | "that is not this proposal's fingerprint prefix; nothing approved" | [agent/gate.py:521-545](../agent/gate.py) |
| `Your statement (what you are approving, and why): ` | "an approval needs a statement" | [agent/gate.py:547-552](../agent/gate.py) |
| `Type APPROVE to approve: ` | "not approved (the word APPROVE was not typed)" | [agent/gate.py:554-557](../agent/gate.py) |

The approval record stores the name, the statement, the **full** fingerprint
even though only twelve characters were typed, and both timestamps
([agent/gate.py:572-583](../agent/gate.py)). The key order is
[contracts/CONTRACT.md:104-113](../contracts/CONTRACT.md)'s.

The binding between "what the approver saw" and "what is approved" is the
fingerprint prefix. The source says why twelve: "Twelve hex characters is 48
bits: short enough to retype from a screen without copy-paste, long enough that
nobody guesses it or confuses two proposals"
([agent/gate.py:52-55](../agent/gate.py)). `APPROVE` is case-sensitive on
purpose — "it must be a deliberate act, not a reflexive `y`"
([agent/gate.py:57-59](../agent/gate.py)).

Tested: a wrong prefix, a prefix one character short, and *another proposal's*
prefix are each refused
([tests/test_gate.py:275](../tests/test_gate.py),
[tests/test_gate.py:286](../tests/test_gate.py),
[tests/test_gate.py:297](../tests/test_gate.py)).

---

## 2. The three versions

### 2.1 `evidence_version` — the bytes the claims point at

[contracts/CONTRACT.md:96](../contracts/CONTRACT.md): "sha256 over the sorted
evidence_ids and their sha256s".

It covers exactly the evidence cited by the claims the proposal names — "no
more (unrelated evidence must not invalidate an approval) and no less (anything
the proposal leans on must)" ([agent/gate.py:216-221](../agent/gate.py)).

It is computed from **live bytes, not stored ones**. The sha256 inside a stored
EvidenceRecord is frozen at collection time, so hashing those "would give the
same answer forever and release could never notice that a cited log line had
changed" ([agent/gate.py:246-250](../agent/gate.py)). Instead every cited
locator is re-read and re-hashed through
[`checker.live_sha256`](../agent/checker.py)
([agent/checker.py:207-219](../agent/checker.py)), and a locator that no longer
resolves contributes the sentinel `MISSING`
([agent/gate.py:263-269](../agent/gate.py),
[agent/fingerprint.py:59](../agent/fingerprint.py)). The sentinel is not valid
hex, so it can never collide with a real digest.

This reading is recorded as a deliberate choice in
[docs/CONTRACT-CHANGES.md:75-77](../docs/CONTRACT-CHANGES.md) (C-003.2).

Sorting is on the evidence id, "so the digest does not depend on the order in
which the agent happened to collect things"
([agent/fingerprint.py:149-150](../agent/fingerprint.py)). The same id appearing
twice with two different digests raises rather than silently picking one
([agent/fingerprint.py:157-164](../agent/fingerprint.py)).

### 2.2 `world_version` — the deploy list

[docs/CONTRACT-CHANGES.md:32](../docs/CONTRACT-CHANGES.md): "sha256 over the
ordered list of every deploy_id in deploys/deploys.json".

**Ordered, deliberately not sorted.** `deploys.json` is an append-ordered
history, so the order is itself information: "the same deploys in a different
sequence describe a different world and must produce a different digest. That is
the opposite of `evidence_version`, which sorts"
([agent/fingerprint.py:180-184](../agent/fingerprint.py)). Tested at
[tests/test_gate.py:474](../tests/test_gate.py).

A deploy log that cannot be read at all hashes as its own marker,
`UNREADABLE`, rather than as "no deploys"
([agent/fingerprint.py:61-64](../agent/fingerprint.py),
[agent/fingerprint.py:191-192](../agent/fingerprint.py)). The two cases are
different worlds. `checker.deploy_ids` returns `None` rather than `[]` for
exactly this reason ([agent/checker.py:166-169](../agent/checker.py)). Tested at
[tests/test_gate.py:449](../tests/test_gate.py).

### 2.3 `fingerprint` — the thing the approver types

[docs/CONTRACT-CHANGES.md:33](../docs/CONTRACT-CHANGES.md): "sha256 over
diagnosis + action + evidence_version + world_version"
([agent/fingerprint.py:229-238](../agent/fingerprint.py)).

Two properties of the encoding are controls, not style:

**Domain separation.** Each hash starts with a version-tagged constant label:
`tracecase/evidence_version/v1`, `tracecase/world_version/v1`,
`tracecase/fingerprint/v2` ([agent/fingerprint.py:47-52](../agent/fingerprint.py)).
The fingerprint label is `v2` because C-001 changed what goes into it, "so a v1
fingerprint can never be mistaken for a v2 one — an approval taken under the old
rule must not satisfy the new one"
([agent/fingerprint.py:49-51](../agent/fingerprint.py)).

**Length framing.** Every field is written as its byte length, a newline, then
the raw bytes ([agent/fingerprint.py:107-112](../agent/fingerprint.py)). Without
it, "a diagnosis ending in `x` with action `y...` hashes the same as a diagnosis
ending in `xy` with action `...`"
([agent/fingerprint.py:28-32](../agent/fingerprint.py)). This matters because
the fingerprint is the only thing standing between an approved proposal and a
changed one. It is pinned by an independent re-implementation in the tests
([docs/CONTRACT-CHANGES.md:78-80](../docs/CONTRACT-CHANGES.md),
[tests/test_fingerprint.py](../tests/test_fingerprint.py)).

`world_version_hex` is a required argument, not optional: "a caller that forgets
it gets a TypeError rather than a quietly weaker fingerprint"
([agent/fingerprint.py:212-213](../agent/fingerprint.py)).

---

## 3. Why `world_version` exists (C-001)

The full record is [docs/CONTRACT-CHANGES.md:8-45](../docs/CONTRACT-CHANGES.md).

**The contradiction.** [contracts/CONTRACT.md:116-118](../contracts/CONTRACT.md)
lists "a new deploy landed" among the changes that must invalidate an approval.
But [contracts/CONTRACT.md:96](../contracts/CONTRACT.md) defines the fingerprint
over *cited* evidence only. A deploy nobody cited has no evidence id, so it
cannot move the fingerprint. "An edit to a cited deploy entry was caught; a
brand-new deploy appended afterwards was not. The two paragraphs contradicted
each other and the implementation could only satisfy one"
([docs/CONTRACT-CHANGES.md:15-17](../docs/CONTRACT-CHANGES.md)).

**Why it matters.** "A person approves 'restart worker-1' having seen the system
as it stood at 18:31. A deploy lands at 18:34. The approval is now a yes to a
world that no longer exists, and nothing would have refused it"
([docs/CONTRACT-CHANGES.md:20-22](../docs/CONTRACT-CHANGES.md)).

**The design that was rejected.** Fold a whole-file digest of every backing
source into `evidence_version`. It was rejected because "a live service writes
log lines continuously, so every approval would expire the moment it was granted
and the gate would be useless. **A gate that always refuses teaches a person to
bypass it**" ([docs/CONTRACT-CHANGES.md:25-27](../docs/CONTRACT-CHANGES.md)).

**The design that was accepted.** Deploys get their own version, separate from
cited evidence, because they are "rare, discrete and causally decisive in a way
that log noise is not" ([docs/CONTRACT-CHANGES.md:28-29](../docs/CONTRACT-CHANGES.md)).
The asymmetry is the whole point
([agent/gate.py:276-283](../agent/gate.py)):

> Evidence is hashed only where a claim cites it, so a log line nothing cites
> may churn freely; the deploy list is hashed in full, so *any* deploy —
> including one that lands after the proposal was built and was therefore never
> cited — moves the fingerprint and invalidates the approval.

C-001 required two tests, both of which exist and must pass
([docs/CONTRACT-CHANGES.md:44-45](../docs/CONTRACT-CHANGES.md)):

| Requirement | Test |
|---|---|
| A new deploy appended after approval refuses release | [tests/test_gate.py:558](../tests/test_gate.py) |
| An unrelated log line appended after approval does **not** refuse | [tests/test_gate.py:585](../tests/test_gate.py) |
| The two versions catch different things | [tests/test_gate.py:621](../tests/test_gate.py) |
| The deploy log is covered even when no claim cites it | [tests/test_gate.py:462](../tests/test_gate.py) |

---

## 4. The gap the fingerprint does not cover

This is written in the fingerprint's own docstring
([agent/fingerprint.py:215-220](../agent/fingerprint.py)) and is reproduced here
rather than left in the source:

> **What this still cannot see.** The fingerprint covers the cited evidence and
> the deploy list, and nothing else: a configuration change made outside the
> deploy log — a feature flag flipped, an environment variable edited in place —
> moves neither version and would pass unnoticed.

The contract-change record says the same thing in the same words and declines to
paper over it: "This still does not catch every change in the world — only cited
evidence and the deploy list. A configuration change made outside the deploy log
would pass unnoticed"
([docs/CONTRACT-CHANGES.md:40-42](../docs/CONTRACT-CHANGES.md)).

Three things follow, and the packet should say all three:

1. **C-001 narrowed the gap; it did not close it.** The rejected whole-file
   design would have closed it and made the gate unusable. The gap is the price
   of a gate people will actually use.
2. **The demo service can make exactly this change.** `POST /admin/faults` with
   `{"stale_cache": true}` or `{"slow_query_ms": 800}` changes the service's
   behaviour at runtime and writes **no** deploy record; only `bad_config`
   appends one ([service/README.md:309-311](../service/README.md),
   [service/README.md:242-252](../service/README.md)). So the gap is reachable
   in this system, not hypothetical.
3. **It is unverified in practice.** No test demonstrates the gap, and the
   admin endpoint's fault-arming path has never been exercised against a run
   the gate then approved. The gap is known from reading the code, not from
   having been shown.

C-001 says the limitation belongs in the Gap Account in
[packet/audit-note.md](./audit-note.md)
([docs/CONTRACT-CHANGES.md:42](../docs/CONTRACT-CHANGES.md)). That document is
owned by another workstream; this one states the gap so it is not only recorded
there.

---

## 5. The windows — two of them, not one

[contracts/CONTRACT.md:196](../contracts/CONTRACT.md) says `show` "opens a
30-minute window". [contracts/CONTRACT.md:111-112](../contracts/CONTRACT.md)
shows an Approval whose `window_expires_at` is exactly 30 minutes after
`approved_at`. Those are two different windows, and the implementation reads
both literally ([docs/CONTRACT-CHANGES.md:73-74](../docs/CONTRACT-CHANGES.md),
[agent/gate.py:566-571](../agent/gate.py)):

| Window | Runs from | Checked in | Refusal | Test |
|---|---|---|---|---|
| Approve window | `proposal.built_at` | [agent/gate.py:489-506](../agent/gate.py) | "the 30-minute window opened by `show` closed at ...; run `show` again" | [tests/test_gate.py:345](../tests/test_gate.py) |
| Release window | `approval.approved_at` | [agent/gate.py:659-678](../agent/gate.py) | "the approval window closed at ...; a fresh approval is required" | [tests/test_gate.py:401](../tests/test_gate.py) |

Both are `WINDOW = timedelta(minutes=30)`
([agent/gate.py:49-50](../agent/gate.py)). Both boundaries are tested at the
last second as well as past it
([tests/test_gate.py:354](../tests/test_gate.py),
[tests/test_gate.py:410](../tests/test_gate.py)).

The reason for the first window is stated in the code: "Approving a proposal
that has been sitting around for an hour means approving a screen that may no
longer describe live state; the person should ask for a fresh `show`"
([agent/gate.py:486-488](../agent/gate.py)).

Both clocks are injected (`now=`), so no test sleeps and none depends on the
time of day ([agent/gate.py:144-154](../agent/gate.py),
[contracts/CONTRACT.md:24](../contracts/CONTRACT.md)).

---

## 6. The tty requirement, and why the gate refuses to be automated

```python
isatty = getattr(stdin, "isatty", None)
if not callable(isatty) or not isatty():
    _log(root, "refused", {"run_id": run_id, "step": "approve", "reason": "not_a_tty"}, at)
    raise GateRefused(
        "approve needs an interactive terminal; stdin is not a tty "
        "(CONTRACT 3.4). Run it yourself in a shell.",
        EXIT_REFUSED,
    )
```

— [agent/gate.py:472-479](../agent/gate.py)

The reasoning is in the docstring directly above it
([agent/gate.py:457-461](../agent/gate.py)):

> Refuses (exit 2) when stdin is not a tty. This is the rule that stops the gate
> being automated away: a script, a CI job or the agent itself piping "APPROVE"
> into this command is precisely the failure the gate exists to prevent, and an
> un-attended pipe is indistinguishable from that. So the check is on the
> channel, not on who claims to be using it.

The last sentence is the design decision worth noticing. The gate does not ask
*who* is approving and then trust the answer; it checks a property of the input
channel that a pipe cannot forge. A stdin object with no `isatty` attribute at
all is refused by the same branch
([tests/test_gate.py:224](../tests/test_gate.py)), and the CLI returns exit 2
([tests/test_gate.py:231](../tests/test_gate.py)).

Note the honest cost: this makes the gate untestable through the real terminal,
so the tests inject a `FakeTTY`
([tests/test_gate.py:40](../tests/test_gate.py)) whose `isatty()` returns true.
What is tested is the gate's logic, not that a real terminal behaves as
expected. `input()` is deliberately not used, because it reads the real stdin
and would make the tests depend on a terminal
([agent/gate.py:425-427](../agent/gate.py)).

A second automation refusal sits earlier in the flow: `gate show` exits 4 if any
cited locator already fails the checker, **before** a person is shown anything.
"Putting a proposal with broken citations in front of a human and asking them to
approve it would defeat the point of the gate"
([agent/gate.py:340-343](../agent/gate.py)). This is not in the contract; it is
recorded as C-003.4 ([docs/CONTRACT-CHANGES.md:81-82](../docs/CONTRACT-CHANGES.md)).

---

## 7. The invalidation rule

[contracts/CONTRACT.md:116-118](../contracts/CONTRACT.md):

> Release recomputes the fingerprint from live state. If it differs from the
> approved fingerprint for any reason — the action changed, a cited line
> changed, a new deploy landed — release is **refused** and a fresh approval is
> required.

"For any reason" is taken at its word
([agent/gate.py:641-646](../agent/gate.py)):

> nothing here tries to classify the difference or decide that some differences
> are benign. ... Being unable to explain *why* it differs is not a reason to
> let it through.

The recomputation reads the draft, the evidence and the claims from disk again
and re-hashes every cited locator — "deliberately not from any value cached in
`proposal.json`, which is why a tampered run folder cannot talk its way past
this" ([agent/gate.py:680-684](../agent/gate.py)). Editing `proposal.json` does
not help ([tests/test_gate.py:499](../tests/test_gate.py)).

What happens on a mismatch, in order
([agent/gate.py:688-726](../agent/gate.py)):

1. A `refused` event is appended to the gate log carrying both fingerprints,
   both pairs of versions, and a `changed` list naming whether `evidence`,
   `world`, or both moved — "so the packet can say *which* version moved ...
   without re-deriving it" ([agent/gate.py:704-713](../agent/gate.py)).
2. `GateRefused` is raised with exit 2 and the message "state changed since
   approval: approved X, now Y. Nothing released; collect again, propose again,
   approve again."
3. No `release.json` is written
   ([tests/test_gate.py:548-549](../tests/test_gate.py)).

What is caught, each with a test:

| Change | Which version moves | Test |
|---|---|---|
| The action changed | neither version; the action is hashed directly | [tests/test_gate.py:415](../tests/test_gate.py) |
| The diagnosis changed | neither; hashed directly | [tests/test_gate.py:423](../tests/test_gate.py) |
| A cited log line was edited | `evidence_version` | [tests/test_gate.py:519](../tests/test_gate.py) |
| A cited file disappeared | `evidence_version` via `MISSING` | [tests/test_gate.py:430](../tests/test_gate.py) |
| A cited span was edited | `evidence_version` | [tests/test_gate.py:437](../tests/test_gate.py) |
| A claim starts citing something else | `evidence_version` | [tests/test_gate.py:487](../tests/test_gate.py) |
| A new deploy landed, uncited | `world_version` | [tests/test_gate.py:558](../tests/test_gate.py) |
| The deploy history was reordered | `world_version` | [tests/test_gate.py:474](../tests/test_gate.py) |
| The deploy log disappeared | `world_version` via `UNREADABLE` | [tests/test_gate.py:449](../tests/test_gate.py) |

What is deliberately **not** caught: an uncited log line appended after approval
leaves the approval standing
([tests/test_gate.py:585](../tests/test_gate.py)). That is C-001's accepted
trade, not an oversight.

**Recovery** is a fresh collection, a fresh proposal and a fresh approval, all
recorded ([contracts/CONTRACT.md:254-255](../contracts/CONTRACT.md)). The gate
supports it: `_latest_approval` sorts by id and takes the last match, "so a
fresh approval after a refusal supersedes the stale one"
([agent/gate.py:622-623](../agent/gate.py)), and the path is tested at
[tests/test_gate.py:631](../tests/test_gate.py).

---

## 8. Release authorises; it does not act

The release record carries `"released": true` and `"applied": false`, with a
note saying so ([agent/gate.py:739-742](../agent/gate.py)):

```python
"released": True,
"applied": False,
"note": "authorised only; v1 tools are read-only (CONTRACT 3.2) and the "
        "gate does not apply the action",
```

The reason is structural, not cautious: "A gate that executed the fix would be
the one place in the system able to write to the service, which is exactly what
the contract forbids" ([agent/gate.py:17-21](../agent/gate.py),
[contracts/CONTRACT.md:22-23](../contracts/CONTRACT.md)). Recorded as C-003.5
([docs/CONTRACT-CHANGES.md:83-85](../docs/CONTRACT-CHANGES.md)) and tested at
[tests/test_gate.py:381](../tests/test_gate.py).

So an approval in this system authorises a human to go and do something. It
never causes anything to happen.

---

## 9. The gate log

Every gate command writes one JSON line to
`evidence/approvals/gate-log.jsonl`, in `"a"` mode, and nothing ever rewrites it
([agent/gate.py:192-207](../agent/gate.py)). Refusals are logged as loudly as
successes, because "a gate whose log only shows the happy path would be useless
for the numbers in CONTRACT 5"
([agent/gate.py:198-199](../agent/gate.py)).

| Event | Carries |
|---|---|
| `show` | fingerprint, both versions, `deploys_seen`, `evidence_cited`, `window_expires_at` ([agent/gate.py:397-413](../agent/gate.py)) |
| `approve` | approval id, proposal id, full fingerprint, approver, `window_expires_at` ([agent/gate.py:586-598](../agent/gate.py)) |
| `release` | proposal id, approval id, fingerprint, action ([agent/gate.py:746-757](../agent/gate.py)) |
| `refused` | the step, a machine-readable `reason`, and the details for that reason |

The `reason` values a refusal can carry, all grepped from the source:
`citations` ([agent/gate.py:366](../agent/gate.py)), `not_a_tty`
([agent/gate.py:474](../agent/gate.py)), `window_expired`
([agent/gate.py:496](../agent/gate.py), [agent/gate.py:667](../agent/gate.py)),
`no_approver` ([agent/gate.py:518](../agent/gate.py)),
`fingerprint_mismatch` ([agent/gate.py:536](../agent/gate.py)),
`no_statement` ([agent/gate.py:551](../agent/gate.py)),
`not_confirmed` ([agent/gate.py:556](../agent/gate.py)),
`fingerprint_changed` ([agent/gate.py:695](../agent/gate.py)).

**Updated 2026-12-19.** This section read, until 2026-12-19:

> The single line in the committed log is a `show`
> ([evidence/approvals/gate-log.jsonl](../evidence/approvals/gate-log.jsonl)):
>
> ```
> {"at": "2026-12-14T16:45:25Z", "event": "show", "run_id": "demo-integration",
>  "proposal_id": "pr-0001", "fingerprint": "3cb9bb24...", ...
>  "deploys_seen": ["dp-0001", "dp-0002", "dp-0003"],
>  "evidence_cited": ["ev-0003", "ev-0004", "ev-0006", "ev-0007", "ev-0008"],
>  "window_expires_at": "2026-12-14T17:15:25Z"}
> ```
>
> That window closed on 2026-12-14 at 17:15:25Z. Nobody approved inside it.

That first line is still there, still the first line, and that window did close unused. But the
log is no longer one line. It holds **30 entries**, and the count is not a count of human reviews.

### Who wrote the 30

| | entries | how it is known |
|---|---|---|
| Not a person — fixed-clock test runs (C-012) | 4 | their timestamps go **backwards** relative to the entry before, which is a property of the bytes, so [api/provenance.py](../api/provenance.py) finds them with no outside knowledge |
| Not a person — a tool in real time (C-025) | 7 | **nothing in the bytes says so.** Claude Code ran the README's gate walkthrough on 2026-12-19 against the real evidence tree. The seven are listed by hand in [gate-log-provenance.json](../evidence/approvals/gate-log-provenance.json) |
| Nothing is known against them | 19 | the JSON key is still spelled `total_genuine` in `/api/gate-log`; the console stopped calling them *genuine* on 2026-12-19 and labels them **unflagged**, because "genuine" asserted a person was at the keyboard and the bytes cannot establish that |

The honest statement is the uncomfortable one: **the gate log does not record who drove it.** It
records what was asked of the gate and what the gate answered. `19` is the number of entries with
no evidence of being machine-driven, not the number of times a person reviewed a proposal.

The one exception is structural. **No `approve` has ever been produced by anything but a person**,
and none can be: `agent/gate.py` refuses with `not_a_tty` when stdin is not a terminal
([agent/gate.py:474](../agent/gate.py)). Entry 21 — Ashwin, 2026-12-17 — is the only `approve` in
the file. Four of the seven tool-written entries are refusals carrying `not_a_tty` or
`approval_spent`, which is the gate declining to be a person.

Nothing has been deleted. All 30 entries are on disk, all 30 are in `counts_all`, and the flagged
ones render in the console with their annotation visible. A log that gets tidied when its contents
are inconvenient is worth nothing.

---

## 10. Exit codes

The gate uses the five codes from
[contracts/CONTRACT.md:203](../contracts/CONTRACT.md), mirrored at
[agent/gate.py:61-66](../agent/gate.py). Every `GateRefused` carries the code
itself so `main()` does not have to guess
([agent/gate.py:95-106](../agent/gate.py)).

| Situation | Code | Test |
|---|---|---|
| `show` succeeded | 0 | [tests/test_gate.py:727](../tests/test_gate.py) |
| `show` with a broken citation | 4 | [tests/test_gate.py:730](../tests/test_gate.py) |
| `release` before any approval exists | 3 | [tests/test_gate.py:734](../tests/test_gate.py) |
| `release` after tampering | 2 | [tests/test_gate.py:738](../tests/test_gate.py) |
| `release` after the window closed | 2 | [tests/test_gate.py:758](../tests/test_gate.py) |
| `approve` without a tty | 2 | [tests/test_gate.py:231](../tests/test_gate.py) |
| Unknown run id, or a usage error | 3 | [tests/test_gate.py:767](../tests/test_gate.py), [tests/test_gate.py:770](../tests/test_gate.py) |

---

## 11. What is not implemented or not verified

**Three of the four items below were written on 2026-12-16 and have since closed.
Corrected 2026-12-19**, because two of them flatly contradicted §9 of this same document, which
records a real approval and a 30-entry gate log. The originals are preserved under each heading.

- **~~`python3 -m tracecase change-demo <run_id>` does not exist.~~** **It exists.** The
  `tracecase/` package is in the repository with `__main__.py` and `changedemo.py`, and
  `python3 -m tracecase change-demo <run_id>` is the contract's named trigger with `--restore` and
  `--status`. Verify with `python3 -m tracecase --help`.

  > *Written 2026-12-16:* [contracts/CONTRACT.md:252-253](../contracts/CONTRACT.md) names it as the
  > trigger for the controlled failure. There is no `tracecase` package in this
  > repository and `python3 -m agent` offers only `run` and `tools`
  > ([agent/__main__.py:41-60](../agent/__main__.py)); the discrepancy is flagged
  > in the source ([agent/__main__.py:12-17](../agent/__main__.py)). The
  > invalidation behaviour is demonstrated by
  > `tests/test_gate.py::ControlledFailureTests`
  > ([tests/test_gate.py:516-662](../tests/test_gate.py)) instead, which plants
  > the change directly in a temporary copy of the run folder.

- **The gate has still never run against a live service run folder** — but the reason given in the
  original is now wrong. Every folder the gate has been exercised against is a test fixture
  ([tests/fixtures_gate/sample-run/](../tests/fixtures_gate/sample-run)) or a run over synthetic
  evidence ([faults/scenarios/README.md:1-5](../faults/scenarios/README.md)), and that has not
  changed. What has changed is the clause that followed it:

  > *Written 2026-12-16:* The service's own Redis paths and worker role have never been executed at
  > all ([service/README.md:372-373](../service/README.md)).

  The service ran on 2026-12-19 — Postgres and Redis in Docker, the API and the worker on the host,
  every Redis path exercised
  ([../docs/LIVE-SERVICE-VERIFICATION.md](../docs/LIVE-SERVICE-VERIFICATION.md)). Its evidence went
  to a temporary folder outside the repository and the gate was not pointed at it. So the gap is
  real and narrower than it was: **the service can now produce a live run folder, and nobody has
  yet run the gate against one.**

- **The configuration-change gap in §4 is unverified.** Unchanged. It is known from reading
  [agent/fingerprint.py:215-220](../agent/fingerprint.py), not from a test or a demonstration.

- **~~No approval exists.~~** **One does.** See §9 of this document: Ashwin approved
  `dev-stale-cache-01-live-06` at a real terminal at **2026-12-17T17:10:24Z**, the world was moved
  underneath the approval, and release refused `fingerprint_changed` 74 seconds later and then
  `approval_spent` at 2026-12-18T01:38:11Z. The log at `evidence/approvals/gate-log.jsonl` holds
  **30 entries — 15 `show`, 1 `approve`, 14 `refused`** — and `ap-0001.json` is on disk beside it.

  > *Written 2026-12-16:* Repeated here because it is the most important thing
  > this document could not show: there is no approver name, no statement, and no
  > release record anywhere in this repository. Everything in §1 describes code
  > that has been run only by the test suite.

  The committed approver identity is the declared fictional one
  ([../docs/DATA-POLICY.md](../docs/DATA-POLICY.md) §4), not Ashwin's name.
