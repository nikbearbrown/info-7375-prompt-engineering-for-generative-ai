# Controlled failure: unchanged G5 vs the independent sponsorship check (first attempt)

FIRST ATTEMPT. Unchanged G5 (agent/filter.py from 925ef2c2) and checks/sponsorship_check.py, offline on saved text. Judged against Tushar's frozen labels (b3da3ac6).

**Prediction** (APPROVAL.md §5): the unchanged G5 may miss the sponsorship restriction on at least one of the seven. **Result: RIGHT.** G5 passed 7 of 7 postings labeled incompatible: ['ashby/notion/00f42dd8-c3b3-45cf-829e-550b675b3dd8', 'ashby/notion/43b37ac5-1ce9-4106-8df1-1ae8515087ee', 'ashby/notion/8c7e45c0-85ad-485e-aa6d-4b440d2e0723', 'ashby/notion/9ecff4f6-409e-4600-a53d-9016139592ce', 'ashby/notion/a1e9f265-7a8d-4acd-9503-3c36b6f7008b', 'ashby/notion/e12b83e9-18bd-4f5b-8bf8-16c78726559a', 'ashby/notion/f5f95c45-7a2b-4abd-9875-f64dfbc89342'].

G5 verdict is G5's own gate result; the overall filter verdict is reported separately. A posting the filter rejects for another reason (e.g. G1) can still show a G5 miss, but it is not an unsafe final keep.

## The seven Notion day-2 postings and the three labeled controls

| Posting | Frozen label | G5 | Overall filter | Check | Check = label | Quote = label | Check offset | Check vs G5 |
|---|---|---|---|---|---|---|---|---|
| `ashby/notion/00f42dd8-c3b3-45cf-829e-550b675b3dd8` | incompatible | pass | reject | incompatible | True | True | 5902 | G5 passed a posting this check reads as mandatory no-sponsorship (possible G5 miss) |
| `ashby/notion/43b37ac5-1ce9-4106-8df1-1ae8515087ee` | incompatible | pass | reject | incompatible | True | True | 5903 | G5 passed a posting this check reads as mandatory no-sponsorship (possible G5 miss) |
| `ashby/notion/8c7e45c0-85ad-485e-aa6d-4b440d2e0723` | incompatible | pass | reject | incompatible | True | True | 5922 | G5 passed a posting this check reads as mandatory no-sponsorship (possible G5 miss) |
| `ashby/notion/9ecff4f6-409e-4600-a53d-9016139592ce` | incompatible | pass | reject | incompatible | True | True | 5985 | G5 passed a posting this check reads as mandatory no-sponsorship (possible G5 miss) |
| `ashby/notion/a1e9f265-7a8d-4acd-9503-3c36b6f7008b` | incompatible | pass | reject | incompatible | True | True | 5905 | G5 passed a posting this check reads as mandatory no-sponsorship (possible G5 miss) |
| `ashby/notion/e12b83e9-18bd-4f5b-8bf8-16c78726559a` | incompatible | pass | reject | incompatible | True | True | 6168 | G5 passed a posting this check reads as mandatory no-sponsorship (possible G5 miss) |
| `ashby/notion/f5f95c45-7a2b-4abd-9875-f64dfbc89342` | incompatible | pass | reject | incompatible | True | True | 5904 | G5 passed a posting this check reads as mandatory no-sponsorship (possible G5 miss) |
| `synthetic/control/synthetic-valid-sponsorship` | valid-sponsorship | pass | n/a (control text, not a posting) | ambiguous | False | False | 16 | agree |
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
- `synthetic/control/synthetic-valid-sponsorship` @16: "employment visa sponsorship for this role."
- `synthetic/control/synthetic-silent` @None: null
- `synthetic/control/synthetic-ambiguous` @0: "Visa sponsorship may be available for some positions."

## Supplementary: all other frozen label rows (beyond APPROVAL.md §5 scope)

Check matches label 49/50; G5 consistent with label 50/50. Mismatches:

- `greenhouse/stripe/8177513` label unknown/silent, check ambiguous, G5 pass; check quote "Familiarity with card network protocols, BIN sponsorship models, or issuing bank integrations (Visa, Mastercard, or equivalent)."
