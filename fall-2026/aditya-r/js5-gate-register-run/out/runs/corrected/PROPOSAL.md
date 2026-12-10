# Corrected proposal (rules S1.1: every quote reproduces the source text; review X1)

- **Fingerprint:** `3c7397bdec11326666c1d5877a392d45a739f8dfc99fb2637f85a9f660468e95` (sha256 of the canonical JSON at the end of this page; recompute with `python3 -m js5 show proposal.json`)
- **Expires:** 2026-12-13T20:54:51Z = Sunday 2026-12-13 15:54:51 EST (America/New_York)
- **Observation:** Every claim is 'observed in this capture at this time'. A 2026-12-06 capture cannot establish that a job is live today.
- **Persona:** Priya Nair (fictional persona, JS1). **Purpose:** A reading list for Priya: postings worth her reading time, as observed on the dates below. It does not say that any job is open today, that she is eligible, or that applying is wise.
- **An approval permits only:** create one local file out/approved/<fingerprint>.json holding this proposal and the decision (create-only); show that file to Aditya as the reading list he approved for Priya.
- **It never permits:** applying to any job; emailing, messaging or calling anyone; logging in to any site; fetching anything (JS5 makes no network requests); approving any other or changed proposal; treating needs-a-person, overflow or skipped items as approved; sending or publishing anything.
- **Attention budget:** 5 covered items per decision; batch 1.

## THIS DECISION COVERS EXACTLY (2 items)

1. `greenhouse:figma:6233043004`
2. `greenhouse:figma:5551532004`

A decision must list exactly these keys in `covers` (APPROVAL.md §8, G8).

### 1. AI Engineer, Internal Tools (`greenhouse:figma:6233043004`)

- board `greenhouse:figma` · source `raw/live/20261206T205449Z_live_W-GH_greenhouse_figma.json.gz` `/jobs/20` (body sha256 `aec4a287eba9ab04…`)
- frozen filter: R 4 + S 0 + T 4 + E 0 + Y -1 = 7 · flags: AUTH_NONE_FOUND, YEARS_ABOVE_PRIYA
- Aditya's prior label: yes: Building internal AI tools aligns directly with her agent experience. (S43, Aditya, JS3; a87097d7:fall-2026/aditya-r/js3-filter-tool-score/labels/dev_labels.csv)
- posting URL (text only; never fetched): https://boards.greenhouse.io/figma/jobs/6233043004?gh_jid=6233043004

| claim | value | evidence |
|---|---|---|
| title | AI Engineer, Internal Tools | `/jobs/20/title` |
| location | San Francisco, CA • New York, NY • United States | `/jobs/20/location/name` |
| workplace | remote in the US (stated) | “This is a full time role that can be held from one of our US hubs or remotely in the United States.” |
| authorization | no statement found by this screen | — |
| level | states more experience than Priya has (0 full-time years; 8-month co-op) | “5+ years of software engineering experience building production applications, integrations, backend systems, or AI-powered products” |
| pay | pay range stated (verbatim below) | “$153,000—$296,000 USD” |
| observation | observed present in raw/live/20261206T205449Z_live_W-GH_greenhouse_figma.json.gz at 2026-12-06T20:54:52Z (not a claim that it is open now) | `/jobs/20/id` |

### 2. Software Engineer - Machine Learning (`greenhouse:figma:5551532004`)

- board `greenhouse:figma` · source `raw/live/20261206T205449Z_live_W-GH_greenhouse_figma.json.gz` `/jobs/121` (body sha256 `aec4a287eba9ab04…`)
- frozen filter: R 2 + S 0 + T 4 + E 0 + Y 0 = 6 · flags: AUTH_NONE_FOUND, YEARS_ABOVE_PRIYA
- Aditya's prior label: yes: ML software engineering warrants a read given her AI co-op. (S05, Aditya, JS3; a87097d7:fall-2026/aditya-r/js3-filter-tool-score/labels/dev_labels.csv)
- posting URL (text only; never fetched): https://boards.greenhouse.io/figma/jobs/5551532004?gh_jid=5551532004

| claim | value | evidence |
|---|---|---|
| title | Software Engineer - Machine Learning | `/jobs/121/title` |
| location | San Francisco, CA • New York, NY • United States | `/jobs/121/location/name` |
| workplace | remote in the US (stated) | “This is a full time role that can be held from one of our US hubs or remotely in the United States.” |
| authorization | no statement found by this screen | — |
| level | states more experience than Priya has (0 full-time years; 8-month co-op) | “5+ years of industry experience in software engineering, with 3+ years focused on applied machine learning or AI.” |
| pay | pay range stated (verbatim below) | “$153,000—$376,000 USD” |
| observation | observed present in raw/live/20261206T205449Z_live_W-GH_greenhouse_figma.json.gz at 2026-12-06T20:54:52Z (not a claim that it is open now) | `/jobs/121/id` |

## NOT COVERED BY THIS DECISION: needs a person (2)

### Software Engineer, Early Career (AI) (`ashby:notion:85947779-6b87-466a-98bc-30a640448c28`): LOCATION_CONFLICT

