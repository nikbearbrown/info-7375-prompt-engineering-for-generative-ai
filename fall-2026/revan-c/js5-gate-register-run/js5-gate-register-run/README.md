# Job-Search Agent 5 · Supervised historical review

I reviewed two Klaviyo postings from a November 29 snapshot. Both still require sponsorship clarification. The [artifact](ARTIFACT.md) records the scope of my yes. The [evidence](EVIDENCE.md) explains why a 98.91% historical skip rate coexists with two false positives in six synthetic probes.

## Run from this folder

The runtime uses Python's standard library. Verification used Python 3.12.14 and pytest 9.2.0 on macOS. The shell commands below assume a POSIX shell with shasum, cmp and mktemp. No API key, login or network request is needed for replay.

### Standalone packet

```sh
python3 -B verify_packet.py
shasum -a 256 -c before-v2.sha256
python3 -B check_links.py
```

The [offline verifier](verify_packet.py) checks the saved snapshot, probe outcomes, proposal hashes, F1 refusals and claim targets. It reads no decision log. It cannot prove that the original boards agreed with the snapshot. The [link checker](check_links.py) also checks packet completeness. All ten packet documents are now present. Matching a path alone cannot verify the claim behind a link.

### Full source checks

Use the original project layout with this folder beside `state/` and `evidence/`. The two external paths in [inputs.sha256](inputs.sha256) must match their pinned bytes. Use the existing project environment or create one from this folder if needed.

```sh
python3 -m venv ../.venv
../.venv/bin/python -m pip install pytest==9.2.0
```

Only setup may require a package download. With the environment ready, run:

```sh
PY=../.venv/bin/python
F1=runs/f1/2026-12-13T03-58-09Z
shasum -a 256 -c inputs.sha256
"$PY" -B project.py .. | cmp - snapshot.jsonl
"$PY" -B -m pytest -p no:cacheprovider -q test_js5_contract.py test_js5_checker_phrase.py
"$PY" -B js5_gate.py build
"$PY" -B js5_independent.py "$F1/rebuilt_proposal.json"
"$PY" -B js5_independent.py "$F1/altered_proposal.json"
```

The last command should exit 1 with source_title_mismatch. The rebuilt proposal should exit 0. The earlier F1 folder preserves a different policy hash. Compare it at project revision `e7d7569` if reproducing the earlier run. The original before.sha256 belongs to v1 at `977b97a`.

To reproduce the synthetic probes and simulated failure without overwriting saved runs, use fresh output paths.

```sh
scratch=$(mktemp -d)
../.venv/bin/python -B probe_run.py --out "$scratch/probes"
../.venv/bin/python -B f1_controlled_failure.py --out "$scratch/f1"
```

### Owner-only terminal action

I used `../.venv/bin/python -B js5_gate.py review` for the historical decision. This command appends a new local record. It is unnecessary for verification. The [approval contract](APPROVAL.md) expires at 2026-12-14T05:00:00Z. After expiry, the historical decision remains evidence of an earlier review. A new decision needs a new review window and proposal.

## What ran

The [test baseline](TEST_PLAN.md) precedes implementation. The [original verification record](verification.txt) predates the transfer reflection and checker fix. The [post-review checks](audit_checks.txt) cover the 86 original tests and eight new regression cases. The [probe report](runs/probes/2026-12-13T04-04-47Z/report.json) and [second F1 report](runs/f1/2026-12-13T03-58-09Z/report.json) preserve the evaluated runs. [CLAIMS.csv](CLAIMS.csv) maps claims to records. See [sources and AI assistance](SOURCES.md) and the [signed sign-off](SIGNOFF.md).

## Packet order

1. [Brief](BRIEF.md)
2. [Data boundary and AI-use register](REGISTER.md)
3. [Action surface](ACTIONS.md)
4. [Plan](PLAN.md)
5. [Gates](APPROVAL.md)
6. [Premortem](PREMORTEM.md)
7. [Evidence](EVIDENCE.md)
8. [Artifact](ARTIFACT.md)
9. [Audit predictions, verdicts and Gap Account](AUDIT.md)
10. [Transfer reflection and decision](TRANSFER.md)

My [friction log](FRICTIONAL.md) traces the changes. I signed the final sign-off with stated limits. Matching the posted commit to the final archive remains unchecked. Exclude private records, caches and credentials from any archive.
