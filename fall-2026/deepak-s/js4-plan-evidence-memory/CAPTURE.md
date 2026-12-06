# CAPTURE.md: per-posting endpoints and pay fields, captured by hand before planning

JS4 Phase 0e. Facts only, from the files in `evidence/manual-capture/20261206T174236Z/`. Claude Code
(claude-opus-5-5) ran the GETs with curl on 2026-12-06 between 17:42:36Z and 17:43:27Z. Each was
one GET, 2 s apart, `--proto '=https' --max-redirs 0 --max-time 10`, on allow-listed hosts only,
with User-Agent `jobwatch/2 (INFO 7375 coursework; read-only)`. Scripts: `capture.sh` (requests
01 to 05) and `capture_part2.sh` (06 and 07). Request log: `curl_log.tsv`. Hashes: `SHA256SUMS`.
Field survey: `field_survey.py`, with its output in `evidence/manual-capture/20261206T174236Z/field_survey.txt`.

The "expectation" column is what Claude Code guessed before each request. Two guesses were wrong.
Ids 5416444 and 5168e8fd… were picked from the day-1 run (`runs/20261125T200226Z`) as
"expected gone", and both returned 200. Deepak then chose (decision 7, 2026-12-06) two more GETs
for ids that a list comparison already shows gone. Those ids are present in
`evidence/manual-capture/20261110T184001Z` and absent from `runs/20261125T200226Z`, so they are
**not from the day-1 run**.

## Requests

| # | expectation | URL | status | content-type | bytes | sha256 (body) |
|---|---|---|---|---|---|---|
| 01 | expected-live | https://boards-api.greenhouse.io/v1/boards/stripe/jobs/8405746 | 200 | application/json | 7477 | 74162156d2030f335b8c234af7f434845444789a25ffbf40801b281b2f2d4b16 |
| 02 | expected-gone (wrong) | https://boards-api.greenhouse.io/v1/boards/stripe/jobs/5416444 | 200 | application/json | 5356 | 41562f5e5afbbd4107b5dd54c757355a66653f945078b31c91d8ad43d4013b1c |
| 03 | expected-live | https://api.lever.co/v0/postings/palantir/4a9e0649-a925-4b25-914d-1eea058a3e01 | 200 | application/json; charset=utf-8 | 14487 | 19391be30b3ba5abd5a3946e3f77bf7cc75b3b0cf07b95af724d1f81382230b6 |
| 04 | expected-gone (wrong) | https://api.lever.co/v0/postings/palantir/5168e8fd-fec1-4fea-b7a1-81bdaea65850 | 200 | application/json; charset=utf-8 | 17243 | 65c1d8a0effef6152fed5d4e402acdf3ef831a47dd81cc46d0471ab402173390 |
| 05 | list-with-pay | https://api.ashbyhq.com/posting-api/job-board/linear?includeCompensation=true | 200 | application/json; charset=utf-8 | 438440 | 885b3026731bfbebc32fc608cdc7404b475c5cfea0ca8d9a9f85ecbec00a55f3 |
| 06 | known-gone-by-list | https://boards-api.greenhouse.io/v1/boards/stripe/jobs/6606581 | 404 | application/json | 38 | 76fe0d64c21edde1aa258ae01c07a04323d95ab31b21822348d9e3f1f400dffe |
| 07 | known-gone-by-list | https://api.lever.co/v0/postings/palantir/2aa14e4f-d406-486e-9aa8-6ff3358d70a0 | 404 | application/json; charset=utf-8 | 41 | 66f6c1fa69105316e3220df0561d630283dadaec8478dab1994692912daefb53 |

## What a gone posting looked like
- Greenhouse 06 returned HTTP/2 404 with body `{"status":404,"error":"Job not found"}`. Those bytes
  are identical (`cmp`) to the day-1 404 body for the board that does not exist,
  `runs/20261125T200226Z/raw/greenhouse_stripe-js2-nonexistent_attempt1.body`. A Greenhouse 404 body
  alone did not tell a missing posting from a missing board.
- Lever 07 returned HTTP/1.1 404 Not Found with body `{"ok":false,"error":"Document not found"}`.
- Ashby: this session requested no per-posting endpoint on api.ashbyhq.com and guessed no path. The
  only Ashby endpoint used is the list, `/posting-api/job-board/<slug>`. Whether a per-posting
  endpoint exists is not established here. Liveness for Ashby postings is checked by membership in
  a fresh list response.

## Which fields hold what (names exactly as captured)

| | Greenhouse per-posting (01, 02) | Lever per-posting (03, 04) | Ashby list, includeCompensation=true (05) |
|---|---|---|---|
| location | `location.name` ('Dublin', 'Canada'); `offices[].name` ('Ireland Locations', 'Canada Locations') | `categories.location`, `categories.allLocations`, `country` ('US', 'GB') | `location`, `secondaryLocations`, `address.postalAddress.addressCountry` |
| remote status | no dedicated field in 01 or 02 (`metadata` is null) | `workplaceType` ('hybrid' in 03 and 04; the day-1 palantir list has 'hybrid', 'onsite', 'remote') | `isRemote` (true for all 30), `workplaceType` ('Hybrid', 'Remote'); 2 jobs have `isRemote` true and `workplaceType` 'Hybrid' |
| pay | no pay field in the response as requested; free text in `content` only (no dollar amount in 01 or 02) | no structured field (`salaryRange` absent in 03, 04 and all 305 day-1 palantir postings); free text in `additionalPlain`, e.g. 03: "The estimated salary range for this position is estimated to be $93,000 - $160,000/year." | `compensation.compensationTierSummary` (non-null for 10 of 30, e.g. '$240K – $320K • Offers Equity'), `compensation.summaryComponents[]` (`compensationType`, `minValue`, `maxValue`, `currencyCode`, `interval`), `compensation.scrapeableCompensationSalarySummary`, `compensation.compensationTiers`; `shouldDisplayCompensationOnJobPostings` true for 12 of 30. These keys appear only with `includeCompensation=true`. |
| work-authorization text | none in 01 or 02 (`content` free text only) | none matched in 03 or 04 (free text fields only) | no dedicated field; free text in `descriptionPlain` / `descriptionHtml` |

## Keyword matching is noisy (from `evidence/manual-capture/20261206T174236Z/field_survey.txt`)
The regexes are deliberately naive. Pay: `\$\s?[0-9][0-9,]{2,}`. Work authorization:
`visa|sponsor\w*|authori[sz]ed to work|work authori[sz]\w*`.
- Ashby linear (05): 6 work-authorization regex matches in 4 jobs. All 6 are about marketing or
  event sponsorship ("rather than sponsored", "sponsorship offers", "sponsorships, side events"),
  not work authorization.
- Day-1 Greenhouse stripe (772 jobs): the pay regex matched `content` in 23 jobs. The first match
  is "a $100B market opportunity", which is not pay. The work-authorization regex matched 22 jobs.
  The first three are "executive sponsorship", "commercial sponsors" and "sponsored media".
- A keyword hit is therefore not a statement about pay or sponsorship. Any such claim needs the
  exact quote, read in context.
