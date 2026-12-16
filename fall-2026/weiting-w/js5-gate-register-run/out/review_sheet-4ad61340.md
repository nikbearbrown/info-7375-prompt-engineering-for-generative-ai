# Review sheet

Proposal fingerprint (v1.1 field list): `4ad613406ab2ab00624793d79a8c12536cc5ee1b4855fb05bad937a6cda91aa7`
Proposal byte digest:                   `6f150e8e9d22389b3ceb6e15a47d2561aebb32bc30ca388e642a2ca2b62893d1`
Items in the proposal: **4**. Attention budget: **10** (APPROVAL.md §6). Nothing withheld.
Corpus observed at: 2026-11-11T00:18Z  —  this is a proposal about postings as they were on that date, not a claim that they are live now.

Your four answers, as APPROVAL.md §4 defines them: **approve**, **refuse** (no), **defer** (not yet), **escalate** (someone else should decide).

## 1. Full Stack Engineer - Music  —  score 8

- board: `lever:spotify`
- location as the board states it: **New York, NY**
- job family: `Music`
- link: https://jobs.lever.co/spotify/9899871a-4307-4367-9f74-039569d7a650

- location gate evaluated for this posting? **NO** — the inherited rule stopped at `G3_job_family`
- would the location gate pass this location if it were asked? **yes**

Evidence the score rests on:

- **backend** (+2, S1_core, section `duties`): "Design, build and maintain scalable backend services (Java)"
- **infrastructure** (+2, S1_core, section `unlabelled`): "The work runs from video pipelines and serving infrastructure through mobile and web clients to rights systems, so engineers get real depth and range."
- **java** (+2, S2_language, section `duties`): "Design, build and maintain scalable backend services (Java)"
- **typescript** (+2, S2_language, section `duties`): "Develop and enhance our user-facing layer and frontend SDKs (React/Typescript)"

What the agent does **not** know about this posting:

- whether it is still live (JS4 reported `still_live: insufficient`)
- what it pays (`pay: insufficient`)
- whether it can sponsor work authorization (`work_authorization: insufficient`)

## 2. Software Engineer, Backend, Credit  —  score 6

- board: `ashby:ramp`
- location as the board states it: **New York, NY (HQ)**
- job family: `Engineering`
- link: https://jobs.ashbyhq.com/ramp/5598f7b8-4ae2-4105-a2b4-2d0f55c54c40

- location gate evaluated for this posting? **NO** — the inherited rule stopped at `G3_job_family`
- would the location gate pass this location if it were asked? **yes**

Evidence the score rests on:

- **backend** (+2, S1_core, section `duties`): "We are looking for a backend engineer to own the technical roadmap for underwriting, limit management, portfolio optimization, and agentic workflows."
- **distributed systems** (+2, S1_core, section `duties`): "If you are obsessed with correctness, excited by ambiguity, and passionate about problems at the intersection of distributed systems and financial strategy, this role is for you."
- **infrastructure** (+0, S1_core, section `company`): "Ramp is building the smart infrastructure for finance teams, embedded in the transaction flow of every dollar a business spends."
- **python** (+2, S2_language, section `required`): "- Proficiency in Python or a comparable backend language."

What the agent does **not** know about this posting:

- whether it is still live (JS4 reported `still_live: insufficient`)
- what it pays (`pay: insufficient`)
- whether it can sponsor work authorization (`work_authorization: insufficient`)

## 3. Backend Engineer - Data Platform  —  score 6

- board: `lever:spotify`
- location as the board states it: **Stockholm**
- job family: `Platform`
- link: https://jobs.lever.co/spotify/186b763a-2a61-4563-8813-ff6b40c9c8a7

- location gate evaluated for this posting? **NO** — the inherited rule stopped at `G3_job_family`
- would the location gate pass this location if it were asked? **NO** — no phrase in the persona's `locations_ok` occurs in 'Stockholm'

Evidence the score rests on:

- **api** (+2, S1_core, section `required`): "You have solid experience building and running backend services and APIs in production with Java, and you care about API design, versioning and backward compatibility."
- **backend** (+2, S1_core, section `unlabelled`): "This is a backend role focused on data management, working on the problems at the core of any large data platform: running a data"
- **java** (+2, S2_language, section `required`): "You have solid experience building and running backend services and APIs in production with Java, and you care about API design, versioning and backward compatibility."

What the agent does **not** know about this posting:

- whether it is still live (JS4 reported `still_live: insufficient`)
- what it pays (`pay: insufficient`)
- whether it can sponsor work authorization (`work_authorization: insufficient`)

## 4. Machine Learning Engineer - Subscriptions  —  score 6

- board: `lever:spotify`
- location as the board states it: **London**
- job family: `Subscriptions R&D`
- link: https://jobs.lever.co/spotify/19c12e29-b6d4-4d97-9053-48238fb7c381

- location gate evaluated for this posting? **NO** — the inherited rule stopped at `G3_job_family`
- would the location gate pass this location if it were asked? **NO** — no phrase in the persona's `locations_ok` occurs in 'London'

Evidence the score rests on:

- **python** (+2, S2_language, section `required`): "You have hands-on experience implementing and maintaining production ML systems in Python, Scala, or similar languages, including model development with PyTorch"
- **machine learning** (+2, S4_ml, section `unlabelled`): "We build scalable machine learning solutions that personalize the subscriber journey, from conversion through to long-term retention."
- **pytorch** (+2, S4_ml, section `required`): "You have hands-on experience implementing and maintaining production ML systems in Python, Scala, or similar languages, including model development with PyTorch"

What the agent does **not** know about this posting:

- whether it is still live (JS4 reported `still_live: insufficient`)
- what it pays (`pay: insufficient`)
- whether it can sponsor work authorization (`work_authorization: insufficient`)

---

## How to answer

```
python3 -m tools.approve --approver "<your name>" --decision approve  --reason "..."
python3 -m tools.approve --approver "<your name>" --decision refuse   --reason "..."
python3 -m tools.approve --approver "<your name>" --decision defer    --reason "..." --recheck-after 2026-12-14T12:00:00Z
python3 -m tools.approve --approver "<your name>" --decision escalate --reason "..." --escalate-to "..."
```

`--approver` has no default. It had one until 2026-12-13, when a review (finding 6) pointed out that defaulting it to the single name on the allow-list meant P2 passed with nobody typing a name at all. These four lines then printed without it for a few hours, so copying them from this sheet would have failed — a help text left behind by its own fix.

Writing a decision does not make it take effect. `approval/gate.py` still has to evaluate P1–P8 against it. The order matters at the end: `--check` consumes nothing, `--run` spends the approval, and `tools.controlled_failure` needs a live one — so approve, `--check`, the demonstration, then `--run`.

