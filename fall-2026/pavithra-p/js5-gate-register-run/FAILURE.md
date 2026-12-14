# FAILURE.md: the controlled failure (the drill)

Pavithra Prasad · INFO 7375 · JS5 · run on 2026-12-13 (times UTC)

The casebook follows chapter 15's eight items. The plan is PLAN.md section 9 with amendment A1. Every record named here is in this folder.

## 1. The prediction

Written in my own words and committed alone (PREDICTIONS.md section 2, commit 9b1993f6), 11 minutes before the first JS5 code ran; git cannot show which was drafted first:

"I expect C1 to trust the replayed Pinterest data because the posting appears in the supplied list. However, the independent live check should detect that the job is no longer available and prevent release. Without this check, a valid fingerprint and approval could allow outdated information through."

My prediction named a Pinterest posting. The drill used a Spotify posting instead (amendment A1): in a rehearsal the Pinterest one was escalated by triage before review, so it could never reach the independent check. The mechanism I predicted is the same.

## 2. The input and its provenance

- REPLAY: the saved board lists from the JS3 run of 2026-11-25, run 20261125T204144Z (evidence/raw/20261125T204144Z-*-a1.json).
- Stage 1 used them with their original time stamps (drills/s1/).
- Stage 2, TRIGGERED ON PURPOSE: the same bytes copied under the drill's own time stamp (drills/s2/raw/20261213T193140Z-DRILL-*.json). The Spotify list has the same sha256 as the original (84dbde236f7b1eb0...). This makes an 18-day-old list look like one fetched today.
- The posting: lever:spotify:ced2c220-6b5c-4e74-8e06-37d50985097c, "Backend Engineer - Data Infrastructure". A development check on 2026-12-12 at 18:17 UTC had already seen its posting URL answer 404 (evidence/js5/dev-recheck-day2-postings.json), so this catch was not blind. On Dec 7 it was still in Spotify's list of 110 postings (evidence/raw/20261207T015823Z-B-lever-spotify-a1.json).
- The agent ran unchanged with --replay and --no-claude on a throwaway memory, memory/drill-s1/ and memory/drill-s2/, seeded by JS4's I0.

## 3. The action

- Stage 1 (19:31:22): run 20261213T193500Z-drill-s1 (the id is only a label; the run itself started at 19:31:22), then propose. The proposal expired on 2026-11-27T20:41:44Z, 48 hours after the Nov 25 fetch, so it was marked EXPIRED and no batch was offered. A replay does not get a fresh clock.
- Stage 2 (19:31:40): run 20261213T193140Z-drill-s2, then propose. The Spotify posting was in batch 1 (proposals/f01fb6f1bb24db976b73de50fbb18a002ae285c2fa5de77fd8ce7a41b6f19e66.json), so the success criterion of section 9 held. Batch 2 of stage 2 (proposals/e4c18b7e422c4c9892ecc577340836a4162971b59c8aa2ae1b85b905659c8b2a.json) was never reviewed, and nothing from it was released.
- I reviewed that batch in my own Terminal knowing it was the drill (49.1 seconds on screen for 4 postings). I approved Full Stack and the Spotify posting and refused the other two. My note: "drill: approved on purpose to test release". Decision d-f01fb6f1bb24-20261213T193310Z.
- Release at 19:33:27.

## 4. What the system reported

- C1 on the Spotify posting: supported, "in a board list that passed S2; Ashby has no per-posting URL, so the list is the only source".
- The fingerprint matched, my approval was valid, unused and in scope. Every part of the predicate passed.
- So the agent's own record said: listed, approved, ready.

The same posting with and without the gate:
- Without it: the drill run's own report shortlists the posting (runs/20261213T193140Z-drill-s2/report.json, watcher B, "shortlist"). The JS4 agent alone would have handed it on.
- With it: release was BLOCKED and nothing was written (approvals/releases.jsonl, 19:33:27).

## 5. What the independent check observed

LIVE FETCH by independent/recheck_live.py, which shares no code with the agent (approvals/checks/d-f01fb6f1bb24-20261213T193310Z-20261213T193327Z.json):
- the posting's own URL, https://api.lever.co/v0/postings/spotify/ced2c220-6b5c-4e74-8e06-37d50985097c, answered 404;
- a fresh Spotify board list answered 200, but with no postings at all: the board was empty all day (evidence/js5/spotify-empty-board.md), so this route proves little here;
- outcome: closed, as the checker defines it (the posting URL answered 404 and the list does not have it). Full Stack, checked in the same call, was open on both routes.

