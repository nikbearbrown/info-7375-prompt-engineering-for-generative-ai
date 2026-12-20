# Demo recording

## Executive summary
The submitted demo is "Waypoint - Inside the Loop" (3:43). It shows the real app on a live Claude-planned trip, then where the loop, the tool policy and the human gate live in the code, and ends on one limit. **The narration is a synthetic voice (Kokoro `am_onyx`) reading a script in the first person as me; it is not my own voice.** I chose to keep it on 2026-12-19. The film is assembled from screen captures of a live run plus code and record scenes; it is not one continuous screen recording.

## Submitted demo: "Inside the Loop"

- Link: https://drive.google.com/file/d/1guToIhKXQL8qFia5nyaoeEqtL6Y83vqK/view?usp=sharing (Google Drive, shared by link)
- Filename: `Waypoint - Inside the Loop - Smit Patel (1080p).mp4`
- SHA-256: `7ce42d0a7cd2601464ac9a8cad77a192b395806b010b9ad83453fe8e756ab03e`
- Length: 3:43 (223.6 s), 1920x1080, 13,227,506 bytes
- Kept out of GitHub: `youtube/` is in `.gitignore`. The build record (`BUILD-LOG.md`, `SHOTLIST.md`, `beat_sheet.json`) sits next to the MP4 locally.

### What is real, what is assembled, what is synthetic
- **Real:** the trip pages were captured from a live run with the Claude planner on (a separate backend on :8011 and frontend on :3011, started from this repo). The code shown is this repo's code. The decision record at 2:22 is my own approval of gate `03e5dd3b8736` on 2026-12-18 (see [packet/evidence.md](packet/evidence.md#my-gate-decision--december-18-2026)).
- **Not decided in the film:** the gate opened during the capture run was left undecided; no name was typed. The decision shown is the Dec 18 record from another trip.
- **Assembled:** scenes were rendered with the brutalist.art `ai-explainer` pipeline (Remotion) from the captures, with boxes and callouts added.
- **Synthetic:** the voice. The script was written with Claude from my outline; the voice reads it in the first person.

### Where to look
| Time | What it shows |
|---|---|
| 0:18 | The real trip page: Claude planner on, known cost, a plan not a booking |
| 0:33 | The app running: transport, hotel, day schedule with hours, budget |
| 1:09 | The loop: observe, decide, act, record, stop; the step budget |
| 1:26 | Loop code: `claude_agent.py` `_loop`, `max_steps=10`, stop conditions |
| 1:44 | Tools and permissions: `policy.py` `ALLOWED_TOOLS`, `authorize`; a `book_hotel` call refused |
| 2:03 | The human gate in the browser: only day 2 changes, cost before and after, SHA-256, name field |
| 2:22 | My Dec 18 decision record: the seen hash matches the proposal hash |
| 2:38 | Gate code: `gate.py` `digest` and `decide` |
| 2:54 | `trips.py`: a failing edit never reaches the gate; checks run again at approval |
| 3:11 | One limit: the hash proves the browser had the proposal, not that a person read it |

## Frontend walkthrough (companion video)

- Link: https://drive.google.com/file/d/1_OyVcCUXrZLAvzpwYVGAsji82WRVpmSE/view?usp=sharing (Google Drive, shared by link)
- Filename: `Screen Recording 2026-12-18 at 9.11.13 AM.mov` (macOS screen recording, kept locally, not in GitHub)
- SHA-256: `d1034273ffc9ecfe50763d03c2eeabb595b239ac992b1fcd01cbb5b8da23e84f`
- Length: 0:45, 3020x1530, **no audio** (no narration)
- Recorded: 2026-12-18 at 9:11 am CST, about a minute after my approval of gate `03e5dd3b8736` at 9:10:02 am CST.

What it shows: the Los Angeles trip page (Jan 17–20, $554 known of $2,500) scrolled top to bottom after the approval. The "Change approved by Smit" notice is on screen, and the Decisions panel lists "approved · Day 2 'make day 2 more relaxed' · Smit · 2026-12-18 15:10". Day 2 still opens with Barnsdall Art Park. It does not show the drawer or the approval click itself; those happened just before the recording started. The decision is recorded in [packet/evidence.md](packet/evidence.md#my-gate-decision--december-18-2026).

## Earlier film (November pitch, not the submitted demo)

- Filename: `Waypoint - Smit Patel - Final Project Film (1080p).mp4` (4:03, local only, synthetic voice)
- SHA-256: `afb44ccbd6c727c5a6dce47996a085c2054a70f0adae57533fadfb25592a9570`

## Links (each is a claim — open the target and confirm)
- README.md — "Where the agentic parts live" (what the recording points at)
- packet/evidence.md — my Dec 18 gate decision, shown at 2:22
- backend/waypoint/claude_agent.py — the loop
- backend/waypoint/policy.py — the tool policy
- frontend/app/components/GatePanel.tsx — the human gate
