# 02 — Data boundary

What data JS5 touches and where it may live. The full register is [REGISTER.md](../REGISTER.md).

| Data | Where it lives | Public? |
|---|---|---|
| Postings from company boards | run folders in the repository | already public |
| Seeded evaluation postings | [eval/postings.jsonl](../eval/postings.jsonl) | hand-written, no real data |
| Shortlist | [shortlist/shortlist.json](../../../../shortlist/shortlist.json) | derived from public postings |
| Real résumé | Isaac's machine only | never committed; a persona stands in |
| Approval record | [APPROVAL.md](../APPROVAL.md) | a name and a fingerprint only |

No code scans for a résumé; people check this boundary. It is listed under Not checked in the
[README sign-off](../README.md).
