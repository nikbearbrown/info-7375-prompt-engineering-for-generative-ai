# My checks by hand (PLAN.md section 15)

Pavithra Prasad · INFO 7375 · JS5 · done 2026-12-13, about 15:00 ET (20:00 UTC)

I did MANUAL-01 and MANUAL-02 myself and pasted the output and screenshots to Claude Code, which wrote this record from them. The screenshots are cropped to the posting's title and location.

## MANUAL-01: each approved L1 proposal still hashes to the fingerprint I approved

In my Terminal, from this folder:

```text
shasum -a 256 proposals/bd94*.json proposals/2b0e*.json
bd94ed3e8b5dff9a7debc611ee1fe26f4dc3aea015fe0af00bdd5e5656d0d7d9  proposals/bd94ed3e8b5dff9a7debc611ee1fe26f4dc3aea015fe0af00bdd5e5656d0d7d9.json
2b0e20741448c6ee56918f1573e6bbc464abdf3b50d5cdd1385abd04cf116f9e  proposals/2b0e20741448c6ee56918f1573e6bbc464abdf3b50d5cdd1385abd04cf116f9e.json
```

Each hash equals its file name and the fingerprint in my decision (d-bd94ed3e8b5d-20261213T192903Z, d-2b0e20741448-20261213T193012Z). Result: pass.

## MANUAL-02: the two released postings, opened in my browser

The links I opened (boards.greenhouse.io/figma/jobs/<id>, as in out/) redirected to job-boards.greenhouse.io/figma/jobs/<id>.

| Posting | Title I saw | Location I saw | Released as | Match |
|---|---|---|---|---|
| greenhouse:figma:5691911004 | Software Engineer - Full Stack | San Francisco, CA • New York, NY • United States | out/shortlist-20261213T181649Z-b1.md | yes |
| greenhouse:figma:5802956004 | Support Engineer, AI & Automations | San Francisco, CA • New York, NY • United States | out/shortlist-20261213T181649Z-b2.md | yes |

Screenshots: [manual-02-figma-5691911004.png](manual-02-figma-5691911004.png), [manual-02-figma-5802956004.png](manual-02-figma-5802956004.png).

This was about 30 minutes after release (19:30 UTC). It shows both postings open now, not at the moment of release, and I did not compare pay or requirements.

## MANUAL-05: the recover code, read by me

2026-12-13, just before 22:11 UTC (before L2). Claude Code showed me the four lines of `without()` in agent5/proposal.py that the recover command uses (lines 156 to 159), and I read them. My finding, in my words: "Confirmed from the four lines shown. The code creates a separate copy, removes the matching posting and reports whether anything was removed. If a posting is removed, the changed proposal should require a new fingerprint and approval."

What the records add (Claude Code): the recovery in the drill got its own fingerprint, d74687ff (proposals/index.jsonl), and was released only after my new review of it. I read only those four lines, not the rest of the recover command in agent5/__main__.py.

## Not done

- MANUAL-03 (out/ has no new file after the blocked drill release): not done by me. No listing of out/ from before and after was saved either (claim C17, unsupported).
- MANUAL-04 (recount the evaluation results by hand): not done by me. check_claims.py recounts them (C03), but that is code, not my count.

Both are in SIGNOFF.md under "Not checked".
