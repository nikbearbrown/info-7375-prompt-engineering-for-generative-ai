# How to fill the answer sheet

1. Read `heldout/kit/KIT.md`. It has 35 postings, K01 to K35. Each shows only a title, company, location and the posting text.
2. Label each posting using `RUBRIC.md` and nothing else.
3. Write your answers in `heldout/kit/answers.csv`. It has one row per kit id, already filled in. Keep the header and the `kit_id` column exactly as they are.

| Column | What to write |
|---|---|
| `kit_id` | Already filled in (K01 … K35). Don't change it. |
| `label` | Exactly one of the four codes below |
| `rubric_line` | The RUBRIC.md line you applied, for example `Fit`, `Fit: sponsorship not stated`, `Fit: no years stated`, `Not fit: different domain`, `Not fit: outside the US`, `Not fit: too senior`, `Not fit: manages people`, `Unknown: not enough details`, `Can't decide` |
| `note` | Optional: the words in the posting you relied on (for example "3–5 years", "Toronto, ON") |

| Code in `label` | Your RUBRIC.md label |
|---|---|
| `fit` | fit |
| `fit-sponsorship-not-stated` | fit, sponsorship not stated |
| `not-fit` | not fit |
| `unknown` | unknown |

A note with a comma needs quotes around it. A spreadsheet adds them for you; if you use one, save as **CSV UTF-8**.

## While labeling, don't

- open `heldout/sealed/`;
- open the raw bodies under `runs/2026-12-17-heldout-c1/` or `runs/2026-12-17-heldout-c2/`, or `memory/memory.json`;
- run any agent, filter or evaluation command on these postings;
- ask Claude, or anyone else, how to label a posting.

The labels have to be yours alone, made before any agent output exists for these postings.

## When you're done

```bash
python -m heldout.kit check
```

This prints how many rows are labeled and the count of each label. It never opens the sealed mapping. When it reports 35 of 35 labeled, commit the sheet on its own:

```bash
git add fall-2026/nishant-u/final-project/heldout/kit/answers.csv
git commit -m "Final: my held-out labels, before unsealing"
```

The mapping is unsealed only after that commit. Then its sha256 is compared with `SEAL.json`, the filter and evaluation run once, and the results are compared with your labels.
