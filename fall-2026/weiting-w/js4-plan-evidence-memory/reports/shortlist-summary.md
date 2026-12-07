# The shortlist, and the trace behind every claim in it

Four postings out of 452. Every claim is printed with the basis it came
from, because a summary that prints only its conclusions cannot be
checked against anything.

**Read `Not claiming` in README.md before acting on this.** JS3 measured
the filter behind it: on held-out labels it agrees 21 of 21, and
rejecting every posting unread agrees 20 of 21.

## Full Stack Engineer - Music

`lever:9899871a-4307-4367-9f74-039569d7a650` · lever:spotify · https://jobs.lever.co/spotify/9899871a-4307-4367-9f74-039569d7a650

| claim | value | basis |
|---|---|---|
| `score` | 8 | `scorer:S-v5` |
| `remote_status` | insufficient | `field:isRemote` |
| `location` | New York, NY | `field:location` |
| `pay` | insufficient | `body` |
| `work_authorization` | insufficient | `body` |
| `still_live` | insufficient | `no earlier observation` |
| `is_new` | insufficient | `no earlier observation` |

<details><summary>the score's trace, which sums to 8</summary>

- `S1_core` **+2** for *backend* — Design, build and maintain scalable backend services (Java)
- `S1_core` **+2** for *infrastructure* — The work runs from video pipelines and serving infrastructure through mobile and web clients to rights systems
- `S2_language` **+2** for *java* — Design, build and maintain scalable backend services (Java)
- `S2_language` **+2** for *typescript* — Develop and enhance our user-facing layer and frontend SDKs (React/Typescript)

</details>

**pay**: `insufficient` — insufficient: 1 currency figure(s) in the text and none of them survives the pay tests (A12). Not 'unpaid' and not 'undisclosed by policy'.

**work_authorization**: `insufficient` — insufficient: the posting says nothing about it. Absence is not denial (E3): this is NOT 'does not sponsor'.

## Software Engineer, Backend, Credit

`ashby:5598f7b8-4ae2-4105-a2b4-2d0f55c54c40` · ashby:ramp · https://jobs.ashbyhq.com/ramp/5598f7b8-4ae2-4105-a2b4-2d0f55c54c40

| claim | value | basis |
|---|---|---|
| `score` | 6 | `scorer:S-v5` |
| `remote_status` | remote | `field:isRemote` |
| `location` | New York, NY (HQ) | `field:location` |
| `pay` | insufficient | `body` |
| `work_authorization` | insufficient | `body` |
| `still_live` | insufficient | `no earlier observation` |
| `is_new` | insufficient | `no earlier observation` |

<details><summary>the score's trace, which sums to 6</summary>

- `S1_core` **+2** for *backend* — We are looking for a backend engineer to own the technical roadmap for underwriting, limit management, portfol
- `S1_core` **+2** for *distributed systems* — If you are obsessed with correctness, excited by ambiguity, and passionate about problems at the intersection 
- `S1_core` **+0** for *infrastructure* — Ramp is building the smart infrastructure for finance teams, embedded in the transaction flow of every dollar 
- `S2_language` **+2** for *python* — - Proficiency in Python or a comparable backend language.

</details>

**pay**: `insufficient` — insufficient: 4 currency figure(s) in the text and none of them survives the pay tests (A12). Not 'unpaid' and not 'undisclosed by policy'.

**work_authorization**: `insufficient` — insufficient: the posting says nothing about it. Absence is not denial (E3): this is NOT 'does not sponsor'.

## Backend Engineer - Data Platform

`lever:186b763a-2a61-4563-8813-ff6b40c9c8a7` · lever:spotify · https://jobs.lever.co/spotify/186b763a-2a61-4563-8813-ff6b40c9c8a7

| claim | value | basis |
|---|---|---|
| `score` | 6 | `scorer:S-v5` |
| `remote_status` | insufficient | `field:isRemote` |
| `location` | Stockholm | `field:location` |
| `pay` | insufficient | `body` |
| `work_authorization` | insufficient | `body` |
| `still_live` | insufficient | `no earlier observation` |
| `is_new` | insufficient | `no earlier observation` |

<details><summary>the score's trace, which sums to 6</summary>

- `S1_core` **+2** for *api* — You have solid experience building and running backend services and APIs in production with Java, and you care
- `S1_core` **+2** for *backend* — This is a backend role focused on data management, working on the problems at the core of any large data platf
- `S2_language` **+2** for *java* — You have solid experience building and running backend services and APIs in production with Java, and you care

</details>

**pay**: `insufficient` — insufficient: no currency figure in the text. Not 'unpaid' and not 'undisclosed by policy'.

**work_authorization**: `insufficient` — insufficient: the posting says nothing about it. Absence is not denial (E3): this is NOT 'does not sponsor'.

## Machine Learning Engineer - Subscriptions

`lever:19c12e29-b6d4-4d97-9053-48238fb7c381` · lever:spotify · https://jobs.lever.co/spotify/19c12e29-b6d4-4d97-9053-48238fb7c381

| claim | value | basis |
|---|---|---|
| `score` | 6 | `scorer:S-v5` |
| `remote_status` | insufficient | `field:isRemote` |
| `location` | London | `field:location` |
| `pay` | insufficient | `body` |
| `work_authorization` | insufficient | `body` |
| `still_live` | insufficient | `no earlier observation` |
| `is_new` | insufficient | `no earlier observation` |

<details><summary>the score's trace, which sums to 6</summary>

- `S2_language` **+2** for *python* — You have hands-on experience implementing and maintaining production ML systems in Python, Scala, or similar l
- `S4_ml` **+2** for *machine learning* — We build scalable machine learning solutions that personalize the subscriber journey, from conversion through 
- `S4_ml` **+2** for *pytorch* — You have hands-on experience implementing and maintaining production ML systems in Python, Scala, or similar l

</details>

**pay**: `insufficient` — insufficient: no currency figure in the text. Not 'unpaid' and not 'undisclosed by policy'.

**work_authorization**: `insufficient` — insufficient: the posting says nothing about it. Absence is not denial (E3): this is NOT 'does not sponsor'.

## The planted copy

`evidence/shortlist-summary-planted.json` is this summary with deliberate
errors in it, and says so in its own first field. It exists so the checks in
`reports/claims-matrix.md` can be shown catching something.

- **number** on `lever:9899871a-4307-4367-9f74-039569d7a650`: claims.score.value 8 → 99. a summary claiming 99 over a trace that sums to 8.
- **fact** on `lever:19c12e29-b6d4-4d97-9053-48238fb7c381`: claims.remote_status.value 'insufficient' → 'remote'. a summary calling a posting remote when the board sent no remote field for it.

