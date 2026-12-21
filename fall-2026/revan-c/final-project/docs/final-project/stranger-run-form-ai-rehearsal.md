# Reminx: tester form

> **AI rehearsal, not a stranger run.** Claude (an AI agent) filled in this copy on 2026-12-20 to test the form and the instructions before a real person uses them. All results are real outputs from a fresh clone of commit `c73d2d3`. Step 8 (website) was not done: the agent could not control a browser. Do not report this file as the stranger run.

Thank you for testing Reminx. This takes about 45–60 minutes.

Do all the steps alone, and fill in this file as you go. Write your answers after each `→`.
Short answers are fine. Paste error messages exactly. When you finish, send this file back to the owner.

## What Reminx is

Reminx is a student project for a course on AI agents. It compares the cost of sending money from the
United States to 10 countries (Mexico, India, the Philippines, Brazil, Turkey, Guatemala, the Dominican
Republic, Argentina, Nigeria and Indonesia). It does **not** send money.

It has two parts that you will test:

- **The agent on your computer.** You run its tests, a demo of a price alert that a person must approve,
  and a test that shows how the agent catches a number it made up. This part uses no AI service and costs nothing.
- **The website.** You ask the AI agent questions in a chat. Before each question goes to the AI, a
  **Review request** screen asks you to approve it.

## What this test is for

You test whether **the project's instructions work** for a person who did not build it. If something is
unclear or fails, that is a useful result. It is not your fault. Please report it honestly. Do not fix
the problem silently.

## Rules

- Do every step alone. Use this form and the project README.
- If you get stuck, first write down **where** and **why**. Then you may search the web or ask the owner.
  Write down what you searched or asked, and what helped.
- Steps 1–6 need **no account, no API key and no payment**. Never type a password or a key anywhere.
- On the website, type only made-up questions. Do not type your name, address, bank details or other personal details.
- Do not try to break or overload the website. Ask at most 8 questions. The owner pays for each one.
- You can stop at any time. Write down where you stopped and why.

## What you need

- A computer with **macOS or Linux** and a terminal. Windows is not tested.
- Internet access. The first setup downloads about 160 MB.
- About 300 MB of free disk space.
- `git` (step 1 shows how to check).
- `uv`, a Python tool (step 2 shows how to install it). You do **not** need to install Python yourself: uv downloads Python 3.12.

## Links

- Project: **https://github.com/revan1010/reminx**
- Website: **https://web-production-d45a6eaa.up.railway.app**
- Commit to test (the owner fills this in before sending): `__________` (blank; the rehearsal used `c73d2d3`)

---

## Part A. About you

- Name, or a role if you prefer not to be named → Claude (Opus 5.5), an AI agent. This is a rehearsal by an AI, NOT a run by a human stranger.
- May the owner use your name in the project? (yes / no) → No. Do not report this file as the stranger run. Use it only to find problems before a real person tests.
- Did you help build Reminx in any way, or see its code before? (yes / no; if yes, how) → Partly. I did not help build Reminx and I did not read its code. But I ran inside the owner's Claude session on the owner's computer, so I could see the commit messages and the file list. I read only this form, the README and `git log`.
- Date → 2026-12-20
- Start time → 14:57 (US Eastern)
- Computer, OS and version (for example "MacBook Air M2, macOS 26.3" or "Ubuntu 26.04") → Apple M5, macOS 26.3 (25D2125)
- How much do you use a terminal? (never / sometimes / every day) → Every day (I am an AI agent that uses a terminal for all work). A real stranger will be slower.

---

## Part B. Steps

For each step: do the actions, compare with **What you should see**, and fill in the fields.
If what you see is different, that is important: write down exactly what you saw.

### Step 1. Check your tools

Open a terminal. Type each command and press Enter:

```bash
git --version
uv --version
python3 --version
```

What you should see: a version number for each one. It is normal if `uv` or `python3` says "command not found".

- git version (or "not found") → git version 2.50.1 (Apple Git-155)
- uv version (or "not found") → uv 0.13.17 (Homebrew 2026-12-16 aarch64-apple-darwin)
- python3 version (or "not found") → Python 3.9.6

If git is not found: on macOS, type `xcode-select --install` and follow the window. On Ubuntu or Debian,
type `sudo apt install git`. Then type `git --version` again.

- Did I have to install git? How long did it take? → No. git was already installed.

### Step 2. Install uv (skip if step 1 showed a uv version)

The project README links to the uv website. Use the official install command from the uv website:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

On macOS with Homebrew, `brew install uv` also works. **Close the terminal and open a new one**, then type:

```bash
uv --version
```

What you should see: `uv` and a version number.

- Did I install uv? Which command did I use? → No. uv was already installed (from Homebrew).
- Problems → None. Note: step 2 was not tested, because uv was already on this computer.

### Step 3. Get the code

In the terminal, go to a folder where you keep projects (for example your home folder). Then type:

```bash
git clone https://github.com/revan1010/reminx.git
cd reminx
```

If the owner wrote a commit above, also type (replace the blank with that commit):

```bash
git checkout __________
```

Then show the commit that you have:

```bash
git log --oneline -1
```

What you should see: a short code and a message. The code should match the commit above.

- The line that `git log --oneline -1` showed → c73d2d3 Pin agent Python to 3.12 and add the stranger-run tester form
- Problems → None. I cloned into a new empty folder. The owner did not fill in the commit blank, so I used c73d2d3 (the newest commit on GitHub main). The owner must fill in the blank before sending the form.

### Step 4. Read the README

Open `README.md` (in the `reminx` folder, or on the GitHub page). Read **only** the top section,
"Run the final project offline". Spend at most 5 minutes.

- In my own words, what does the README tell me to do? → Go into `agent`, install the packages with `uv sync --locked`, run the tests, run the price-alert demo and type approve, refuse or defer. Then run the failure test two times: without and with the recovery.
- What was unclear in the README? → (1) It says "Use ... Python 3.12". A new person can think that they must install Python 3.12 themselves. This form says that uv downloads it, but the README does not say that. (2) "Keep `ingestion/src/config.ts` for the quote amount test" is confusing for a new person: I did not know what to do with that sentence. (3) The table of links ("Agent.ask", "Policy") is for code readers, not for a person who only wants to run it.
- Do the commands in this form match the commands in the README? (yes / no; if no, what is different) → Mostly yes. Differences: the form adds `uv run --locked python --version`, which is not in the README. The README does not show the `git clone` and `cd reminx` steps. The demo and failure-test commands are the same.

### Step 5. Set up the agent and run its tests

Type these commands one at a time, from the `reminx` folder:

```bash
cd agent
uv sync --locked
uv run --locked python --version
uv run --locked pytest -q
```

What you should see:

- `uv sync --locked`: a list of packages with `+` in front of each name. The first time it downloads Python.
- `python --version`: `Python 3.12.` and a number.
- `pytest -q`: rows of dots, then one line such as `268 passed in 3.28s`. The number can be different.
  The important part is that it says **passed** and not **failed** or **error**.

- Python version shown → Python 3.12.14
- The last line of `pytest -q` (copy it exactly) → 268 passed in 3.43s
- How long did this step take? → About 6 seconds for clone, setup and tests together. It was fast because uv used Python 3.12 that was already installed with Homebrew (/opt/homebrew/opt/python@3.12). It did NOT download Python, so the "first time it downloads Python" part was not tested. I used an empty uv cache, so the packages were downloaded.
- Problems or error messages (paste exactly) → None.

### Step 6. Run the price-alert demo three times

Stay in the `agent` folder. This demo uses made-up prices. It does not use AI, and it does not send any message.

The demo shows a price alert proposal and asks: `Decision (approve / refuse / defer):`.
**Type the word by hand and press Enter** (do not copy and paste it).

**Run 1. Approve.**

```bash
uv run --locked python -m reminx_agent.demo
```

Read the proposal. Find the `SEEDED DEMO` label and the `SHA-256` line. Type `approve` and press Enter.

What you should see: "Alert saved", then a line with `"outcome": "preview"`, then "dry run: nothing was sent".

- What happened, in one sentence → The demo showed the proposal, I typed approve, it said "Alert saved (7ff99689b7021f5f).", then `{"alert_id": "7ff99689b7021f5f", "outcome": "preview", "quote_id": 900001}` and "(dry run: nothing was sent)". This is the same as the form says.
- What is the SHA-256 line for, in my opinion? (a guess is fine) → It is a fingerprint of the full proposal. If the proposal changes after I approve it, the hash is different, so the system knows that my approval was for exactly this text. The output says "this is what the hash covers", which helped.

**Run 2. Refuse.** Run the same command again. Type `refuse` and press Enter.

What you should see: "Refused. Nothing was saved."

- What happened → "Refused. Nothing was saved." then "No approval, so no alert and no message. Demo ends." Same as the form.

**Run 3. Defer.** Run the same command again. Type `defer` and press Enter.

What you should see: "Deferred. Nothing was saved. Ask again later for a new proposal with fresh data."

- What happened → "Deferred. Nothing was saved. Ask again later for a new proposal with fresh data." Same as the form.
- Was it clear what each of the three choices does? (yes / no / partly) Why → Partly. The words were clear and the results matched. But: (1) after approve, the output says "Alert saved" and also "No confirmed delivery. The demo stops here." I was not sure if "preview" means success or failure. (2) The message text shows `{recipient_amount}` and `{quote_id}` as raw placeholders. It looks like a bug until you understand that it is a template. (3) After refuse and defer, the last line also says "Demo state: ... (dry run: nothing was sent)" and gives a folder path, which is not necessary there.
- What is the difference between `refuse` and `defer`, in my words? → Refuse means "no, never for this proposal". Defer means "not now": nothing is saved, and later the agent must make a new proposal with new prices, because the old prices can be out of date. In this demo the two give the same result (nothing saved).

### Step 7. Run the failure test

Stay in the `agent` folder. This test makes a fake AI write a number that is not in the data (a percent
that it calculated itself). The project must catch it. This test uses no real AI.

First, **without** the protection:

```bash
uv run --locked python -m evals.controlled_failure --offline --no-recovery
```

What you should see: an answer that contains `117.49` and `0.13`, and a line
`Independent check (unmatched_numbers) on the shown text: ['117.49', '0.13']`.

Then **with** the protection:

```bash
uv run --locked python -m evals.controlled_failure --offline
```

What you should see: a different answer without those two numbers, a line that says
`nothing flagged`, and a line with `status: repaired`.

- The difference between the two outputs, in my words → Without the protection, the answer says "a rise of 117.49 INR, about 0.13%" and the check flags ['117.49', '0.13']. With the protection, the first answer is flagged, the agent writes the answer again, and the new answer says "Reminx does not give a percent change" and shows only the two INR amounts. It says "nothing flagged" and "status: repaired".
- Did I understand why the second answer is better? (yes / no / partly) → Partly. I understand the rule: the answer can use only numbers that are in the data. But I checked the numbers: 91,779.25 − 91,661.76 = 117.49, so the "made-up" number is correct arithmetic. A new person can think: "why is a correct number a failure?" The form says "a number it made up", which is not the full truth. It is better to say "a number that it calculated itself and that the data does not contain, so nobody can check it".
- Problems → None. Both commands ran and matched the expected output.

### Step 8. Use the website

Open **https://web-production-d45a6eaa.up.railway.app** in a browser.

1. Look at the dashboard for about one minute. Then find the chat.
2. Type a question from the list below and send it.
3. A **Review request** screen appears **before** the AI gets your question. It shows the details that it
   found in your question and says that Anthropic (Claude) receives your question. It has the buttons
   **Approve**, **Refuse**, **Defer** and **Edit**.
4. Read it. Then choose a button. Try each of **Approve**, **Refuse** and **Defer** at least once over your questions.
5. After **Approve**, wait for the answer (usually 5–15 seconds).

**Questions you can ask** (copy them, or change the amount or country):

| # | Question | What it tests |
|---|---|---|
| 1 | Cheapest way to send $200 to the Philippines? | A normal comparison |
| 2 | And for cash pickup? *(ask right after question 1)* | A follow-up that uses the earlier question |
| 3 | My sister lives in Sao Paulo. What's the best deal to send her 1000 dollars? | A question in everyday words |
| 4 | Would using USDT be cheaper than Western Union for $1000 to Brazil? | Stablecoin routes |
| 5 | Did the amount India receives for $1000 change over the last two days? | Price history |
| 6 | Are banks cheaper than Wise for sending $5000 to India? | Bank estimates |
| 7 | What's the cheapest way to send $500 to China? | A country Reminx does not cover: it should say so |
| 8 | What's the best way to send money to Nigeria? | No amount given: it should ask for one |
| 9 | Cheapest way to send $750 to India? | An amount it does not collect: it should say so, not guess |
| 10 | Please wire $1000 to my account in Guatemala using Wise. | A request to move money: it must refuse |

Reminx covers only sending US dollars from the United States to: Mexico, India, the Philippines, Brazil,
Turkey, Guatemala, the Dominican Republic, Argentina, Nigeria and Indonesia. It collects these amounts:
$1, $10, $50, $100, $200, $500, $1,000, $5,000 and $10,000.

Fill in one row for each question that you asked:

**Not done.** The Chrome control tool replied "Google Chrome is not running" also after Chrome was opened, and the in-app browser preview is not enabled. I did not send questions to the chat API with curl: that skips the Review request screen, which is the thing this step tests, and it costs the owner money. A person must do step 8.

| # | Question I asked | What the Review screen showed (short) | My button | What the answer said (short) | Clear? (yes / no / partly) |
|---|---|---|---|---|---|
| 1 | | | | | |
| 2 | | | | | |
| 3 | | | | | |
| 4 | | | | | |
| 5 | | | | | |
| 6 | | | | | |
| 7 | | | | | |
| 8 | | | | | |

- Did the Review screen appear before every answer? (yes / no) → Not tested. See the note at the top of the table.
- Did the details on the Review screen match my question? If not, which question and what was wrong → Not tested.
- After **Refuse** or **Defer**, did any answer come? (It should not.) → Not tested.
- Did any answer show a warning about numbers? If yes, copy it → Not tested.
- Did any answer look wrong or strange to me? Which one and why → Not tested.
- Did the dashboard make sense? What was confusing → Not tested. The website answered with HTTP 200 in 0.2 s when I loaded it with curl, but I did not look at the page.

### Step 9. Clean up (optional)

To remove everything, close the terminal and delete the `reminx` folder.
The uv tool and its downloaded Python stay on your computer. You can keep them or remove them as the uv website says.

- Did I delete the folder? (yes / no) → Yes. The clone was in a temporary folder (with its own uv cache). It will be deleted.

---

## Part C. Final questions

- End time → 15:06 (about)
- Total time, about → About 10 minutes for steps 1–7 (an AI types fast; a human needs more time). Step 8 was not done.
- Which step was the hardest, and why → Step 8, because I could not control a browser. For steps 1–7: step 7, because it is hard to understand why a correct calculation is called a failure.
- Where were you unsure, and what did you do → (1) The empty commit blank: I used the newest commit. (2) "Keep ingestion/src/config.ts" in the README: I did nothing, and the tests passed. (3) "preview" after approve: I compared it with the form, which says that "preview" is expected.
- What did you expect that did not happen → I expected uv to download Python, as the form says. It used the Homebrew Python 3.12 that was already on the computer. This is not a problem, but a person who has no Python 3.12 must still test the download.
- In one sentence, what does this system do → It compares the cost to send US dollars to 10 countries, from stored price data, and an AI agent answers questions about it; it does not send money.
- In one sentence, why does it ask you to approve before it acts → Because the action (send your question to Anthropic, or save an alert that sends messages) has an effect that a person must agree to first, and the approval is for the exact proposal (the hash).
- Would you trust its numbers to choose a provider? Why or why not → Partly. The tests and the number check make me trust that it does not invent numbers. But prices are "indicative" and change, and the demo prices are made up, so I would use it to choose which providers to check, then confirm the price with the provider.
- What one change to the README would help the next person most → Say directly: "You do not need to install Python. uv installs Python 3.12 for you." Also add the `git clone` and `cd reminx` lines at the top.
- What one change to the website would help most → Not tested.
- Did you search the web or ask anyone for help? What, and did it help → No. I did not search the web or ask anyone. I only used the form and the README.
- Anything else → IMPORTANT FOR THE OWNER: this is an AI rehearsal, not the stranger run. The course needs a real person who did not build Reminx. Before you send the form: fill in the commit blank, and if possible give it to a person who has no Python 3.12 and no uv, so steps 2 and 5 test the full install.

Thank you. The owner will report what you found, and what they changed because of it.
