# Gate: approve, refuse or defer this run

**Code to type: `c086d333`** (fingerprint c086d333456366da16424a65a6cd2fa3d69eba8fcb8adad95728124b9aaf9037)

- README: `fixtures/smoke/README.md` (sha256 1fed90f804d6199e…)
- Docker image: `python:3.11-slim`
- network: `none`
- limits: 20 steps, 40 Claude calls, 10 minutes
- permissions (refused or enforced):
  - the runner does not permit sudo
  - the runner does not permit switching user (su)
  - the runner cannot open GUI applications (DBeaver)
  - the runner has no cloud credentials (aws configure)
  - the runner does not run Docker inside the sandbox
  - the runner has no system service manager (systemctl)
  - no host folders mounted (the fixture is copied in)
  - no host environment variables passed in
  - container deleted when the run ends

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 8 | `python --version` | — | will run |
| 2 | line 9 | `python -c "print('dependencies ok')"` | depends on step 1 | will run |
| 3 | line 10 | `python app.py --config config/config.json` | depends on step 2 | will run |

Approve runs exactly this. Refuse ends without running anything. Defer pauses until you decide.
Any change to the README, commands, dependencies, image, permissions or limits needs a new approval.
