# Claude Desktop with your Northeastern account: no API key needed

## Executive summary

**What this is.** Step-by-step setup for using Claude on your own computer, on your own course files, through the Claude account Northeastern gives you. It is written for students in INFO 7375 Prompt Engineering for Generative AI.

**Why read it.** You do not need a Claude API key for this course. An API key is a separate, pay-per-use account with its own bill. Everything the course asks a language model to do, you can do with the Claude desktop app and Claude Code, signed in with your Northeastern account: chat, read and edit files in a folder you choose, run your code, and send prompts to Claude from your own scripts.

**No API key anywhere.** Do not put an API key in your code, your repository or on GitHub. Your work is checked by running it locally on the instructor's own computer, signed in to Claude the same way, with no API key. Code that needs one will not run there.

**One thing to know first.** The language model does not run on your laptop, so Claude needs an internet connection; it does not work offline. The app, your files and the commands Claude runs for you are on your computer. Claude itself answers from Anthropic's servers, through Northeastern's plan and within its usage limits. Northeastern's Claude portal says Anthropic does not train its models on your inputs.

This is how the course materials are built: this page was written in the desktop app's Code tab. Checked on 2026-12-10 against Northeastern's Claude portal and Anthropic's documentation (sources at the end). Menus and plans change; if a screen does not match this page, the linked source wins.

## What runs where

| Part | Where it runs | Who pays |
|---|---|---|
| The Claude desktop app | Your computer | Free download |
| Your files, and the commands Claude runs for you (Code tab) | Your computer, only in the folder you choose | Nobody |
| The language model (Claude) | Anthropic's servers, through Northeastern's account | Northeastern's plan, within its usage limits |
| An API key | Not used | Nobody |

## What you need

- A computer running macOS 13 or later, Windows 10 or later, or Linux (beta)
- An internet connection, every time you use Claude
- Your Northeastern email and password
- No API key and no credit card

## Northeastern has two Claude plans

| Plan | Who gets it | What you get |
|---|---|---|
| **Default Northeastern plan** | Every active student, faculty and staff member | Chat in the desktop app and on claude.ai, file attachments, Projects, the connectors Northeastern has approved. Monthly usage limits. |
| **Claude Premium** | By approved request | Higher, session-based limits and, in Northeastern's words, "more advanced tools and features, including Claude Code, approved connectors, and the latest available models." Intended for university teaching, learning and research. |

The **Code tab** is the part of the desktop app that works directly in a folder on your computer. It is Claude Code, and at Northeastern Claude Code comes with **Premium**. This course uses it, so request a Premium seat (Step 2). Until it is approved, use the Chat route in Step 5.

## Step 1. Sign in to Northeastern's Claude for the first time

