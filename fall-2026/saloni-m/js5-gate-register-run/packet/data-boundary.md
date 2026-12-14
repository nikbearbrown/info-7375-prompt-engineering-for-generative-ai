# 2. Data boundary

Previous: [brief](brief.md). Next: [action-surface-map](action-surface-map.md).

The authoritative inventory is [REGISTER.md §1](../REGISTER.md) (D1–D11: source, label, storage,
retention, deletion, how it was checked). This page states the boundary itself and the places where
it is thin, so the [action map](action-surface-map.md) can be checked against it.

## Inside the boundary

| class | what | label (by what it is) |
|---|---|---|
| public | three board API responses; Ashby public job pages (read, not stored) | public |
| synthetic | the persona; 14 adversarial evaluation postings | synthetic |
| mine | approval records, decision reasons, my 87 JS3 hand labels | personal (mine, by choice) |
| generated | Claude's draft report and packet review | generated |
| earlier assignments (committed) | JS3's snapshot, labels and raw responses (read by `--seeded` and `build_eval_set.py`); JS4's `out/state/seen.json` (read by `build_eval_set.py`) | public postings + my labels (personal, mine) |

## Outside the boundary (excluded)

My real résumé, tracker, contacts and conversation transcripts (REGISTER D11), any page that needs a
login, any host not on the allow-list, and any page on `jobs.ashbyhq.com` other than a job page.

## Retention and deletion

As enforced by `js5.retention` from `config/register.json`: 60 days for `out/runs/`, `out/proposals/`
and `out/tracker/`; 365 days for `out/approvals/`, `out/eval/`, `out/failure/` (the controlled-failure
casebooks, "the failure record") and `out/demo/`. **No automatic retention** for `out/act/`,
`out/verify/`, `out/claims/`, `out/decisions.jsonl` and `review/`: they are not in that file, so they
stay until deleted by hand ([REGISTER](../REGISTER.md) D5, D10, D12, D15). Purge at course end; `python3 -m js5.retention` is a dry run until `--delete`
([REGISTER §1](../REGISTER.md)). Deleting from git history is **not** something the agent can do.

## Where the boundary is thin (seams)

1. **Raw responses keep posting text**, and posting text could name a recruiter. A proposal never
   holds posting text (only its sha256), but the raw files under `out/runs/*/snapshot/` do. They exist
   so the sha256 evidence can be re-checked. The grep on 2026-12-13 found one company role address
   and no personal e-mail. Names were not searched for.
2. **The A9 check reads a page the proposal step never read** (`jobs.ashbyhq.com`). It is public, and
   only the extracted fields are kept. That is why it is listed as a separate source (D3) and not
   folded into D2.
3. **The evaluation set copies 97 real postings' text into `eval/eval_set.json`**, committed. They are
   public ads from 2026-11-26, already present in JS3's committed snapshot.

Earlier boundary work: [JS1 action surfaces](../../js1-contract-and-watch/ACTION-SURFACES.md) (what a
résumé left in Claude's folder would expose), [JS4 PLAN §5](../../js4-plan-evidence-memory/PLAN.md)
(posting text as data).
