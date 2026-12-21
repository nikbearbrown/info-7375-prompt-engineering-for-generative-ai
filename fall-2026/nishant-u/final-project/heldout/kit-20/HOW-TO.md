# How to fill the answer sheet (20 postings)

1. Read `KIT.md` in this folder: K01 to K20, each with a title, company, location and posting text.
2. Label each posting using `RUBRIC.md` and nothing else.
3. In `answers.csv`, fill two columns on each row. Don't change `kit_id` or the header.
   - `label`: exactly one of `fit`, `fit-sponsorship-not-stated`, `not-fit`, `unknown`.
   - `note`: a few words, for example `3-5 years`, `Toronto`, `no sponsorship mention`. Optional. If it contains a comma, put the note in double quotes.

Example rows:

```text
K01,not-fit,8+ years
K02,fit-sponsorship-not-stated,Python SQL 2 yrs Boston
K03,unknown,
```

While labeling, don't open `heldout/sealed/`, the raw bodies under `runs/2026-12-17-heldout-c*/`, or `memory/memory.json`. Don't run any agent command on these postings, and don't ask Claude or anyone else how to label them.

When you're done:

```bash
python -m heldout.kit check
git add fall-2026/nishant-u/final-project/heldout/kit-20/answers.csv
git commit -m "Final: my held-out labels, before unsealing"
```

`check` prints only how many rows are labeled and the count of each label. The mapping is unsealed only after that commit.