- **Question for Priya Nair (the candidate). She is fictional, so in this project the question goes to Aditya as her operator and stays open.**
  - The workplace signals conflict (see the workplace evidence). Would you take this role if it is hybrid or on-site in San Francisco, California? Only the employer can say what its policy is; the agent will not contact them.
  - Evidence they need: the workplace evidence below, the observation time, and the source pointer

- source `raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz` `/jobs/24` · frozen filter: R 2 + S 0 + T 3 + E 3 + Y 0 = 8 · prior label: yes: Both early-career level and AI engineering match her profile. (S50, Aditya, JS3; a87097d7:fall-2026/aditya-r/js3-filter-tool-score/labels/dev_labels.csv)

| claim | value | evidence |
|---|---|---|
| title | Software Engineer, Early Career (AI) | `/jobs/24/title` |
| location | San Francisco, California | `/jobs/24/location` |
| workplace | conflicting | `isRemote` = `true`<br>`workplaceType` = `"Hybrid"`<br>“#LI-Onsite” |
| authorization | no statement found by this screen | — |
| level | no exclusion or experience requirement found by this screen | — |
| pay | pay range stated (verbatim below) | “For roles based in San Francisco and New York, the estimated base salary range for this role is $130,000-$150,000.” |
| observation | observed present in raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz at 2026-12-06T20:54:51Z (not a claim that it is open now) | `/jobs/24/id` |

### Software Engineer, New Grad (Dec 2026) (`ashby:notion:e32799d2-8ef8-4803-8189-c72514afa816`): LOCATION_CONFLICT, GRAD_WINDOW_CONFLICT

- **Question for Priya Nair (the candidate). She is fictional, so in this project the question goes to Aditya as her operator and stays open.**
  - The workplace signals conflict (see the workplace evidence). Would you take this role if it is hybrid or on-site in San Francisco, California? Only the employer can say what its policy is; the agent will not contact them.
  - Evidence they need: the workplace evidence below, the observation time, and the source pointer
- **Question for Priya Nair (the candidate). She is fictional, so in this project the question goes to Aditya as her operator and stays open.**
  - The posting states two graduation conditions (quoted under level). You graduated in 2025-12. Which one applies to you, and do you want to ask the employer?
  - Evidence they need: the two quoted sentences, the observation time, and the source pointer

- source `raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz` `/jobs/72` · frozen filter: R 2 + S 0 + T 1 + E 3 + Y 0 = 6 · prior label: unsure: One line says graduate in December 2026 and another says by December 2026. Priya finished in December 2025, so eligibility depends on which wording governs. (A02, Aditya, JS3; a87097d7:fall-2026/aditya-r/js3-filter-tool-score/labels/audit_a4_labels.csv)

| claim | value | evidence |
|---|---|---|
| title | Software Engineer, New Grad (Dec 2026) | `/jobs/72/title` |
| location | San Francisco, California | `/jobs/72/location` |
| workplace | conflicting | `isRemote` = `true`<br>`workplaceType` = `"Hybrid"`<br>“#LI-Onsite” |
| authorization | no statement found by this screen | — |
| level | two graduation wordings; one includes a 2025-12 graduate | “To be eligible for this role, you need to graduate in December 2026 and be able to start full time by January/February 2027.”<br>“To be eligible for this role, you need to graduate by Dec 2026 and be able to start FTE by January/February 2027.” |
| pay | pay range stated (verbatim below) | “For roles based in San Francisco or New York City, the estimated salary range for this role is $135,000 - $155,000” |
| observation | observed present in raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz at 2026-12-06T20:54:51Z (not a claim that it is open now) | `/jobs/72/id` |

## NOT COVERED BY THIS DECISION: overflow (0)

(none)

## NOT COVERED BY THIS DECISION: skipped after the frozen filter (15)

