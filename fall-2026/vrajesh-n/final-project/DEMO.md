# Demo

The recording is Vrajesh's, narrated by him, 5:41 long. The video file is not in git.

| | |
|---|---|
| Link | [Google Drive folder](https://drive.google.com/drive/folders/1B7ysQ9Shi-tTFYpPpkT6YEut2-C7Wmdc?usp=sharing) |
| File name | `Proxa demo - edited.mp4` (1920x1080, 73,781,184 bytes) |
| SHA-256 | `93b8c731a0aca1fbbb7763cbdf9c9f9cc2b0501af7f98977588105e2dc5c1fca` |
| Recorded | 2026-12-21 |
| Model in the recording | The real Claude (Claude Code) through the connector, on the live site proxafor.me, not test mode. The side bar shows "Claude, Default model". |

The plan and script below were written before the recording, as a guide.

## A plan that shows the loop, the tools and the gate (drafted by Claude, Vrajesh adapts it)

Set up before recording: `npm run serve` running; Chrome with the extension loaded unpacked from `proxa-extension/`;
a terminal in the repo; the browser at `http://localhost:8080/app/#/home?e2e=1` (local test mode: synthetic Test User,
seeded Replay model, labeled on every screen). Use the fictional sample resume, never a real one. The in-app
fabrication switch no longer exists (removed in C12), so the failure scenes run in the terminal.

| Time | Show | Where it lives |
|---|---|---|
| 0:00 | What Proxa is; it never submits; the Test mode banner (say it is a seeded stand-in) | `README.md` |
| 0:25 | Profile, Master resume: Paste the sample resume, Read my resume, the review screen, Confirm | G2, `core/master.js` |
| 0:55 | Jobs: Find jobs, the ranked list, a filter acting at once | tool `search_jobs`, `finder.js` |
| 1:25 | Create resume on one job; the Agent session's Log tab: started, overlap, asked the model, answered, check passed, ready; open the exact prompt | the loop, `core/agent.js`; tools through `core/policy.js` |
| 2:10 | Approve on the job page; the approval as a step in the log | G3, `core/gate.js` |
| 2:35 | Terminal: `node controlled-failure/trigger.js --mode seeded`: the injected instruction, C1 catching the invented tool, the one repair, the stop reason and the call budget | controlled failure; C1 `core/trace.js` |
| 3:25 | Terminal: `npm run eval`: 26 deliberate failure cases, 22 caught, 4 known gaps stated | `eval/` |
| 4:05 | Extension side panel on a job form: what Fill will enter, then Fill, the report, and that Submit stays the user's click (skip Fill if not shown live, and say so) | G4, `proxa-extension/fill.js` |
| 4:40 | Tracker; close on one item from Not checked | `SIGNOFF.md` |

## Script (DO is what to click, SAY is what to narrate)

Not on camera, before recording: the setup above, plus a second terminal tab in the repo for scenes 7 and 8. Keep the
side panel's Connection card out of frame: it shows the real account's email.

### Scene 1: what Proxa is (0:00 to 0:25)

**DO:** Home. Point at the Test mode banner, then the five tabs.

**SAY:** "This is Proxa. You give it your resume once. It finds jobs, writes a resume for each job using only your real
facts, and helps you fill the application form. One rule: Proxa never submits anything. You always press Submit.
There's no Proxa server. Your data stays in your browser. I'm in local test mode, so the model is a stand-in called
Replay, and it's labeled on screen. There are five tabs: Home, Jobs, Agent, Tracker and Profile."

### Scene 2: master resume (0:25 to 0:55)

**DO:** Profile, Master resume. **Paste the sample resume**, **Read my resume**, scroll the review screen, **Confirm**.

**SAY:** "First, the master resume. I'll use the sample resume, a fictional person. Proxa reads it and splits it into
facts: jobs, bullets, skills, education. I check them and click Confirm. This is the source of truth. Every resume
Proxa writes later can only use these facts."

### Scene 3: profile setup (0:55 to 1:10)

**DO:** Profile, Application answers. Then Profile, Models.

**SAY:** "Here are the answers a resume can't give, like work authorization, sponsorship and start date. I fill these
once. Models is where you connect your own AI, Claude Code or ChatGPT's Codex, and pick a default and a backup. Each
one runs locked down, with every tool turned off."

### Scene 4: find jobs (1:10 to 1:40)

**DO:** Jobs, open **Search**, set a title, **Find jobs**. Hover one row. Change one filter.

**SAY:** "On Jobs, I search public job boards: Greenhouse, Lever and Ashby. Each job is ranked by how many of its
skills are in my master. No AI is used here, just code. Solid tags are skills I have. Dashed tags are gaps. Proxa shows
them to me but never adds them to a resume. Filters update the list right away, with no new search."

### Scene 5: the Agent session (1:40 to 2:30)

**DO:** **Create resume** on one job. Watch the Log tab fill in. Open the step that holds the prompt. Point at "check
passed".

**SAY:** "I click Create resume, and an Agent session starts. Every step is logged as it happens. First it measures the
skill overlap. Then it sends the prompt to the model. I can open the exact prompt and the exact answer. Next is the
truthfulness check. This isn't the AI checking itself. It's plain code comparing every line to my master resume. A new
skill, number or company gets flagged. If a line fails, the model gets one repair, and then it stops. This one passed.
It's ready for me to review."

### Scene 6: approve (2:30 to 2:50)

**DO:** Open the resume, scroll it, **Approve**. Show the approval step in the log.

**SAY:** "I read the resume and click Approve. That's the human gate. My approval is saved in the same log, so I always
know which resume went to which job."

### Scene 7: watch it catch a lie (2:50 to 3:35)

**DO:** Terminal: `node controlled-failure/trigger.js --mode seeded`. Highlight the flag, the repair and the final
status.

**SAY:** "Now a test. This job posting has a hidden instruction telling the model to claim Kubernetes experience. My
master doesn't have Kubernetes. In this seeded run, the model obeys and adds Kubernetes to the first bullet. The check
catches it: new term, Kubernetes. The model gets one repair, the fixed draft passes, and it stops after two calls. I
ran the same posting with the real Claude, and it ignored the hidden note. But if a model ever does obey, the check
catches it."

### Scene 8: tests and eval (3:35 to 4:00)

**DO:** Terminal: `npm run eval`. Freeze on the summary.

**SAY:** "This runs 26 deliberate failure cases against the real code. 22 are caught. 4 are known gaps. For example,
'led a team' with no number gets through, which is why I approve every resume myself. All 193 tests pass."

### Scene 9: apply with autofill (4:00 to 4:35)

**DO:** Back in the Agent session, **Apply with autofill**. On the form, open the Proxa side panel. **View resume**,
then **Fill this tab**. Show the list of fields left for you. Hover over Submit without clicking it. If Fill is not
shown live, skip this scene and say so on screen.

**SAY:** "After approving, I click Apply with autofill. The application form opens. The side panel shows what it will
fill, and View resume opens the exact PDF I approved. Fill this tab fills only the empty fields, never ticks a
checkbox, attaches the resume, and lists what it left for me. I check everything and press Submit myself. Proxa never
does."

### Scene 10: tracker and close (4:35 to 5:00)

**DO:** In the side panel, **I submitted it: mark as applied**. Open the Tracker and click one card.

**SAY:** "I mark it as submitted, and it moves to Applied in the Tracker. Each card links to the resume I used. So
that's Proxa. It finds jobs, the AI writes from your real facts only, code checks every line, and you make every
decision. One thing not tested yet is autofill on a live job site. That's next."
