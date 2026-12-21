# Held-out log

Everything below was run by Claude Code on 2026-12-17 in Nishant U's session, under the rules frozen in commit `a0b00937`. Times are UTC.

## Capture (live)

```bash
python -m heldout.capture --capture C1 --run-id 2026-12-17-heldout-c1 --live
python -m heldout.capture --capture C2 --run-id 2026-12-17-heldout-c2 --live
```

| Capture | Board | HTTP | Jobs listed | Attempts | Addresses replaced | Saved body sha256 |
|---|---|---|---:|---:|---:|---|
| C1 (23:46:51–52) | greenhouse:faire | 200 | 64 | 1 | 0 | `5e3d3cc8cd51…` |
| C1 | greenhouse:instacart | 200 | 90 | 1 | 0 | `91507f2a342b…` |
| C1 | ashby:poshmark | 200 | 29 | 1 | 0 | `f72ef686baaa…` |
| C2 (23:46:53) | greenhouse:stitchfix | 200 | 10 | 1 | 20 | `d56c47de01a2…` |
| C2 | greenhouse:renttherunway | 200 | 26 | 1 | 0 | `2b42d9363adf…` |

- 5 GET requests in total: C1 used 3 of its 10, C2 used 2 of its 10. No retries, no per-job requests, no redirects.
- `memory/memory.json` and `notes/notes.jsonl` were unchanged; each `capture.json` records their hashes.
- The 20 addresses in the Stitch Fix list were replaced by `[email removed]` before saving. The original bytes were not kept; each meta file records the sha256 of the fetched bytes. Afterwards, a search of both capture folders found no address.
- Full hashes and attempt times are in `runs/2026-12-17-heldout-c{1,2}/capture.json` and the `raw/*.meta.json` files.

## Kit

```bash
python -m heldout.kit build --c1 2026-12-17-heldout-c1 --c2 2026-12-17-heldout-c2
python -m heldout.kit check        # 0 of 35 labeled, 35 blank
```

- 35 postings in `heldout/kit/KIT.md`, with a blank `answers.csv`. Instructions are in `HOW-TO.md`.
- The sealed mapping, `heldout/sealed/mapping.json`, is git-ignored and was not committed. Its sha256, `c3ddd4e7f9d746081131fcc3ac532d57960f50c055ea05a94111e8b156fec786`, is in `SEAL.json`.
- Leak scan of KIT.md, run after the build without printing any posting:
  - 0 job ids from either capture or from memory;
  - 0 email addresses;
  - no board system names ("ashby", "boards-api", "gh_jid"), and no memory or verdict words;
  - one "Greenhouse": posting text naming an applicant-tracking skill;
  - 11 links inside posting texts (company pages, application forms, one shortened link), none containing a job id.
- No filter, evaluation or model call has run on any captured posting.

## Known limits

- Company names are shown, so the company is known for each posting.
- `RULES.md` states that group C comes from Instacart's never-touched postings, all already filter rejects in memory. So for an Instacart posting, the chance that the agent rejects it is higher than for the others. The kit doesn't say which Instacart postings came from which group.
- Claude Code built and scanned the kit, so it has seen the postings. It hasn't produced or reported any judgment on them.

## Kit 20 (2026-12-17, after the amendment in RULES.md; supersedes the 35-posting kit)

```bash
python -m heldout.kit build --c1 2026-12-17-heldout-c1 --c2 2026-12-17-heldout-c2
python -m heldout.kit check        # 0 of 20 labeled, 20 blank
```

- Drawn by rule only from the same committed captures, with no new request: seed 20261217, sizes 10/6/4, no top-ups. Shortfall: 0.
- Output: `heldout/kit-20/` holds `KIT.md`, a blank `answers.csv` (kit_id, label, note), `SEAL.json` and `HOW-TO.md`.
- The sealed mapping, `heldout/sealed/mapping-20.json`, is git-ignored and not committed. Its sha256 is `9d2aa23acc865737680b7c59eab1af520d205dca3ad0f387f8a70716f921ada6`.
- Leak scan of KIT.md: 0 job ids, 0 email addresses, no board system names, no memory or verdict words, and no posting with an empty text.
- The 35-posting kit in `heldout/kit/` is superseded and will not be labeled.
- No filter, evaluation or model call has run on any captured posting.