| key | title | location | reasons | evidence |
|---|---|---|---|---|
| `greenhouse:databricks:6865698002` | — | — | DEAD | DEAD: not in the scoped capture; its endpoint returned 404 at 2026-12-06T20:56:53Z (raw/live/per_job/20261206T205652Z_live_perjob_databricks_6865698002.json.gz) |
| `greenhouse:databricks:6865704002` | — | — | DEAD | DEAD: absent from the verified-complete board raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz observed 2026-12-06T20:54:51Z |
| `greenhouse:databricks:6866549002` | — | — | DEAD | DEAD: absent from the verified-complete board raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz observed 2026-12-06T20:54:51Z |
| `greenhouse:databricks:6886281002` | — | — | DEAD | DEAD: absent from the verified-complete board raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz observed 2026-12-06T20:54:51Z |
| `greenhouse:databricks:8091041002` | Applied AI Engineer | Belgrade, Serbia | LOCATION | LOCATION: location = Belgrade, Serbia |
| `greenhouse:databricks:8133691002` | Software Engineer - New Grad (2027 Start) - Aarhus | Aarhus, Denmark | LOCATION, GRAD_WINDOW | LOCATION: location = Aarhus, Denmark<br>GRAD_WINDOW: You will graduate between fall 2026 and summer 2027 with a degree in Computer Science, Engineering, or related subject |
| `greenhouse:databricks:8546367002` | AI Engineer – Forward Deployed Engineering (AI FDE) | United States | LEVEL_EXCLUDED | LEVEL_EXCLUDED: It is not intended for internship, new graduate, or entry-level applicants. |
| `greenhouse:databricks:8574655002` | AI Engineer - FDE (Forward Deployed Engineer) | Seoul, South Korea | LOCATION | LOCATION: location = Seoul, South Korea |
| `greenhouse:databricks:8686204002` | Associate Forward Deployed Engineer (FDE) | Remote - Brazil; Sao Paulo, Brazil | LOCATION | LOCATION: location = Remote - Brazil; Sao Paulo, Brazil |
| `greenhouse:databricks:8760167002` | AI Engineer – Forward Deployed Engineering (AI FDE), U.S. Public Sector (Federal Focus) | Maryland; Virginia; Washington, D.C. | LOCATION_CONFLICT, AUTH_EXPLICIT | LOCATION_CONFLICT: This role can be remote.<br>AUTH_EXPLICIT: Due to federal contract requirements and client site access obligations, U.S. citizenship and eligibility for a U.S. government secret clearance are required to access classified information. |
| `greenhouse:databricks:8805655002` | デリバリーソリューションアーキテクト | Tokyo, Japan | FILTER_CANNOT_TELL, LOCATION | FILTER_CANNOT_TELL: posting.title is empty after normalization: role and level cannot be read<br>LOCATION: location = Tokyo, Japan |
| `greenhouse:databricks:8847747002` | Software Engineer - New Grad (2027 Start) - London | London, United Kingdom | LOCATION, GRAD_WINDOW | LOCATION: location = London, United Kingdom<br>GRAD_WINDOW: You will graduate between autumn 2026 and summer 2027 with a degree in Computer Science, Engineering, or related subject |
| `greenhouse:databricks:8878946002` | — | — | DEAD | DEAD: not in the scoped capture; its endpoint returned 404 at 2026-12-06T20:56:57Z (raw/live/per_job/20261206T205652Z_live_perjob_databricks_8878946002.json.gz) |
| `greenhouse:databricks:8907988002` | Associate Forward Deployed Engineer | New York City, New York | LOCATION | LOCATION: location = New York City, New York |
| `greenhouse:databricks:8910846002` | Associate Forward Deployed Engineer | Mountain View, California | LOCATION | LOCATION: location = Mountain View, California |

## NOT COVERED BY THIS DECISION: rejected by the frozen JS3 filter v1.1 (1140)

The sorted keys are in `filter_rejected_keys.txt` (sha256 `5542a883f203147bd10ab379be2ce6de17af24d9e2212b54ad67d687b3c63dcf`).

## Counts

- carried_forward_from_js3_not_in_scope: 5
- covered: 2
- defer: 2
- earlier_batches: 0
- frozen_filter_cannot_tell: 1
- frozen_filter_keep: 13
- frozen_filter_reject: 1140
- include: 2
- overflow: 0
- postings_in_scoped_captures: 1154
- screen_population: 19
- skip_after_filter: 15

## How to decide

Run `python3 -m js5 decision-template <this proposal.json>`, fill in `outcome`, `decided_utc` and `reason` yourself, save it in `decisions/`, then run `python3 -m js5 gate <proposal.json> <decision.json>`. The template alone is not a decision.

## The exact fingerprinted object

