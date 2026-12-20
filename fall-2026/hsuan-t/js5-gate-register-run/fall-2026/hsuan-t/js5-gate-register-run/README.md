# JS5 — gate, register, run

The approval gate, data register, seeded evaluation, controlled failure and the ten documents of
Job-Search Agent 5. From a clean clone, at the repository root:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python fall-2026/hsuan-t/js5-gate-register-run/verify.py
```

Expected while only Isaac's fields are open: no `FAIL` line, the line
`sign-off: PENDING (Cleared by, Review verdicts, Decision, Signed)`, and exit code 2.
After Isaac filled those fields (2026-12-13): every line `PASS`, `xfail: 0`, and exit code 0.

## In the course repository

The course repository holds a copy of my whole working repository, exported with `git archive`
into `fall-2026/hsuan-t/js5-gate-register-run/`. Inside that copy, this folder is
`fall-2026/hsuan-t/js5-gate-register-run/fall-2026/hsuan-t/js5-gate-register-run/`.

`verify.py` does not pass in the course copy. Several checks read the git history of the working
repository (for example, that APPROVAL.md was committed before the gate code, and that the
predictions were committed before the run and the review), and they find the folder through the
git root. The course copy is one commit, so that history is not there. Instead:

- [evidence/git-history.txt](evidence/git-history.txt): every commit of the working repository.
- [evidence/verify-output.txt](evidence/verify-output.txt): the full output of `verify.py` in the
  working repository at the exported commit (every line PASS, exit code 0).

## Documents

[Brief](docs/01-brief.md) · [Data boundary](docs/02-data-boundary.md) ·
[Action surface map](docs/03-action-surface-map.md) · [Plan](docs/04-plan.md) ·
[Gates](docs/05-gates.md) · [Premortem](docs/06-premortem.md) · [Evidence](docs/07-evidence.md) ·
[Artifact](docs/08-artifact.md) · [Audit note](docs/09-audit-note.md) ·
[Transfer reflection](docs/10-transfer-reflection.md)

Also: [APPROVAL.md](APPROVAL.md), [REGISTER.md](REGISTER.md), [CLAIMS.md](CLAIMS.md),
[SOURCES.md](SOURCES.md), [FRICTIONAL.md](FRICTIONAL.md), [EVAL_REPORT.md](EVAL_REPORT.md).

## Sign-off

### Checked

- The whole pytest suite, the order of rule documents before gate code, the approval fingerprint,
  the recomputed skip rate, the controlled failure evidence, the ten documents and every link.

### How

- `verify.py` runs each check and prints one line per check; details are on stderr.

### Not checked

- That no real résumé or personal data was committed: no code scans for it.
- That the seeded evaluation set resembles real postings; it is eight hand-written postings.
- That the person-only fields were typed by Isaac; commit authors are not used for that.
- A supervised run on Isaac's real board list end to end.

### Not claiming

- That the screen generalises beyond the seeded set, or that the agent applies to jobs.

### Cleared by

Isaac

### Decision (ship / narrow / defer / stop)

narrow

in the supervised run only 3 of 67 postings got an answer, 50 failed with connection errors (5 Cloudflare,
45 OpenAI) and 14 Stripe postings were not fetched because there is no board API. The skip rate
of 0.75 comes from 8 postings I wrote myself, so it does not show the screen works on real postings.

### Signed or withheld

Isaac, 2026-12-13

### Driver's seat

| Step | Who |
|---|---|
| Draft documents and code | Claude (`claude-opus-5-5`, through agent-loop) |
| Review the folder | Claude |
| Suggest a verdict for each review comment | Codex |
| Approve the shortlist | Isaac |
| Judge reviewer comments | Isaac |
| Decide ship / narrow / defer / stop | Isaac |
| Sign or withhold | Isaac |
