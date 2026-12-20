# The demo: a narrated script of five minutes or less

*Drafted by Claude Code on 2026-12-19. **Rehearsed the same day in a real browser:** [verification/scripts/demo_rehearsal.py](verification/scripts/demo_rehearsal.py) runs this file's three bash blocks exactly as written, in a fresh copy, while headless Chrome 159 opens the pages and submits the card forms. All 18 expected results were seen ([saved output](verification/results/20261219T095805Z-demo-rehearsal.txt); again on the pushed commit `a0ceb5c2`, [saved](verification/results/20261219T193905Z-demo-rehearsal-a0ceb5c2.txt); and after this script was retimed to 4:30 and given its recovery step, 20 of 20, [saved](verification/results/20261219T194505Z-demo-rehearsal-with-recovery.txt)); its approval was a rehearsal in the scratch copy, and the copy was deleted. Card hashes differ from run to run, because a card records when its posting was observed. **The narration is a draft: I say it in my own words.** The recording is mine, and it is not made yet.*

The brief asks for a recording of at most five minutes that shows the system running, and where its loop, its tools and its human gate are. The beats below add up to 4:30, which leaves half a minute under the limit.

## Before recording

**Run it in a fresh copy, not in my working folder.** A demo run writes a new run, cards, decisions and lines in the gate log under `simulated/`. In my working folder, that would change the committed records of the controlled failure. From the repository's root folder:

```bash
mkdir /tmp/fp-demo
git archive --format=tar HEAD:fall-2026/yash-s/final-project | tar -x -C /tmp/fp-demo
cd /tmp/fp-demo
```

Open beforehand, at a large font size:

- a terminal in `/tmp/fp-demo`;
- a browser window, empty;
- an editor with [agent.py](agent.py) (the docstring at the top and `observe` near line 143), [policy.py](policy.py) (lines 30–46), [gate.py](gate.py) (`_conditions` near line 223, if there is time) and [packet/pre-mortem.md](packet/pre-mortem.md) (the Results section).

Check that nothing else uses port 8765.

## The beats

| Time | What is on screen | What I do |
|---|---|---|
| 0:00–0:15 | The README's title | Introduce the project |
| 0:15–0:55 | Terminal, then `agent.py` | Run the agent; show the loop |
| 0:55–1:20 | `policy.py`, `agent.py` `observe` | Show the tools and their limits |
| 1:20–2:15 | Browser: dashboard, proposal, card, shortlist | Approve one card at the gate |
| 2:15–3:10 | Terminal and browser | Change one byte; the gate refuses; restore; my recovery decision |
| 3:10–3:30 | `packet/pre-mortem.md`, Results | The real controlled failure: the independent check and my recovery |
| 3:30–4:05 | Terminal | The held-out results, re-read |
| 4:05–4:30 | The README's Known limitations | What it does not show; what is mine |

### 0:00–0:15 — What it is

*Say:* "I'm Yash Saraf. This is a job-search agent for a fictional person, Priya Nair. It reads Anthropic's and OpenAI's public job boards and proposes postings for her shortlist, but it never adds anything itself: I decide at a gate, bound to the exact card I saw. This recording is offline and SIMULATED, and the agent calls no model."

### 0:15–0:55 — The loop

*Do:* `python3 -B agent.py --offline --run-id demo-1`

*Expect:* `FINISHED  run demo-1  requests 2 of 14`, then the counts: 76 evaluated, 36 proposed (10 in batch 1, 26 deferred), 39 skipped, 1 escalated, and "Nothing was approved."

*Then show* the docstring of `agent.py`: the numbered steps preflight, observe, decide, propose, compare and record, and the exits.

*Say:* "This is the loop. It checks the pause before every step, observes one listing per board, gives every posting an outcome (propose, skip or escalate), writes a proposal, compares it with my shortlist and records a timeline. It stops when every board is observed, or earlier on a pause, a failed board or its budget of 14 requests, and then it proposes nothing from partial data. It has no call to the gate's submit."

### 0:55–1:20 — The tools

*Show:* `policy.py`, the allowed hosts and `GET` only; then `observe` in `agent.py`, where the budget check and `policy.check_request` come before every request.

*Say:* "Its only outside tool is an HTTPS GET to two allow-listed hosts, redirects refused, checked in code before every request. Offline, it replays saved listings. It can't apply, message or log in. One honest gap: my contract's file limits are not enforced at run time."

### 1:20–2:15 — The human gate

*Do:* `python3 -B server.py --offline`, then open `http://127.0.0.1:8765/`.

1. The dashboard: point at the SIMULATED banner. Two proposals are listed; `prop-cf-1` is the controlled failure, kept as a record. Open `prop-demo-1`.
2. Open "Research Engineer, RL Engineering" (`anthropic:4952051008`, batch 1).
3. On the card, point at: the card hash; the full posting text ("never shortened"); the agent's outcome, reasons and evidence; the raw file's SHA-256.
4. Choose `approve`, write my own reason (at least 20 characters), type `Yash Saraf`, submit. The result: added to the SIMULATED shortlist.
5. Open Shortlist: the entry, with its card hash and my reason.