```json
{
 "attention_budget": 5,
 "counts": {
  "carried_forward_from_js3_not_in_scope": 5,
  "covered": 2,
  "defer": 2,
  "earlier_batches": 0,
  "frozen_filter_cannot_tell": 1,
  "frozen_filter_keep": 13,
  "frozen_filter_reject": 1140,
  "include": 2,
  "overflow": 0,
  "postings_in_scoped_captures": 1154,
  "screen_population": 19,
  "skip_after_filter": 15
 },
 "covered": [
  {
   "board": "greenhouse:figma",
   "claims": [
    {
     "evidence": [
      {
       "kind": "pointer",
       "pointer": "/jobs/20/title"
      }
     ],
     "field": "title",
     "value": "AI Engineer, Internal Tools"
    },
    {
     "evidence": [
      {
       "kind": "pointer",
       "pointer": "/jobs/20/location/name"
      }
     ],
     "field": "location",
     "value": "San Francisco, CA • New York, NY • United States"
    },
    {
     "evidence": [
      {
       "kind": "quote",
       "text": "This is a full time role that can be held from one of our US hubs or remotely in the United States."
      }
     ],
     "field": "workplace",
     "value": "remote in the US (stated)"
    },
    {
     "evidence": [],
     "field": "authorization",
     "value": "no statement found by this screen"
    },
    {
     "evidence": [
      {
       "kind": "quote",
       "text": "5+ years of software engineering experience building production applications, integrations, backend systems, or AI-powered products"
      }
     ],
     "field": "level",
     "value": "states more experience than Priya has (0 full-time years; 8-month co-op)"
    },
    {
     "evidence": [
      {
       "kind": "quote",
       "text": "$153,000—$296,000 USD"
      }
     ],
     "field": "pay",
     "value": "pay range stated (verbatim below)"
    },
    {
     "evidence": [
      {
       "kind": "pointer",
       "pointer": "/jobs/20/id"
      }
     ],
     "field": "observation",
     "value": "observed present in raw/live/20261206T205449Z_live_W-GH_greenhouse_figma.json.gz at 2026-12-06T20:54:52Z (not a claim that it is open now)"
    }
   ],
   "filter_score": "R 4 + S 0 + T 4 + E 0 + Y -1 = 7",
   "flags": [
    "AUTH_NONE_FOUND",
    "YEARS_ABOVE_PRIYA"
   ],
   "key": "greenhouse:figma:6233043004",
   "location": "San Francisco, CA • New York, NY • United States",
   "prior_human_label": "yes: Building internal AI tools aligns directly with her agent experience. (S43, Aditya, JS3; a87097d7:fall-2026/aditya-r/js3-filter-tool-score/labels/dev_labels.csv)",
   "rank": 1,
   "reasons": [],
   "source": {
    "body_sha256": "aec4a287eba9ab048ab331b3ad3081d1554ce8934f20e37a4c46a69f2692582c",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_figma.json.gz",
    "observed_utc": "2026-12-06T20:54:52Z",
    "pointer": "/jobs/20"
   },
   "title": "AI Engineer, Internal Tools",
   "url_text_only_never_fetched": "https://boards.greenhouse.io/figma/jobs/6233043004?gh_jid=6233043004"
  },
  {
   "board": "greenhouse:figma",
   "claims": [
    {
     "evidence": [
      {
       "kind": "pointer",
       "pointer": "/jobs/121/title"
      }
     ],
     "field": "title",
     "value": "Software Engineer - Machine Learning"
    },
    {
     "evidence": [
      {
       "kind": "pointer",
       "pointer": "/jobs/121/location/name"
      }
     ],
     "field": "location",
     "value": "San Francisco, CA • New York, NY • United States"
    },
    {
     "evidence": [
      {
       "kind": "quote",
       "text": "This is a full time role that can be held from one of our US hubs or remotely in the United States."
      }
     ],
     "field": "workplace",
     "value": "remote in the US (stated)"
    },
    {
     "evidence": [],
     "field": "authorization",
     "value": "no statement found by this screen"
    },
    {
     "evidence": [
      {
       "kind": "quote",
       "text": "5+ years of industry experience in software engineering, with 3+ years focused on applied machine learning or AI."
      }
     ],
     "field": "level",
     "value": "states more experience than Priya has (0 full-time years; 8-month co-op)"
    },
    {
     "evidence": [
      {
       "kind": "quote",
       "text": "$153,000—$376,000 USD"
      }
     ],
     "field": "pay",
     "value": "pay range stated (verbatim below)"
    },
    {
     "evidence": [
      {
       "kind": "pointer",
       "pointer": "/jobs/121/id"
      }
     ],
     "field": "observation",
     "value": "observed present in raw/live/20261206T205449Z_live_W-GH_greenhouse_figma.json.gz at 2026-12-06T20:54:52Z (not a claim that it is open now)"
    }
   ],
   "filter_score": "R 2 + S 0 + T 4 + E 0 + Y 0 = 6",
   "flags": [
    "AUTH_NONE_FOUND",
    "YEARS_ABOVE_PRIYA"
   ],
   "key": "greenhouse:figma:5551532004",
   "location": "San Francisco, CA • New York, NY • United States",
   "prior_human_label": "yes: ML software engineering warrants a read given her AI co-op. (S05, Aditya, JS3; a87097d7:fall-2026/aditya-r/js3-filter-tool-score/labels/dev_labels.csv)",
   "rank": 2,
   "reasons": [],
   "source": {
    "body_sha256": "aec4a287eba9ab048ab331b3ad3081d1554ce8934f20e37a4c46a69f2692582c",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_figma.json.gz",
    "observed_utc": "2026-12-06T20:54:52Z",
    "pointer": "/jobs/121"
   },
   "title": "Software Engineer - Machine Learning",
   "url_text_only_never_fetched": "https://boards.greenhouse.io/figma/jobs/5551532004?gh_jid=5551532004"
  }
 ],
 "decision_covers": [
  "greenhouse:figma:6233043004",
  "greenhouse:figma:5551532004"
 ],
 "does_not_permit": [
  "applying to any job",
  "emailing, messaging or calling anyone",
  "logging in to any site",
  "fetching anything (JS5 makes no network requests)",
  "approving any other or changed proposal",
  "treating needs-a-person, overflow or skipped items as approved",
  "sending or publishing anything"
 ],
 "expires_local": "Sunday 2026-12-13 15:54:51 EST (America/New_York)",
 "expires_utc": "2026-12-13T20:54:51Z",
 "filter_rejected": {
  "count": 1140,
  "keys_file": "filter_rejected_keys.txt",
  "keys_sha256": "5542a883f203147bd10ab379be2ce6de17af24d9e2212b54ad67d687b3c63dcf"
 },
 "label": "Corrected proposal (rules S1.1: every quote reproduces the source text; review X1)",
 "needs_a_person": [
  {
   "board": "ashby:notion",
   "claims": [
    {
     "evidence": [
      {
       "kind": "pointer",
       "pointer": "/jobs/24/title"
      }
     ],
     "field": "title",
     "value": "Software Engineer, Early Career (AI)"
    },
    {
     "evidence": [
      {
       "kind": "pointer",
       "pointer": "/jobs/24/location"
      }
     ],
     "field": "location",
     "value": "San Francisco, California"
    },
    {
     "evidence": [
      {
       "field": "isRemote",
       "kind": "field",
       "value": true
      },
      {
       "field": "workplaceType",
       "kind": "field",
       "value": "Hybrid"
      },
      {
       "kind": "quote",
       "text": "#LI-Onsite"
      }
     ],
     "field": "workplace",
     "value": "conflicting"
    },
    {
     "evidence": [],
     "field": "authorization",
     "value": "no statement found by this screen"
    },
    {
     "evidence": [],
     "field": "level",
     "value": "no exclusion or experience requirement found by this screen"
    },
    {
     "evidence": [
      {
       "kind": "quote",
       "text": "For roles based in San Francisco and New York, the estimated base salary range for this role is $130,000-$150,000."
      }
     ],
     "field": "pay",
     "value": "pay range stated (verbatim below)"
    },
    {
     "evidence": [
      {
       "kind": "pointer",
       "pointer": "/jobs/24/id"
      }
     ],
     "field": "observation",
     "value": "observed present in raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz at 2026-12-06T20:54:51Z (not a claim that it is open now)"
    }
   ],
   "filter_score": "R 2 + S 0 + T 3 + E 3 + Y 0 = 8",
   "flags": [
    "AUTH_NONE_FOUND"
   ],
   "key": "ashby:notion:85947779-6b87-466a-98bc-30a640448c28",
   "location": "San Francisco, California",
   "prior_human_label": "yes: Both early-career level and AI engineering match her profile. (S50, Aditya, JS3; a87097d7:fall-2026/aditya-r/js3-filter-tool-score/labels/dev_labels.csv)",
   "questions": [
    {
     "evidence_needed": "the workplace evidence below, the observation time, and the source pointer",
     "question": "The workplace signals conflict (see the workplace evidence). Would you take this role if it is hybrid or on-site in San Francisco, California? Only the employer can say what its policy is; the agent will not contact them.",
     "reason": "LOCATION_CONFLICT",
     "to": "Priya Nair (the candidate). She is fictional, so in this project the question goes to Aditya as her operator and stays open."
    }
   ],
   "reasons": [
    "LOCATION_CONFLICT"
   ],
   "source": {
    "body_sha256": "22ceced960bff04946e340f0d842db95c38fff9f9c14b345989668199e1beee1",
    "file": "raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz",
    "observed_utc": "2026-12-06T20:54:51Z",
    "pointer": "/jobs/24"
   },
   "title": "Software Engineer, Early Career (AI)",
   "url_text_only_never_fetched": "https://jobs.ashbyhq.com/notion/85947779-6b87-466a-98bc-30a640448c28"
  },
  {
   "board": "ashby:notion",
   "claims": [
    {
     "evidence": [
      {
       "kind": "pointer",
       "pointer": "/jobs/72/title"
      }
     ],
     "field": "title",
     "value": "Software Engineer, New Grad (Dec 2026)"
    },
    {
     "evidence": [
      {
       "kind": "pointer",
       "pointer": "/jobs/72/location"
      }
     ],
     "field": "location",
     "value": "San Francisco, California"
    },
    {
     "evidence": [
      {
       "field": "isRemote",
       "kind": "field",
       "value": true
      },
      {
       "field": "workplaceType",
       "kind": "field",
       "value": "Hybrid"
      },
      {
       "kind": "quote",
       "text": "#LI-Onsite"
      }
     ],
     "field": "workplace",
     "value": "conflicting"
    },
    {
     "evidence": [],
     "field": "authorization",
     "value": "no statement found by this screen"
    },
    {
     "evidence": [
      {
       "kind": "quote",
       "text": "To be eligible for this role, you need to graduate in December 2026 and be able to start full time by January/February 2027."
      },
      {
       "kind": "quote",
       "text": "To be eligible for this role, you need to graduate by Dec 2026 and be able to start FTE by January/February 2027."
      }
     ],
     "field": "level",
     "value": "two graduation wordings; one includes a 2025-12 graduate"
    },
    {
     "evidence": [
      {
       "kind": "quote",
       "text": "For roles based in San Francisco or New York City, the estimated salary range for this role is $135,000 - $155,000"
      }
     ],
     "field": "pay",
     "value": "pay range stated (verbatim below)"
    },
    {
     "evidence": [
      {
       "kind": "pointer",
       "pointer": "/jobs/72/id"
      }
     ],
     "field": "observation",
     "value": "observed present in raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz at 2026-12-06T20:54:51Z (not a claim that it is open now)"
    }
   ],
   "filter_score": "R 2 + S 0 + T 1 + E 3 + Y 0 = 6",
   "flags": [
    "AUTH_NONE_FOUND"
   ],
   "key": "ashby:notion:e32799d2-8ef8-4803-8189-c72514afa816",
   "location": "San Francisco, California",
   "prior_human_label": "unsure: One line says graduate in December 2026 and another says by December 2026. Priya finished in December 2025, so eligibility depends on which wording governs. (A02, Aditya, JS3; a87097d7:fall-2026/aditya-r/js3-filter-tool-score/labels/audit_a4_labels.csv)",
   "questions": [
    {
     "evidence_needed": "the workplace evidence below, the observation time, and the source pointer",
     "question": "The workplace signals conflict (see the workplace evidence). Would you take this role if it is hybrid or on-site in San Francisco, California? Only the employer can say what its policy is; the agent will not contact them.",
     "reason": "LOCATION_CONFLICT",
     "to": "Priya Nair (the candidate). She is fictional, so in this project the question goes to Aditya as her operator and stays open."
    },
    {
     "evidence_needed": "the two quoted sentences, the observation time, and the source pointer",
     "question": "The posting states two graduation conditions (quoted under level). You graduated in 2025-12. Which one applies to you, and do you want to ask the employer?",
     "reason": "GRAD_WINDOW_CONFLICT",
     "to": "Priya Nair (the candidate). She is fictional, so in this project the question goes to Aditya as her operator and stays open."
    }
   ],
   "reasons": [
    "LOCATION_CONFLICT",
    "GRAD_WINDOW_CONFLICT"
   ],
   "source": {
    "body_sha256": "22ceced960bff04946e340f0d842db95c38fff9f9c14b345989668199e1beee1",
    "file": "raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz",
    "observed_utc": "2026-12-06T20:54:51Z",
    "pointer": "/jobs/72"
   },
   "title": "Software Engineer, New Grad (Dec 2026)",
   "url_text_only_never_fetched": "https://jobs.ashbyhq.com/notion/e32799d2-8ef8-4803-8189-c72514afa816"
  }
 ],
 "overflow": [],
 "permits": [
  "create one local file out/approved/<fingerprint>.json holding this proposal and the decision (create-only)",
  "show that file to Aditya as the reading list he approved for Priya"
 ],
 "persona": "Priya Nair (fictional persona, JS1)",
 "purpose": "A reading list for Priya: postings worth her reading time, as observed on the dates below. It does not say that any job is open today, that she is eligible, or that applying is wise.",
 "schema": "js5-proposal/1",
 "scope": {
  "batch": 1,
  "boards": [
   {
    "board": "databricks",
    "body_sha256": "a01a051fb2c89eb5657ec120f44966778f8350450472cd27b2b7e13b17ce060c",
    "completeness": "verified",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz",
    "jobs": 845,
    "observed_utc": "2026-12-06T20:54:51Z",
    "provider": "greenhouse",
    "status": 200
   },
   {
    "board": "figma",
    "body_sha256": "aec4a287eba9ab048ab331b3ad3081d1554ce8934f20e37a4c46a69f2692582c",
    "completeness": "verified",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_figma.json.gz",
    "jobs": 132,
    "observed_utc": "2026-12-06T20:54:52Z",
    "provider": "greenhouse",
    "status": 200
   },
   {
    "board": "notion",
    "body_sha256": "22ceced960bff04946e340f0d842db95c38fff9f9c14b345989668199e1beee1",
    "completeness": "unverifiable",
    "file": "raw/live/20261206T205449Z_live_W-AB_ashby_notion.json.gz",
    "jobs": 177,
    "observed_utc": "2026-12-06T20:54:51Z",
    "provider": "ashby",
    "status": 200
   }
  ],
  "carried_forward": "config/watchlist.json",
  "earlier_batches": [],
  "inputs": {
   "boilerplate": {
    "file": "filters/boilerplate_segments.json",
    "sha256": "b14676577047155714332885408fa829ebb45a3d610f59dc1b0bd2e507d4f781"
   },
   "filter": {
    "file": "filters/v1.1.json",
    "sha256": "aa6d3111080c190a093a3431b79268205be18df48cd860e4717cbce53d27282d"
   },
   "persona": {
    "file": "resume/priya-nair.resume.example.json",
    "sha256": "a4fdbc960457ba911b9d3b8593400d17ea77f35a33ce2a508128c1694c4493c1"
   },
   "supplement": {
    "file": "persona/js5_supplement.json",
    "sha256": "3d61826f4ed57ff2928d11209f178c64aae3d196351f13aa04e62fb457785b8e"
   }
  },
  "observation_note": "Every claim is 'observed in this capture at this time'. A 2026-12-06 capture cannot establish that a job is live today.",
  "per_job": [
   {
    "body_sha256": "76fe0d64c21edde1aa258ae01c07a04323d95ab31b21822348d9e3f1f400dffe",
    "file": "raw/live/per_job/20261206T205652Z_live_perjob_databricks_6865698002.json.gz",
    "key": "greenhouse:databricks:6865698002",
    "observed_utc": "2026-12-06T20:56:53Z",
    "status": 404
   },
   {
    "body_sha256": "76fe0d64c21edde1aa258ae01c07a04323d95ab31b21822348d9e3f1f400dffe",
    "file": "raw/live/per_job/20261206T205652Z_live_perjob_databricks_8878946002.json.gz",
    "key": "greenhouse:databricks:8878946002",
    "observed_utc": "2026-12-06T20:56:57Z",
    "status": 404
   }
  ],
  "plant": null,
  "rules_version": "S1.1"
 },
 "skipped_after_filter": [
  {
   "evidence": [
    {
     "evidence": "not in the scoped capture; its endpoint returned 404 at 2026-12-06T20:56:53Z (raw/live/per_job/20261206T205652Z_live_perjob_databricks_6865698002.json.gz)",
     "reason": "DEAD"
    }
   ],
   "key": "greenhouse:databricks:6865698002",
   "location": null,
   "reasons": [
    "DEAD"
   ],
   "source": null,
   "title": null
  },
  {
   "evidence": [
    {
     "evidence": "absent from the verified-complete board raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz observed 2026-12-06T20:54:51Z",
     "reason": "DEAD"
    }
   ],
   "key": "greenhouse:databricks:6865704002",
   "location": null,
   "reasons": [
    "DEAD"
   ],
   "source": null,
   "title": null
  },
  {
   "evidence": [
    {
     "evidence": "absent from the verified-complete board raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz observed 2026-12-06T20:54:51Z",
     "reason": "DEAD"
    }
   ],
   "key": "greenhouse:databricks:6866549002",
   "location": null,
   "reasons": [
    "DEAD"
   ],
   "source": null,
   "title": null
  },
  {
   "evidence": [
    {
     "evidence": "absent from the verified-complete board raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz observed 2026-12-06T20:54:51Z",
     "reason": "DEAD"
    }
   ],
   "key": "greenhouse:databricks:6886281002",
   "location": null,
   "reasons": [
    "DEAD"
   ],
   "source": null,
   "title": null
  },
  {
   "evidence": [
    {
     "evidence": "location = Belgrade, Serbia",
     "reason": "LOCATION"
    }
   ],
   "key": "greenhouse:databricks:8091041002",
   "location": "Belgrade, Serbia",
   "reasons": [
    "LOCATION"
   ],
   "source": {
    "body_sha256": "a01a051fb2c89eb5657ec120f44966778f8350450472cd27b2b7e13b17ce060c",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz",
    "observed_utc": "2026-12-06T20:54:51Z",
    "pointer": "/jobs/22"
   },
   "title": "Applied AI Engineer"
  },
  {
   "evidence": [
    {
     "evidence": "location = Aarhus, Denmark",
     "reason": "LOCATION"
    },
    {
     "evidence": "You will graduate between fall 2026 and summer 2027 with a degree in Computer Science, Engineering, or related subject",
     "reason": "GRAD_WINDOW"
    }
   ],
   "key": "greenhouse:databricks:8133691002",
   "location": "Aarhus, Denmark",
   "reasons": [
    "LOCATION",
    "GRAD_WINDOW"
   ],
   "source": {
    "body_sha256": "a01a051fb2c89eb5657ec120f44966778f8350450472cd27b2b7e13b17ce060c",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz",
    "observed_utc": "2026-12-06T20:54:51Z",
    "pointer": "/jobs/393"
   },
   "title": "Software Engineer - New Grad (2027 Start) - Aarhus"
  },
  {
   "evidence": [
    {
     "evidence": "It is not intended for internship, new graduate, or entry-level applicants.",
     "reason": "LEVEL_EXCLUDED"
    }
   ],
   "key": "greenhouse:databricks:8546367002",
   "location": "United States",
   "reasons": [
    "LEVEL_EXCLUDED"
   ],
   "source": {
    "body_sha256": "a01a051fb2c89eb5657ec120f44966778f8350450472cd27b2b7e13b17ce060c",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz",
    "observed_utc": "2026-12-06T20:54:51Z",
    "pointer": "/jobs/10"
   },
   "title": "AI Engineer – Forward Deployed Engineering (AI FDE)"
  },
  {
   "evidence": [
    {
     "evidence": "location = Seoul, South Korea",
     "reason": "LOCATION"
    }
   ],
   "key": "greenhouse:databricks:8574655002",
   "location": "Seoul, South Korea",
   "reasons": [
    "LOCATION"
   ],
   "source": {
    "body_sha256": "a01a051fb2c89eb5657ec120f44966778f8350450472cd27b2b7e13b17ce060c",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz",
    "observed_utc": "2026-12-06T20:54:51Z",
    "pointer": "/jobs/9"
   },
   "title": "AI Engineer - FDE (Forward Deployed Engineer)"
  },
  {
   "evidence": [
    {
     "evidence": "location = Remote - Brazil; Sao Paulo, Brazil",
     "reason": "LOCATION"
    }
   ],
   "key": "greenhouse:databricks:8686204002",
   "location": "Remote - Brazil; Sao Paulo, Brazil",
   "reasons": [
    "LOCATION"
   ],
   "source": {
    "body_sha256": "a01a051fb2c89eb5657ec120f44966778f8350450472cd27b2b7e13b17ce060c",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz",
    "observed_utc": "2026-12-06T20:54:51Z",
    "pointer": "/jobs/25"
   },
   "title": "Associate Forward Deployed Engineer (FDE)"
  },
  {
   "evidence": [
    {
     "evidence": "This role can be remote.",
     "reason": "LOCATION_CONFLICT"
    },
    {
     "evidence": "Due to federal contract requirements and client site access obligations, U.S. citizenship and eligibility for a U.S. government secret clearance are required to access classified information.",
     "reason": "AUTH_EXPLICIT"
    }
   ],
   "key": "greenhouse:databricks:8760167002",
   "location": "Maryland; Virginia; Washington, D.C.",
   "reasons": [
    "LOCATION_CONFLICT",
    "AUTH_EXPLICIT"
   ],
   "source": {
    "body_sha256": "a01a051fb2c89eb5657ec120f44966778f8350450472cd27b2b7e13b17ce060c",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz",
    "observed_utc": "2026-12-06T20:54:51Z",
    "pointer": "/jobs/11"
   },
   "title": "AI Engineer – Forward Deployed Engineering (AI FDE), U.S. Public Sector (Federal Focus)"
  },
  {
   "evidence": [
    {
     "evidence": "posting.title is empty after normalization: role and level cannot be read",
     "reason": "FILTER_CANNOT_TELL"
    },
    {
     "evidence": "location = Tokyo, Japan",
     "reason": "LOCATION"
    }
   ],
   "key": "greenhouse:databricks:8805655002",
   "location": "Tokyo, Japan",
   "reasons": [
    "FILTER_CANNOT_TELL",
    "LOCATION"
   ],
   "source": {
    "body_sha256": "a01a051fb2c89eb5657ec120f44966778f8350450472cd27b2b7e13b17ce060c",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz",
    "observed_utc": "2026-12-06T20:54:51Z",
    "pointer": "/jobs/0"
   },
   "title": "デリバリーソリューションアーキテクト"
  },
  {
   "evidence": [
    {
     "evidence": "location = London, United Kingdom",
     "reason": "LOCATION"
    },
    {
     "evidence": "You will graduate between autumn 2026 and summer 2027 with a degree in Computer Science, Engineering, or related subject",
     "reason": "GRAD_WINDOW"
    }
   ],
   "key": "greenhouse:databricks:8847747002",
   "location": "London, United Kingdom",
   "reasons": [
    "LOCATION",
    "GRAD_WINDOW"
   ],
   "source": {
    "body_sha256": "a01a051fb2c89eb5657ec120f44966778f8350450472cd27b2b7e13b17ce060c",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz",
    "observed_utc": "2026-12-06T20:54:51Z",
    "pointer": "/jobs/394"
   },
   "title": "Software Engineer - New Grad (2027 Start) - London"
  },
  {
   "evidence": [
    {
     "evidence": "not in the scoped capture; its endpoint returned 404 at 2026-12-06T20:56:57Z (raw/live/per_job/20261206T205652Z_live_perjob_databricks_8878946002.json.gz)",
     "reason": "DEAD"
    }
   ],
   "key": "greenhouse:databricks:8878946002",
   "location": null,
   "reasons": [
    "DEAD"
   ],
   "source": null,
   "title": null
  },
  {
   "evidence": [
    {
     "evidence": "location = New York City, New York",
     "reason": "LOCATION"
    }
   ],
   "key": "greenhouse:databricks:8907988002",
   "location": "New York City, New York",
   "reasons": [
    "LOCATION"
   ],
   "source": {
    "body_sha256": "a01a051fb2c89eb5657ec120f44966778f8350450472cd27b2b7e13b17ce060c",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz",
    "observed_utc": "2026-12-06T20:54:51Z",
    "pointer": "/jobs/24"
   },
   "title": "Associate Forward Deployed Engineer"
  },
  {
   "evidence": [
    {
     "evidence": "location = Mountain View, California",
     "reason": "LOCATION"
    }
   ],
   "key": "greenhouse:databricks:8910846002",
   "location": "Mountain View, California",
   "reasons": [
    "LOCATION"
   ],
   "source": {
    "body_sha256": "a01a051fb2c89eb5657ec120f44966778f8350450472cd27b2b7e13b17ce060c",
    "file": "raw/live/20261206T205449Z_live_W-GH_greenhouse_databricks.json.gz",
    "observed_utc": "2026-12-06T20:54:51Z",
    "pointer": "/jobs/23"
   },
   "title": "Associate Forward Deployed Engineer"
  }
 ]
}
```
