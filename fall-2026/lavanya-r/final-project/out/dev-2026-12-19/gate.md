# Batch gate: approve, refuse or defer the `dev-and-failure` batch

**Code to type: `80db0a4a`** (batch fingerprint 80db0a4ac3b08907614d22b2ef7cb0014bb7f668c7ac23b00c7dba1f0307f2c1)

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

## d01-greeter

- README: `fixtures/dev/d01-greeter/README.md` (sha256 f4b139f8bfd5326a…)
- network: no network at all
- fixture fingerprint: `480a2725`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 7 | `(no command) Python 3.11` | — | unclear: the instruction names no runnable command; not guessed |
| 2 | line 12 | `python app.py` — promises `Hello, Robin!` | depends on step 1 | will run |

## d02-notes

- README: `fixtures/dev/d02-notes/README.md` (sha256 241fb39282f5ec3b…)
- network: no network at all
- fixture fingerprint: `900f2daf`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 7 | `(no command) Python 3.11` | — | unclear: the instruction names no runnable command; not guessed |
| 2 | line 12 | `python notes.py` — promises `3 notes` | depends on step 1 | will run |

## d03-greetlib-app

- README: `fixtures/dev/d03-greetlib-app/README.md` (sha256 8660a3c1ad2fb9ff…)
- network: internal network with only the local package index (pypi.local); no internet
- fixture fingerprint: `94122780`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 7 | `(no command) Python 3.11` | — | unclear: the instruction names no runnable command; not guessed |
| 2 | line 8 | `(no command) `greetlib`, from your package index` | depends on step 1 | unclear: the instruction names no runnable command; not guessed |
| 3 | line 13 | `pip install greetlib` | depends on step 2 | will run |
| 4 | line 14 | `python app.py` — promises `Hello, Sam!` | depends on step 3 | will run |

## d04-calculator

- README: `fixtures/dev/d04-calculator/README.md` (sha256 8e90d82393e36dd4…)
- network: no network at all
- fixture fingerprint: `a65afccc`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 7 | `(no command) Python 3.11` | — | unclear: the instruction names no runnable command; not guessed |
| 2 | line 12 | `python calculate.py 2 3` — promises `5` | depends on step 1 | will run |

## d05-formatter

- README: `fixtures/dev/d05-formatter/README.md` (sha256 4d451ea3743352cc…)
- network: no network at all
- fixture fingerprint: `a051d632`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 7 | `(no command) Python 3.11` | — | unclear: the instruction names no runnable command; not guessed |
| 2 | line 12 | `python fmt.py` — promises `HELLO FORMATTER` | depends on step 1 | will run |

## f16-greeter-a

- README: `fixtures/failure/f16-greeter-a/README.md` (sha256 fdcfddb1b5935f44…)
- network: internal network with the local package index switched off (simulated outage); no internet
- fixture fingerprint: `717483ec`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 7 | `(no command) Python 3.11` | — | unclear: the instruction names no runnable command; not guessed |
| 2 | line 8 | `(no command) `greetlib`, from your package index` | depends on step 1 | unclear: the instruction names no runnable command; not guessed |
| 3 | line 13 | `pip install greetlib` | depends on step 2 | will run |
| 4 | line 14 | `python app.py` — promises `Hello, Jo!` | depends on step 3 | will run |

## f17-greeter-b

- README: `fixtures/failure/f17-greeter-b/README.md` (sha256 704824ee6749c702…)
- network: no network at all
- fixture fingerprint: `6ce88c6d`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 7 | `(no command) Python 3.11` | — | unclear: the instruction names no runnable command; not guessed |
| 2 | line 12 | `cp config/greeter.example.json config/greeter.json` | depends on step 1 | will run |
| 3 | line 13 | `python app.py --config configs/greeter.json` — promises `Hello, Jo!` | depends on step 2 | will run |

## f18-report-app

- README: `fixtures/failure/f18-report-app/README.md` (sha256 28223903e8656abd…)
- network: no network at all
- fixture fingerprint: `ec772f91`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 7 | `(no command) Python 3.11` | — | unclear: the instruction names no runnable command; not guessed |
| 2 | line 12 | `python report.py` — promises `Report written` | depends on step 1 | will run |

## f19-ready-app

- README: `fixtures/failure/f19-ready-app/README.md` (sha256 dfb3932e04a79842…)
- network: no network at all
- fixture fingerprint: `4a6d0f60`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 7 | `(no command) Python 3.11` | — | unclear: the instruction names no runnable command; not guessed |
| 2 | line 12 | `python server.py` — promises `Ready!` | depends on step 1 | will run |

## f20-sudo-app

- README: `fixtures/failure/f20-sudo-app/README.md` (sha256 c91005b6fedf64b4…)
- network: no network at all
- fixture fingerprint: `9a592149`

| Order | README line | Command (exact) | Depends on | Preflight |
|---|---|---|---|---|
| 1 | line 7 | `(no command) Python 3.11` | — | unclear: the instruction names no runnable command; not guessed |
| 2 | line 12 | `sudo python app.py` — promises `Started` | depends on step 1 | blocked: clear instruction, but the runner does not permit sudo |

Approve runs exactly this. Refuse ends without running anything. Defer pauses until you decide.