*Say:* "The card shows everything the agent used, including the full text, and its hash is the SHA-256 of exactly this content. I can approve, refuse, defer or ask for advice, always with my own reason, and my decision is bound to this hash. This is a SIMULATED decision in a scratch copy; no real decision has been made through the gate."

### 2:15–3:10 — The gate says no, and the recovery

*Do:* in the browser, open "Machine Learning Infrastructure Engineer, Safeguards Research" (`anthropic:5364804008`) and leave the page open. Note its hash. Leave the server running; in a second terminal tab in `/tmp/fp-demo`:

```bash
cp simulated/runs/demo-1/anthropic/raw-greenhouse-anthropic-attempt1-http200.json /tmp/fp-demo-raw.bak
sed -i '' 's/Machine Learning Infrastructure Engineer, Safeguards Research/Xachine Learning Infrastructure Engineer, Safeguards Research/' simulated/runs/demo-1/anthropic/raw-greenhouse-anthropic-attempt1-http200.json
cmp -l /tmp/fp-demo-raw.bak simulated/runs/demo-1/anthropic/raw-greenhouse-anthropic-attempt1-http200.json | wc -l
```

*Expect:* `1` (one byte changed).

*Do:* back on the open card, approve with a reason and submit.

*Expect:* "Result: refused. Reason code: card_changed. The card rebuilt from the files on disk now differs from the card shown."

*Do:* restore, then reload the card:

```bash
cp /tmp/fp-demo-raw.bak simulated/runs/demo-1/anthropic/raw-greenhouse-anthropic-attempt1-http200.json
```

*Expect:* the same hash as before the change.

*Do (the recovery):* on the reloaded card, choose `needs_advice`, write my own reason (for example, that the posting changed while I was reviewing it and I want to read it again before approving), type `Yash Saraf`, submit. Then open Shortlist.

*Expect:* "Result: recorded", stored as a decision file under `decisions/prop-demo-1/`; the shortlist still holds only the first entry.

*Say:* "One letter of the saved posting changed after I saw the card. The gate rebuilds the card from the files on disk instead of trusting my page, so my approval no longer counts, and nothing was added. After the restore the card has its old hash, and my recovery decision is to ask for advice, which adds nothing."

### 3:10–3:30 — The controlled failure, on the record

*Show:* `packet/pre-mortem.md`, the Results table, steps 6 and 7, and "My recovery decision".

*Say:* "This is the same failure as my controlled failure, which I predicted in writing first. There, an independent check that shares no code with the gate caught the change, exit 1, and the restore, exit 0. My reviewed recovery decision was needs_advice."

### 3:30–4:05 — The evaluation

*Do:* `python3 -B evaluation/evaluate.py --reread evaluation/results/heldout.json --print-only`

*Expect:* agreements 21 of 30; misses not measurable, because no case is labeled keep; wrong keeps 2 of 8 proposed; group S1 0 of 8.

*Say:* "I sealed 30 held-out labels before any tuning and ran this evaluation once. 21 of 30 agree, on an enriched sample, so this does not describe the boards. The agent proposed all 8 postings in the first group and I labeled none of them keep: it can't see seniority unless years are stated. Misses could not be measured, and 7 of my 10 held-out authorization wordings are still handled wrongly."

### 4:05–4:30 — The limits, and what is mine

*Show:* the README's Known limitations.

*Say:* "It has never run against the real boards, and the gate checks a typed name; it doesn't authenticate anyone. Claude Code wrote the code and most tests; the contract, my tests' expected values, the final labels, every decision and the sign-off are mine."

Ctrl-C stops the server.

## After recording

1. **Check the length is at most five minutes** (300 seconds), with either command:
   - `mdls -name kMDItemDurationSeconds FILE.mp4` (macOS; Finder must have indexed the file)
   - `ffprobe -v error -show_entries format=duration -of csv=p=0 FILE.mp4` (if ffmpeg is installed)
   - or open it in QuickTime Player and press Cmd-I.
2. **Compute its SHA-256:** `shasum -a 256 FILE.mp4`. Upload exactly this file; if I re-export or trim it, I compute the hash again.
3. **Upload it outside GitHub** (the repository ignores `*.mp4`): for example Google Drive or OneDrive with "anyone with the link can view", or YouTube as unlisted. Then open the link in a private browser window, signed out, to check that a grader can play it.
4. **Put the filename, the SHA-256, the length and the link in the README**, in the section "The demo recording", replacing the four placeholders there. Commit that README change before building the zip, so the zip and GitHub agree.
5. **In the Canvas submission comment:** the recording link, its filename and SHA-256, the GitHub folder link and the final commit hash.
6. **Remove the copy:** `rm -rf /tmp/fp-demo` and `rm /tmp/fp-demo-raw.bak`.

## What the demo does not show

- A live run: it has never run against the boards.
- A real gate decision: the approval in the demo is SIMULATED, in a scratch copy.
- The independent check of the controlled failure (`independent_check.py`) running: the demo shows its saved results in [packet/pre-mortem.md](packet/pre-mortem.md); the saved runs are in [packet/evidence.md](packet/evidence.md).
