# Re-check of `2026-11-28T17-01-10Z-day2-live` with checks v5

Recomputed by `python3 -m js4.recheck` from this run's saved Claude replies (dates below) and saved board bytes. No network, no new Claude call. The run's `checks.jsonl` and the memory it wrote were **not** changed.

24 claim checks recomputed; **4 changed**.

| posting | check | claim | as run | now | why now | employer disagrees with itself |
|---|---|---|---|---|---|---|
| `greenhouse:klaviyo:8041054003` | C3 structured ATS fields | location [] / not_stated | verified | **verified** | every city and the workplace agree |  |
| `greenhouse:klaviyo:8041054003` | C4 quote lookup + lexicon + polarity | sponsorship=not_stated | verified | **verified** | none of 17 sponsorship terms appears (a lexicon can miss phrasing) |  |
| `greenhouse:klaviyo:8041054003` | C5 numbers recomputed from the source | pay 116000-174000 year | verified | **verified** | min and max are one stated range |  |
| `greenhouse:klaviyo:8199437003` | C3 structured ATS fields | location ['Boston'] / onsite | not_checkable | **not_checkable** | the board gives no workplace field and the location 'Boston, MA / Boston, Massachusetts, United States' does not say remote, so 'onsite' cannot be checked against a structured fiel |  |
| `greenhouse:klaviyo:8199437003` | C4 quote lookup + lexicon + polarity | sponsorship=not_stated | verified | **verified** | none of 17 sponsorship terms appears (a lexicon can miss phrasing) |  |
| `greenhouse:klaviyo:8199437003` | C5 numbers recomputed from the source | pay 116000-174000 year | verified | **verified** | min and max are one stated range |  |
| `greenhouse:klaviyo:7792539003` | C3 structured ATS fields | location [] / remote | contradicted | **contradicted** | 'remote' but the structured location 'Boston, MA / Boston, Massachusetts, United States' does not say remote (and this board has no workplace field) | yes |
| `greenhouse:klaviyo:7792539003` | C4 quote lookup + lexicon + polarity | sponsorship=not_stated | verified | **verified** | none of 17 sponsorship terms appears (a lexicon can miss phrasing) |  |
| `greenhouse:klaviyo:7792539003` | C5 numbers recomputed from the source | pay 116000-174000 year | verified | **verified** | min and max are one stated range |  |
| `greenhouse:toast:8164283` | C3 structured ATS fields | location ['Boston', 'New York'] / hybrid | contradicted | **not_checkable** ⟵ changed | the posting offers several arrangements ('US (remote), Boston (hybrid), or New York (hybrid)'); the structured field says 'remote'; a one-value claim of 'hybrid' can be neither con | yes |
| `greenhouse:toast:8164283` | C4 quote lookup + lexicon + polarity | sponsorship=not_stated | verified | **verified** | none of 17 sponsorship terms appears (a lexicon can miss phrasing) |  |
| `greenhouse:toast:8164283` | C5 numbers recomputed from the source | pay 104000-213000 year | verified | **contradicted** ⟵ changed | 104000 and 213000 both appear, but not as one stated range: the claim merges different ranges (e.g. pay zones) |  |
| `greenhouse:toast:8386144` | C3 structured ATS fields | location [] / hybrid | contradicted | **contradicted** | workplace 'hybrid' but the structured field says 'remote' | yes |
| `greenhouse:toast:8386144` | C4 quote lookup + lexicon + polarity | sponsorship=not_stated | verified | **verified** | none of 17 sponsorship terms appears (a lexicon can miss phrasing) |  |
| `greenhouse:toast:8386144` | C5 numbers recomputed from the source | pay 104000-213000 year | verified | **contradicted** ⟵ changed | 104000 and 213000 both appear, but not as one stated range: the claim merges different ranges (e.g. pay zones) |  |
| `ashby:linear:0c7c2e26-0a98-42cf-a47c-9a3999fb513b` | C3 structured ATS fields | location [] / remote | verified | **verified** | every city and the workplace agree |  |
| `ashby:linear:0c7c2e26-0a98-42cf-a47c-9a3999fb513b` | C4 quote lookup + lexicon + polarity | sponsorship=not_stated | verified | **verified** | none of 17 sponsorship terms appears (a lexicon can miss phrasing) |  |
| `ashby:linear:0c7c2e26-0a98-42cf-a47c-9a3999fb513b` | C5 numbers recomputed from the source | pay 174000-245000 year | verified | **verified** | min and max are one stated range |  |
| `lever:spotify:ced2c220-6b5c-4e74-8e06-37d50985097c` | C3 structured ATS fields | location ['New York, NY'] / hybrid | contradicted | **contradicted** | workplace 'hybrid' but the structured field says 'remote' | yes |
| `lever:spotify:ced2c220-6b5c-4e74-8e06-37d50985097c` | C4 quote lookup + lexicon + polarity | sponsorship=not_stated | verified | **verified** | none of 17 sponsorship terms appears (a lexicon can miss phrasing) |  |
| `lever:spotify:ced2c220-6b5c-4e74-8e06-37d50985097c` | C5 numbers recomputed from the source | pay 132948-189927 year | contradicted | **verified** ⟵ changed | min and max are one stated range |  |
| `lever:spotify:9899871a-4307-4367-9f74-039569d7a650` | C3 structured ATS fields | location [] / remote | verified | **verified** | every city and the workplace agree |  |
| `lever:spotify:9899871a-4307-4367-9f74-039569d7a650` | C4 quote lookup + lexicon + polarity | sponsorship=not_stated | verified | **verified** | none of 17 sponsorship terms appears (a lexicon can miss phrasing) |  |
| `lever:spotify:9899871a-4307-4367-9f74-039569d7a650` | C5 numbers recomputed from the source | pay 132948-189927 year | verified | **verified** | min and max are one stated range |  |