1. Go to [claude.northeastern.edu/login](https://claude.northeastern.edu/login/). Read the Requirements and Guidelines for Use and tick the box that you agree to follow them.
2. Log in with SSO, using your Northeastern email and password: [claude.ai/login?sso=true](https://claude.ai/login?sso=true).
3. A personal Claude account you already have stays separate. If it uses your @northeastern.edu address, you may need to sign out of it first, then log in with SSO.

## Step 2. Request a Claude Premium seat

1. Fill in Northeastern's [Claude Premium request form](https://forms.cloud.microsoft/r/XXSuy9v9Rf). Say which course you are in and that the coursework uses Claude Code.
2. Before you switch, save anything you want to keep from the default workspace. Premium starts as a new workspace: chats, projects, files and memory do not move over. Northeastern's [backup guide](https://service.northeastern.edu/tech?id=kb_article_view&sysparm_article=KB000024814) shows how.
3. Use Premium as your main Claude workspace once you have it. Northeastern reviews Premium seats, and people who do not use theirs may be moved back to the default plan.

## Step 3. Download and install Claude Desktop

1. Download the app from [claude.com/download](https://claude.com/download).
   - macOS 13 (Ventura) or later
   - Windows 10 or later
   - Linux (beta): Ubuntu 22.04 or later, or Debian 12 or later
2. Install it, open it and sign in with your Northeastern email. You are sent to Northeastern's login page.
3. If you belong to more than one Claude account or workspace (a personal one, the default Northeastern plan, Premium), check that Northeastern's Premium workspace is the one in use before you start course work.

## Step 4. Give Claude your files: one folder, not your whole computer

1. Make one folder for this course and put your course work in it, for example your clone of the course repository or your own assignment folder. Claude only needs that folder.
2. In the desktop app, open the **Code** tab, choose that folder as the project folder, and start a session.
3. Claude can now read and edit the files in that folder and run commands there, such as your scripts and tests. It asks before it edits a file or runs a command. Read what it asks before you click to allow it.
4. Try it:
   - *"Read the README in this folder and tell me what this assignment asks for."*
   - *"Run the tests and explain the first failure."*
   - *"Explain what this file does, line by line, before you change anything."*
5. Do not choose your home folder or your whole Documents folder. Give Claude the course folder only.

**In INFO 7375 Prompt Engineering.** The `--live` exercises in `coursekit/claude.py` call the API and need a key. You do not need them, and no API key belongs in your work: send the same prompts with `claude -p` (Step 6).

## Step 5. No Premium seat yet? Use Chat

The default plan still gives you Claude in the desktop app's Chat.

- **Attach files.** Click **+** in the message box and add the files you want Claude to read.
- **Projects.** Put the readings and files you use often in a Project, so every chat in it can see them.
- **Connectors.** Connectors let Claude read from other services, such as GitHub or a research database. Turn them on under **Customize > Connectors** ([claude.ai/customize/connectors](https://claude.ai/customize/connectors)) or from **+** in a chat. Only the connectors Northeastern has approved appear; the current list is on [claude.northeastern.edu/connectors](https://claude.northeastern.edu/connectors/), and some are read-only.

Chat cannot run your code or edit your files in place. That is what the Code tab adds.

## Step 6. Call Claude from your own scripts instead of the API

This is the step that replaces an API key. The `claude` command runs Claude Code from a terminal. With `-p` it answers one prompt and exits, so any script can use it. It uses your Northeastern login and needs a Premium seat.

### Install the `claude` command

macOS or Linux:

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

Windows (PowerShell):

```powershell
irm https://claude.ai/install.ps1 | iex
```

Open a new terminal and run `claude`. A browser window opens: sign in with your Northeastern account. Type `/status` to see which account is in use, then `/exit`.

### No API key in your code, your repository or GitHub

The point of this setup is that nobody needs an API key: not you, and not the instructor who checks your work.

- Do not write an API key into your code, a notebook, a config file or a `.env` file in your repository.
- Do not commit one to GitHub. Anyone who finds a key in a public repository can use it, and deleting the file later does not remove it from the repository's history. If it happens, revoke the key at once in the account that issued it.
- Write your code so it calls Claude with `claude -p`, as shown below, and never reads `ANTHROPIC_API_KEY`. Your work is checked by running it locally on the instructor's computer, signed in to Claude the same way. Code that needs an API key will not run there.

### Remove any API key from your computer

If an `ANTHROPIC_API_KEY` is set on your computer, `claude -p` uses it instead of your Northeastern login. Anthropic's documentation says that in `-p` mode "the key is always used when present", so your prompts would be billed to whoever owns that key.

macOS or Linux (also delete the line that sets it from `~/.zshrc`, `~/.bashrc` or any `.env` file):

```bash
unset ANTHROPIC_API_KEY
```

Windows (PowerShell):

```powershell
[Environment]::SetEnvironmentVariable("ANTHROPIC_API_KEY", $null, "User")
```

Do not use the `--bare` flag. Bare mode never reads your login; it only works with an API key.

### Send a prompt from the terminal

```bash
claude -p "Summarize the three main claims in notes.md in five bullet points"
```

Pipe data in:

```bash
cat results.csv | claude -p "Which column has missing values? Answer in one line."
```

### Send a prompt from Python

```python
import json
import subprocess


def ask_claude(prompt: str) -> str:
    """Send one prompt to Claude through your signed-in Claude Code. No API key."""
    done = subprocess.run(
        ["claude", "-p", prompt, "--output-format", "json", "--tools", ""],
        capture_output=True, text=True, check=True,
    )
    return json.loads(done.stdout)["result"]


print(ask_claude("In one sentence: why is a confident answer not proof of a correct one?"))
```

`--tools ""` turns off Claude's tools, so it only answers in text and cannot touch your files. The JSON reply also has a `total_cost_usd` field: that is what the call would have cost on the API. With your Northeastern login it is not charged to you.

Both examples above were run on 2026-12-10 with Claude Code signed in to a Claude account and no API key set.

### Mind your usage limits

Every `claude -p` call counts against your Northeastern usage limit. A loop of a thousand prompts can use it up. Run five first, look at the answers, then decide how many you need.

## What not to give Claude

Northeastern's rule: do not upload Confidential Information, Personal Information or Restricted Research Data without completing the university's AI Review Committee review. That includes other students' information, employee information, research data and partner data under a non-disclosure agreement. Your own course work is fine. Anyone you share a chat or Project with may be able to see what is in it.

Read this course's [AI policy](../ai-policy.md) too. Northeastern asks students to check their syllabus before using Claude for coursework.

## If something goes wrong

| What you see | What to do |
|---|---|
| Claude does not answer, or the app says it cannot connect | Check your internet connection. Claude does not work offline. |
| No Code tab, or it says you need a paid plan | You are in the default workspace. Request Premium (Step 2), or switch to your Premium workspace if you already have one. |
| A script asks about an API key, or someone's key is being charged | Remove the key (Step 6), open a new terminal, run `claude` and check `/status`. |
| `claude: command not found` | Open a new terminal after installing, then run `claude --version`. |
| You hit a usage limit | Wait for it to reset. The default plan's limits are monthly; Premium's are per session. |
| You cannot sign in | Contact Northeastern's [IT Service Desk](https://service.northeastern.edu/tech?id=its_contact_us). |

## Sources

Checked on 2026-12-10.

- Northeastern: [Claude portal](https://claude.northeastern.edu/), [first-time login](https://claude.northeastern.edu/login/), [Claude Premium FAQ](https://claude.northeastern.edu/claude-premium/), [approved connectors](https://claude.northeastern.edu/connectors/), [IT Service Desk](https://service.northeastern.edu/tech?id=its_contact_us)
- Anthropic: [Claude desktop download](https://claude.com/download), [Install Claude Desktop](https://support.claude.com/en/articles/10065433-installing-claude-for-desktop), [Claude Code setup](https://code.claude.com/docs/en/setup), [Claude Code authentication](https://code.claude.com/docs/en/authentication), [Claude Code in the desktop app](https://code.claude.com/docs/en/desktop), [Running Claude Code from scripts](https://code.claude.com/docs/en/headless), [Connectors](https://support.claude.com/en/articles/11176164-use-connectors-to-extend-claude-s-capabilities)
