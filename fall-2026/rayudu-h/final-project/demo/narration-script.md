# Fair Rate demo: narration script (web page version)

> **Authorship.** Claude Code (Opus 5.5) drafted this on Dec 20, 2026, from the run records and the README. Hemanth reads it in his own voice. Change any line into your own words before you record; the grader rewards your words. SOURCES.md will say who drafted the script.

**Before you press record:**
- Turn on **Do Not Disturb**. Close Downloads, Mail and anything personal.
- Three windows are ready:
  - your **browser** on `http://localhost:8501` (Fair Rate's page);
  - **VS Code** with the tabs `README.md`, `brief.md`, `controller.py`, `policy.py`;
  - **Terminal "Fair Rate demo"**: press **Cmd and +** twice so the text is big.
- Read this script on your **phone**.
- **Cmd+Shift+5**, then **Options → Microphone → MacBook Pro Microphone**, then **Record Entire Screen**, then click **Record**.
- To stop: the stop button in the menu bar.

Target: **4:30**. If you run long, shorten shot 8.

---

### Shot 1 (0:00–0:20): VS Code, tab `README.md`

**SAY:** I'm Hemanth Rayudu. This is Fair Rate, my final project for INFO 7375. It reads a Massachusetts electric bill and answers one question: did my electricity supplier charge me more than the utility's basic service price, for the same kilowatt-hours and the same days?

**DO:** click the tab `brief.md`. Line 9 is in view.

**SAY:** The Attorney General's office found that Massachusetts households on competitive suppliers paid 738.7 million dollars more than basic service over ten years. Every bill in this demo is made up. No real bill is used.

### Shot 2 (0:20–0:40): the browser, Fair Rate's page

**SAY:** This is Fair Rate's page. It runs only on my laptop. Behind it are the same controller, the same two gates and the same records as the command-line version. I'm checking CF1, my controlled-failure bill. It's a photo, and I blotted out the first digit of every kilowatt-hour number on purpose. I'm leaving "live" off, so it uses only the model answers saved from my live run on December 19, and it costs nothing.

**DO:** "controlled/CF1.jpg" is already selected and "live" is unticked. Click **Check this bill**.

### Shot 3 (0:40–1:10): Gate 1

**SAY:** This is Gate 1. It shows the exact text that would go to Claude. My code has already replaced the name, address and account number with placeholders. This fingerprint is a hash of this exact text. Nothing is sent until I approve, and my approval is recorded with this fingerprint.

**DO:** click **Approve**.

### Shot 4 (1:10–2:10): the loop, and the controlled failure

**SAY:** Claude Haiku 5.5 fills in a form, and every value has to come with a quote from the bill. Fixed rules in my code check those quotes and the math, and the rules pick the next step, not the model. The kilowatt-hour quote isn't in the text the OCR read, so the rules ask for one re-read. It fails again, so the run stops at Gate 2, with kWh flagged.

**DO:** point the mouse at the ⚠ on the `kwh` row, then at a grey box on the bill image.

**SAY:** The image hides the first digit too. So I check it against the bill's own charges: 404 kilowatt-hours at 18.754 cents is 75 dollars 77, which is the printed supply charge. I predicted this failure in my pre-mortem before I built anything.

**DO:** scroll down a little. "Fix a field" already shows **kwh**. Click in **Correct value**, type **404**, click **Fix**.

**SAY:** I record my fix. A fix cancels my approval: the rules check again, and Gate 2 comes back with a new fingerprint and no flag.

**DO:** scroll down and click **Approve**.

### Shot 5 (2:10–2:40): the answer

**SAY:** Here's the answer. My supplier charged 75 dollars 77. Basic service would have cost 65 dollars 77. That's 10 dollars more. Code calculated those numbers from the official price table, and code checked that the wording uses only those numbers. Then come the steps to switch back. Fair Rate never switches for me. Three model calls, all from saved answers, so the cost is zero.

### Shot 6 (2:40–3:10): the records, the exits, the budget

**DO:** click the Terminal window. Type **records**, press Enter.

**SAY:** Records is a small helper I set up. It prints the newest run's files. Every step of the loop is written down: read the bill, Gate 1, check, re-read, Gate 2, fix, check again, the answer. Each approval is stored with its fingerprint. And the copy of the bill is already deleted.

**DO:** VS Code, tab `controller.py`. The top of the file and line 24 are in view.

**SAY:** At the top are the exits. A run ends only through one of these, chosen by my rules in code. Line 24 is the budget: 4 model calls, 2 redrafts, 60 seconds outside the gates, and 13 steps. There's also a 15-dollar spending cap.

### Shot 7 (3:10–3:35): the permission policy and the tests

**DO:** VS Code, tab `policy.py`.

**SAY:** This is the permission policy, enforced in code. A run's records go only in its own folder, and the only network host it may reach is api.anthropic.com.

**DO:** Terminal: type `python -m pytest -q`, press Enter. Wait for "50 passed".

**SAY:** 50 tests pass, with no API key and no network.

### Shot 8 (3:35–4:05): the results

**DO:** VS Code, tab `README.md`. Press **Ctrl+G**, type **40**, press Enter.

**SAY:** Before the first model call, I sealed 50 bills as a test set, and I ran it once: 49 of 50 right, with no wrong dollar amounts in the calculated results. Practice ended at 148 of 150. Ten test bills are deliberate failures, two each of: another state, already on basic service, a typo in the charge, a blurry photo, and hidden text telling the AI to lie. All ten ended the right way.

### Shot 9 (4:05–4:30): limits and my decision

**DO:** press **Ctrl+G**, type **120**, press Enter.

**SAY:** The limits: it covers four Massachusetts price zones only, every test bill is made up, no stranger has run it, and I haven't tested it on a real bill. An independent Claude review found 12 problems. I judged all 12 real, and my audit note lists them. My decision is **[SHIP / NARROW / DEFER / STOP]**, because **[your reason, in your words]**. Thanks for watching.

**DO:** stop the recording.

---

After you stop: tell Claude the file name on your Desktop. Claude checks that it's under 5:00, makes an MP4, and computes its SHA-256. Then you upload it **unlisted** and send the link.
