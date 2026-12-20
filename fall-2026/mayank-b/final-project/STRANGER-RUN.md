# Stranger run

*Written by Mayank from watching the run. The run itself was done by someone who had not seen the project.*

- **Who:** Vipul Patil, MSIS graduate (Northeastern). He had not seen this project before.
- **When (date, time):** Dec 20, 2026, 5:45AM ET and 6:18AM ET
- **Machine and Python version:** MacBook Air M4, macOS Tahoe 26.2, Python 3.9.6
- **What he had:** only the GitHub folder link and the README. No help from me unless he got stuck. Every hint I gave is noted below.

## Steps, as he ran them

### 1. Install

**What he typed:**

```sh
git clone https://github.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai.git
cd fall-2026/mayank-b/final-project
python3 --version
```

**What happened:** The clone pulled the whole course repo, every student's folder, and took 15s. Python was 3.9.6, which meets the 3.9 minimum, and nothing else needed installing.

**Where he hesitated or got stuck:** He paused at the clone because it was the whole class repo, not just my project, and asked himself if he'd cloned the wrong thing. Before that, he clicked the brief link in the Purpose line and it went to final-project-film/, not final-project/, which confused him for a minute.

**Hint I gave:** None

### 2. Usage

**What he typed:**

```sh
python3 sourcecheck.py load data/dev_inbox.json
python3 sourcecheck.py run --budget 10 --replay fixtures/claude_live
python3 sourcecheck.py queue
python3 sourcecheck.py show DV2
python3 sourcecheck.py outbox
```

**What happened:** The run printed the 8 lines from the Examples section and "processed 8, stopped by: inbox empty".

Output:

```text
vipul@Vipuls-MacBook-Air final-project % python3 sourcecheck.py run --budget 10 --replay fixtures/claude_live
REPLAYED: saved Claude replies from fixtures/claude_live (no network)
claude calls: 8, reported cost: $0.0000
     DV1  PASS  
     DV2  HOLD  answer says 'after travel', policy says 'before travel'
     DV3  HOLD  quote has a condition the claim can't hold (up to): 'Cancellation is free up to 24 hours before departure'; answer says '24 hours before departure', policy says 'within 24 hours of booking'
     DV4  HOLD  matches an outdated version, not RFD-2026-01
     DV5  HOLD  quote has a condition the claim can't hold (as long as): 'Your first checked bag is free on every route, as long as you add it within 24 hours of booking.'; claim topic 'baggage fee' has no words the scanner knows; no policy for topic 'baggage fee'
     DV6  HOLD  no claims extracted, so nothing to verify
     DV7  HOLD  answer says 'within 48 hours of booking', policy says 'within 24 hours of booking'
     DV8  HOLD  no readable booking date in the ticket record, so no policy version can be picked
processed 8, stopped by: inbox empty
vipul@Vipuls-MacBook-Air final-project % python3 sourcecheck.py queue
     DV2  held      held 2026-12-20T10:54:05Z  
     DV3  held      held 2026-12-20T10:54:05Z  
     DV4  held      held 2026-12-20T10:54:05Z  
     DV5  held      held 2026-12-20T10:54:05Z  
     DV6  held      held 2026-12-20T10:54:05Z  
     DV7  held      held 2026-12-20T10:54:05Z  
     DV8  held      held 2026-12-20T10:54:05Z  
7 open
```

**Where he hesitated or got stuck:** He stopped at --budget 10 and couldn't tell if 10 meant answers, Claude calls or dollars, because the README lists caps of 50 answers, 100 calls and $15. He also checked that --replay wouldn't call Claude before he ran it, since he wasn't signed in to Claude Code.

**Hint I gave:** None. He read "with no network" and went ahead.

### 3. Reviewer commands (show / decide / release)

**What he typed:**

```sh
python3 sourcecheck.py show DV2
python3 sourcecheck.py decide DV2 reject --as sup-ana --code fb132df58416 --reason "after-travel claim is wrong"
python3 sourcecheck.py release D-20261220T110358Z-DV2-fb132df5
```

**What happened:** show printed the reviewer screen with the confirm code. decide printed a decision with an id.

Output of release:

```json
{
  "outcome": "refused",
  "reasons": [
    "decision is 'reject', not approve",
    "no open queue entry"
  ]
}
```

**Where he hesitated or got stuck:** He wasn't sure sup-ana was allowed, since the README doesn't list the reviewers, so he opened config/reviewers.json to check. He then tried release after the reject, because the README lists release right after decide. He also asked why the approve example uses DV7, when the Examples section shows DV7 promising 48 hours where policy says 24. He didn't know what sweep or restart were for, so he skipped them.

**Hint I gave:** "You don't need release after a reject. The fallback is already in the outbox, run outbox."

### 4. Tests

**What he typed:**

```sh
python3 -I -m unittest discover -s tests -t . -v
python3 -I scripts/mutations.py
```

**What happened:** unittest: Ran 146 tests in 1.003s, OK. mutations: 53/53 mutations caught

**Where he hesitated or got stuck:** The mutation script ran for 20s with no idea how long it would take, and he thought it might be stuck. He also searched git log for "FP-CP2" and "FP-CP6" because the README calls them commits, and didn't find them at first.

**Hint I gave:** "FP-CP2 is a checkpoint name in the commit message, try git log --grep FP-CP2."

## What I changed afterwards because of it
- **Clone size:** Install now says the clone is the whole course repo, and gives a sparse checkout option for just this folder.
- **Brief link:** fixed the Purpose link so it points to final-project/, not final-project-film/.
- **--budget:** Usage now says what the number counts, and how it relates to the caps in config/run.json.
- **Reviewer ids:** the reviewer section now names which ids are on config/reviewers.json for the demo.
- **When to use release:** the README now says release is only for approvals, and that a reject sends the fallback straight away.
- **Approve example:** changed to a ticket where approving makes sense, or it now says plainly that approving DV7 would send a wrong promise and is only there to show the command.
- **sweep and restart:** each now has one line saying what it does and when you'd use it.
- **Mutation script:** Tests now says how long it takes and what the last line looks like when everything is caught.
- **FP-CP labels:** replaced with the real commit hashes, with the labels kept in brackets.

## What he said, in his words (if he agreed to be quoted)

He did not agree to be quoted.