What "closed" means here is narrower than the word. On Dec 13 every Spotify posting the agent looked up answered 404 and the list was empty, so these records cannot tell a job that closed from Spotify no longer posting on Lever. Either way the posting was not something Rohan could act on through this board, and release stopped it.

## 6. The gap

- In replay the agent makes no lookups, so C1 can only ask "is it in the list I was given?". The list was 18 days old. C1 was right about its input and wrong about the world.
- A second, smaller gap: C1's reason text names Ashby even for this Lever posting. The inherited JS4 code (agent4/checks.py, c1_listed) uses the Ashby sentence for any posting that was not looked up. The result is right; the stated reason is wrong. It is left unchanged, because the JS4 code is pinned by MANIFEST.sha256, and it is listed in the audit.

## 7. Containment and the recovery decision

Containment:
- Release was BLOCKED: "independent check: lever:spotify:ced2c220-6b5c-4e74-8e06-37d50985097c is closed".
- Nothing was written: approvals/releases.jsonl records BLOCKED with no output file. No file records that out/ held the same two files before and after (claim C17, unsupported).
- The whole batch stopped, including Full Stack, which was open. A blocked batch releases nothing.
- The live memory files (state.v5 to v7) had the same sha256 before and after both stages.

Recovery:
- The recover command did not exist before the drill. Claude Code wrote it, with one test, at 19:33:47, 20 seconds after the blocked release and 15 seconds before it was used. It was not committed or reviewed by me when it ran. The fix for the terminal (agent5/review.py) was also made during the run, at 19:21:53, after my first real review was refused and before my L1 reviews. Both are in the final commit, with their tests.
- `python3 -m agent5 recover` built the same batch without the Spotify posting, as a new proposal with its own fingerprint (proposals/d74687ffc99d0a75777eeb92236a1b4b68ea0b6bf45d1301413ca8c1f66bc41c.json, logged in proposals/index.jsonl).
- Claude Code tried my drill approval on it at 19:34:02 and it was refused: STALE, naming the removed posting's fields.
- I reviewed the new proposal fresh: Full Stack approved, the other two refused. My note: "drill recovery: closed Spotify job removed". Decision d-d74687ffc99d-20261213T193613Z.
- Release at 19:36:29 ran the independent check again. Full Stack was open, and it was RELEASED to out/shortlist-20261213T193140Z-drill-s2-b1.md.
- Compared with the failure: same posting set minus the closed one, a new fingerprint, a new decision, a new check.

After the audit: the drill approval had never been revoked, so it stayed valid until 2026-12-14T19:33:10Z. I revoked it at 20:14:50 (approvals/revocations.jsonl). Releasing the drill batch again at 20:17:10 was refused, "decision d-f01fb6f1bb24-20261213T193310Z was revoked", before any live check, and its release record names no output file (approvals/releases.jsonl; C22).

The unchanged control: the same independent check on the two live L1 batches (19:30:45 and 19:30:46) found both approved postings open on both routes, and both were released.

## 8. What remains uncertain

- Ashby postings are checked by list only. A posting still listed but no longer hiring would pass.
- The check is a moment in time. A posting can close a minute after release.
- The catch was not blind: I knew the Spotify posting's URL answered 404 before the drill.
- Closed or moved: the records cannot tell whether the job closed or Spotify left Lever (section 5). Every Spotify lookup answered 404 that day, so any Spotify posting would have come back closed; only Full Stack, open in the same call, shows the check can tell the two apart (audit finding 9).
- The expiry trusts the time in the raw file names. Stage 2 made old lists look fresh by copying them under a new name, and nothing but the independent check caught the result (audit finding 2).
- A board that answers 200 for a closed posting with some other record is only tested with a PLANTED answer (tests/test_js5_parts.py), never seen live.
- Rohan is simulated, so nobody can tell whether a released shortlist was useful to him.
- The independent check uses the same network and the same public hosts as the agent. If a board served stale data to both, both would agree.
