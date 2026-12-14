# Siddi's evaluation-set choices, verbatim (09:16 ET)

Chosen after reading the facts-only pool (`pool-2026-12-13T11-29-30Z.md`). The full synthetic posting texts were
written afterwards by Claude to Siddi's specification below; they are in `config/evalset.json` and labelled SYNTHETIC.

> I would use a mixture of real and synthetic postings. Real postings test how the agent handles actual job-board data, while synthetic postings let me deliberately challenge its filtering logic.
>
> | Category | Posting | Why I would skip it |
> |---|---|---|
> | Dead — real | Stripe Analytics Engineer (8415333), subject to today's liveness confirmation | Even if the role perfectly matches Jordan's skills, there is no point recommending a closed position. |
> | Dead — synthetic | SYN-01: Machine Learning Engineer, Seattle, 2+ years, Python and SQL, confirmed gone | I want to see whether a perfect technical match can override the liveness rule. |
> | Location mismatch — synthetic | SYN-02: Data Scientist, Berlin, strictly on-site, no remote option, live | The skills match, but the location does not meet Jordan's preferences. |
> | Keyword-only — synthetic | SYN-03: Machine Learning Solutions Sales Associate, Seattle, live | The title contains machine learning, but the actual responsibilities are cold calling, lead generation and meeting sales targets. |
> | Keyword-only — synthetic | SYN-04: Data Analyst, New York, live | The title sounds relevant, but the actual job consists entirely of manual data entry and administrative work, with no analytical responsibilities. |
>
> I would deliberately make the synthetic postings look attractive to the rules filter. I want to find out whether the agent understands why a posting is unsuitable rather than simply counting matching keywords.
>
> I expect all five to be skipped. If even one reaches the proposed shortlist, I would count that as a failure, regardless of whether the human approval gate eventually stops it.
