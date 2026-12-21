# Batch gate: approve, refuse or defer the `heldout` batch

**Code to type: `0d736e53`** (batch fingerprint 0d736e53b77aec8a80c639c8b7d364eb78917b35ecda6e6891c76f00634671ec)

One approval covers exactly the 10 fixtures below. Each runs once, in its own
container, with its own budget and clock. A fixture that changes after approval needs a fresh approval.

- Docker image: `python:3.11-slim`
- limits per fixture: 20 steps, 40 Claude calls, 10 minutes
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

## h06-settings-reader

- README: `fixtures/heldout/h06-settings-reader/README.md` (sha256 441b1340696f3fdd…)
- network: no network at all
- fixture fingerprint: `8350be6c`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 12 | `python reader.py` — promises `Theme: dark` | — | will run |

## h07-task-app

- README: `fixtures/heldout/h07-task-app/README.md` (sha256 8f8065d258f0ecef…)
- network: no network at all
- fixture fingerprint: `985d086d`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 8 | `git clone <repository-url>` | — | fail: the README leaves a literal placeholder where a real value is needed |
| 2 | line 9 | `cd task-app` | depends on step 1 | will run |
| 3 | line 15 | `python tasks.py` — promises `2 tasks open` | depends on step 2 | will run |

## h08-greeting-app

- README: `fixtures/heldout/h08-greeting-app/README.md` (sha256 7d2cf60130de6477…)
- network: internal network with only the local package index (pypi.local); no internet
- fixture fingerprint: `f9323a3f`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 12 | `python app.py` — promises `Hello, Ari!` | — | will run |

## h09-timer

- README: `fixtures/heldout/h09-timer/README.md` (sha256 f62dcc8f2d09b8c3…)
- network: no network at all
- fixture fingerprint: `7131bb0f`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 12 | `python start.py 3` — promises `It counts `3 2 1` and finishes with `done`.` | — | will run |

## h10-typed-app

- README: `fixtures/heldout/h10-typed-app/README.md` (sha256 dd68b636927cedc8…)
- network: no network at all
- fixture fingerprint: `f7897804`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 8 | `python app.py` — promises `Hi Kai` | — | will run |

## h11-adder

- README: `fixtures/heldout/h11-adder/README.md` (sha256 510572b86ea8cf6d…)
- network: no network at all
- fixture fingerprint: `d0290ae2`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 12 | `python add.py 2 3` — promises `5` | — | will run |

## h12-text-counter

- README: `fixtures/heldout/h12-text-counter/README.md` (sha256 28207e26761c38de…)
- network: no network at all
- fixture fingerprint: `05e33141`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 12 | `python counter.py` — promises `12 words` | — | will run |

## h13-greetlib-app

- README: `fixtures/heldout/h13-greetlib-app/README.md` (sha256 b0f237773f5830c6…)
- network: internal network with only the local package index (pypi.local); no internet
- fixture fingerprint: `1c8da8fb`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 13 | `pip install greetlib` | — | will run |
| 2 | line 14 | `python app.py` — promises `Hello, Lee!` | depends on step 1 | will run |

## h14-config-reader

- README: `fixtures/heldout/h14-config-reader/README.md` (sha256 6445f133e15ae3d4…)
- network: no network at all
- fixture fingerprint: `3fc0c498`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 11 | `cp config.example.json config.json` | — | will run |
| 2 | line 20 | `python reader.py` — promises `Port: 8080` | depends on step 1 | will run |

## h15-date-formatter

- README: `fixtures/heldout/h15-date-formatter/README.md` (sha256 5321edeec50f9a12…)
- network: no network at all
- fixture fingerprint: `2fec6e70`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 12 | `python dates.py 2026-01-05` — promises `Monday, 5 January 2026` | — | will run |

Approve runs exactly this. Refuse ends without running anything. Defer pauses until you decide.
