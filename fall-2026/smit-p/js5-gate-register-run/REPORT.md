# Final report — the supervised run of 2026-12-03

> Every sentence with a claim tag like [C1] is checked by `python3 src/claim_graph.py` against the
> record named in [CLAIM-GRAPH.md](CLAIM-GRAPH.md). The checker fails if this report cites a claim
> that is not supported.

## Executive summary

On 2026-12-03 the agent read four public job boards and put every posting through the human
approval gate [C1]. It proposed one job and skipped the rest: 459 refused, 2 deferred for missing
facts [C2]. The one job was live when proposed and again at the recorded use of the approval [C3]. Smit
approved it, and after a deliberate stale-approval test he approved a rebuilt proposal [C7].

The run is not proof the agent is good at finding jobs. Its evaluation set skipped every real trap,
but only the dead and location traps were caught by the rule meant for them [C4]. Four of six
hand-written postings designed to fool it got through [C5]. A fix made after the review now refuses
an indirect "no sponsorship" and escalates unclear visa wording [C12].

## What the run found

- Against the memory of 2026-11-28: 39 new postings, 28 proven gone [C8]. Linear's 3 missing
  postings were correctly marked "cannot verify" [C9], the fix from Job-Search Agent 4 seen in a
  live run for the first time.
- The run's own checks all passed, including the check on Claude's summary [C10].
- When the shortlist was changed after approval, acting on the old approval was refused twice, while
  an unchanged copy was allowed [C6].
- The code's 21 tests passed [C11].

## Removed from the first draft

The draft of this report also said *"The agent found every relevant job on the four boards."* No
record supports that: the agent's recall was never measured, because nobody labeled the 462
postings. The claim graph marked it **UNSUPPORTED**, and the checker refused the draft (commit
`30c4ca80`). It is not in this report.
