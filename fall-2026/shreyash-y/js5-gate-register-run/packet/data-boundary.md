# Data boundary

The full inventory is [REGISTER.md section 1](../REGISTER.md#1-every-source-and-file-labelled-by-the-real-policy):
every source and file, its label (public, synthetic or personal), where it is stored, how long it is
kept and how it is deleted. In short:

- **Public:**
  - postings as the three boards' public APIs served them, and each posting's own page asked again
    (`runs/20261213-day4-LIVE/`);
  - run outputs;
  - proposals.
- **Synthetic:**
  - the persona Alex Morgan;
  - seeded, planted and fixture postings, each labelled in the file;
  - Alex's tracker.
- **Personal:**
  - Shreyash's name and typed reasons in `gate/decisions.jsonl` and `gate/audit.jsonl`;
  - his answers in `inputs/`;
  - Claude transcripts, which stay outside this folder;
  - his real résumé, contacts and tracker, which are never in this folder.

**Provenance.**

- The JS4 watchers fetched the lists on 2026-12-13 between 03:32:08 and 03:32:21 EST
  ([report](../runs/20261213-day4-LIVE/report.md)).
- Each offered posting's own page was asked again when the proposal was rebuilt (00:41 UTC on 12-14)
  and again at the effect boundary (00:44 UTC).

**Access.**

- The agent reads through two allow-lists only, GET only:
  - [`jsagent/policy.py`](../jsagent/policy.py): the three board-list endpoints;
  - [`js4/lookup.py`](../js4/lookup.py): the single-posting paths.
- The rule came from JS2's [GATE.md section 6](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/blob/177d5a8616304efabb44efaaf3ec76cbfbabdcc6/fall-2026/shreyash-y/js2-loop-tools-diff/GATE.md).
- The APIs need no credentials, so none exist to leak.

**Retention and deletion.** Shreyash's E1 rule:

- 30 days for raw postings and run outputs;
- 90 days for approval records and transcripts;
- deletion by `python3 -m js5 cleanup --apply`, tested on fixture files.

**Known gaps:**

- folders without a date (`runs/memory/`) are never deleted;
- the tracker and `inputs/` have no retention decided;
- anything pushed stays in git history.

**Exclusions.** The brief keeps Shreyash's real résumé, contacts, tracker and transcripts on his
machine. None of them is in this folder or its git history. Caches: the agent keeps none apart from
the saved raw responses listed above. JS4's notes store, described in its
[MEMORY.md](https://github.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/blob/90b599126efe0d2053affdbce4ca7fc7d7c5bcc6/fall-2026/shreyash-y/js4-plan-evidence-memory/MEMORY.md),
holds posting summaries and no personal data.
