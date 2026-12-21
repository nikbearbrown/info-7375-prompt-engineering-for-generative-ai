# Gate: approve, refuse or defer this run

**Code to type: `c98429d8`** (fingerprint c98429d81efccb70e4400d08a36f69275b4f092f62b2b6c920c8bbf11e98dfc5)

- README: `fixtures/failure/f17-greeter-b/README.md` (sha256 704824ee6749c702…)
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
  - when a step fails, Claude is sent its output, the README lines around it, the working directory and the project's file paths (up to 200; names only, no contents)

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 12 | `cp config/greeter.example.json config/greeter.json` | — | will run |
| 2 | line 13 | `python app.py --config configs/greeter.json` — promises `Hello, Jo!` | depends on step 1 | will run |

Approve runs exactly this. Refuse ends without running anything. Defer pauses until you decide.
Any change to the README, commands, dependencies, image, permissions or limits needs a new approval.
