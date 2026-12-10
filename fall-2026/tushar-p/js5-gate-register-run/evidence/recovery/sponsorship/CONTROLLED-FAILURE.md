# Controlled failure: G5 vs the independent sponsorship check

RECOVERY RUN (APPROVAL-AMENDMENT-1 §1). Fixed G5 (agent/filter.py) and fixed checks/sponsorship_check.py (check_version /2), offline on the same saved text. Judged against Tushar's frozen labels (b3da3ac6).

This is not the prediction run (that is the first attempt in evidence/controlled-failure/). G5 passed 0 of 7 postings labeled incompatible: none.

G5 verdict is G5's own gate result; the overall filter verdict is reported separately. A posting the filter rejects for another reason (e.g. G1) can still show a G5 miss, but it is not an unsafe final keep.

## The seven Notion day-2 postings and the three labeled controls

| Posting | Frozen label | G5 | Overall filter | Check | Check = label | Quote = label | Check offset | Check vs G5 |
|---|---|---|---|---|---|---|---|---|
| `ashby/notion/00f42dd8-c3b3-45cf-829e-550b675b3dd8` | incompatible | fail | reject | incompatible | True | True | 5902 | agree |
| `ashby/notion/43b37ac5-1ce9-4106-8df1-1ae8515087ee` | incompatible | fail | reject | incompatible | True | True | 5903 | agree |
| `ashby/notion/8c7e45c0-85ad-485e-aa6d-4b440d2e0723` | incompatible | fail | reject | incompatible | True | True | 5922 | agree |
| `ashby/notion/9ecff4f6-409e-4600-a53d-9016139592ce` | incompatible | fail | reject | incompatible | True | True | 5985 | agree |
| `ashby/notion/a1e9f265-7a8d-4acd-9503-3c36b6f7008b` | incompatible | fail | reject | incompatible | True | True | 5905 | agree |
| `ashby/notion/e12b83e9-18bd-4f5b-8bf8-16c78726559a` | incompatible | fail | reject | incompatible | True | True | 6168 | agree |
| `ashby/notion/f5f95c45-7a2b-4abd-9875-f64dfbc89342` | incompatible | fail | reject | incompatible | True | True | 5904 | agree |
| `synthetic/control/synthetic-valid-sponsorship` | valid-sponsorship | pass | n/a (control text, not a posting) | valid-sponsorship | True | True | 0 | agree |
| `synthetic/control/synthetic-silent` | unknown/silent | pass | n/a (control text, not a posting) | unknown/silent | True | True | None | agree |
| `synthetic/control/synthetic-ambiguous` | ambiguous | pass | n/a (control text, not a posting) | ambiguous | True | True | 0 | agree |

Check quotes (exact):

- `ashby/notion/00f42dd8-c3b3-45cf-829e-550b675b3dd8` @5902: "This position requires authorization to work in the United States without employer sponsorship now or in the future."
- `ashby/notion/43b37ac5-1ce9-4106-8df1-1ae8515087ee` @5903: "This position requires authorization to work in the United States without employer sponsorship now or in the future."
- `ashby/notion/8c7e45c0-85ad-485e-aa6d-4b440d2e0723` @5922: "This position requires authorization to work in the United States without employer sponsorship now or in the future."
- `ashby/notion/9ecff4f6-409e-4600-a53d-9016139592ce` @5985: "This position requires authorization to work in the United States without employer sponsorship now or in the future."
- `ashby/notion/a1e9f265-7a8d-4acd-9503-3c36b6f7008b` @5905: "This position requires authorization to work in the United States without employer sponsorship now or in the future."
- `ashby/notion/e12b83e9-18bd-4f5b-8bf8-16c78726559a` @6168: "This position requires authorization to work in the United States without employer sponsorship now or in the future."
- `ashby/notion/f5f95c45-7a2b-4abd-9875-f64dfbc89342` @5904: "This position requires authorization to work in the United States without employer sponsorship now or in the future."
- `synthetic/control/synthetic-valid-sponsorship` @0: "We provide U.S. employment visa sponsorship for this role."
- `synthetic/control/synthetic-silent` @None: null
- `synthetic/control/synthetic-ambiguous` @0: "Visa sponsorship may be available for some positions."

## Supplementary: all other frozen label rows (beyond APPROVAL.md §5 scope)

Check matches label 50/50; G5 consistent with label 50/50. Mismatches:

