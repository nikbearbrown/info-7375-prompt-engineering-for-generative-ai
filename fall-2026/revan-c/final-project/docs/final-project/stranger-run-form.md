# Reminx: tester form

Thank you for testing Reminx. This takes about 45–60 minutes.

Do all the steps alone, and fill in this file as you go. Write your answers after each `→`.
Short answers are fine. Paste error messages exactly. When you finish, send this file back to the owner.

## What Reminx is

Reminx is a student project for a course on AI agents. It compares the cost of sending money from the
United States to 10 countries (Mexico, India, the Philippines, Brazil, Turkey, Guatemala, the Dominican
Republic, Argentina, Nigeria and Indonesia). It does **not** send money.

It has two parts that you will test:

- **The agent on your computer.** You run its tests, a demo of a price alert that a person must approve,
  and a test that shows how the agent catches a number that is not in its data. This part uses no AI service and costs nothing.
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
- Commit to test (the owner fills this in before sending): `__________`

---

## Part A. About you

- Name, or a role if you prefer not to be named →
- May the owner use your name in the project? (yes / no) →
- Did you help build Reminx in any way, or see its code before? (yes / no; if yes, how) →
- Date →
- Start time →
- Computer, OS and version (for example "MacBook Air M2, macOS 26.3" or "Ubuntu 26.04") →
- How much do you use a terminal? (never / sometimes / every day) →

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

- git version (or "not found") →
- uv version (or "not found") →
- python3 version (or "not found") →

If git is not found: on macOS, type `xcode-select --install` and follow the window. On Ubuntu or Debian,
type `sudo apt install git`. Then type `git --version` again.

- Did I have to install git? How long did it take? →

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

- Did I install uv? Which command did I use? →
- Problems →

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

- The line that `git log --oneline -1` showed →
- Problems →

### Step 4. Read the README

Open `README.md` (in the `reminx` folder, or on the GitHub page). Read **only** the top section,
"Run the final project offline". Spend at most 5 minutes.

- In my own words, what does the README tell me to do? →
- What was unclear in the README? →
- Do the commands in this form match the commands in the README? (yes / no; if no, what is different) →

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

- Python version shown →
- The last line of `pytest -q` (copy it exactly) →
- How long did this step take? →
- Problems or error messages (paste exactly) →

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

- What happened, in one sentence →
- What is the SHA-256 line for, in my opinion? (a guess is fine) →

**Run 2. Refuse.** Run the same command again. Type `refuse` and press Enter.

What you should see: "Refused. Nothing was saved."

- What happened →

**Run 3. Defer.** Run the same command again. Type `defer` and press Enter.

What you should see: "Deferred. Nothing was saved. Ask again later for a new proposal with fresh data."

- What happened →
- Was it clear what each of the three choices does? (yes / no / partly) Why →
- What is the difference between `refuse` and `defer`, in my words? →

### Step 7. Run the failure test

Stay in the `agent` folder. In this test a fake AI calculates a difference and a percent itself.
The numbers are correct arithmetic, but they are not in the data, so nobody can check them against a source.
The agent's rule is to show only numbers from the data, so the project must catch them. This test uses no real AI.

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

- The difference between the two outputs, in my words →
- Did I understand why the second answer is better? (yes / no / partly) →
- Problems →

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

- Did the Review screen appear before every answer? (yes / no) →
- Did the details on the Review screen match my question? If not, which question and what was wrong →
- After **Refuse** or **Defer**, did any answer come? (It should not.) →
- Did any answer show a warning about numbers? If yes, copy it →
- Did any answer look wrong or strange to me? Which one and why →
- Did the dashboard make sense? What was confusing →

### Step 9. Clean up (optional)

To remove everything, close the terminal and delete the `reminx` folder.
The uv tool and its downloaded Python stay on your computer. You can keep them or remove them as the uv website says.

- Did I delete the folder? (yes / no) →

---

## Part C. Final questions

- End time →
- Total time, about →
- Which step was the hardest, and why →
- Where were you unsure, and what did you do →
- What did you expect that did not happen →
- In one sentence, what does this system do →
- In one sentence, why does it ask you to approve before it acts →
- Would you trust its numbers to choose a provider? Why or why not →
- What one change to the README would help the next person most →
- What one change to the website would help most →
- Did you search the web or ask anyone for help? What, and did it help →
- Anything else →

Thank you. The owner will report what you found, and what they changed because of it.
