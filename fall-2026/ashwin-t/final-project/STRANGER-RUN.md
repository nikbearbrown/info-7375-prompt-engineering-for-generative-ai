# Stranger run

Ashwin Thankachan · INFO 7375 · TraceCase.

## Status: NOT YET PERFORMED, as of 2026-12-16

No stranger has run this project. This file exists because three documents already link to it and
because the protocol below is what I will hand to whoever does it — not to stand in for a run that has
not happened. Nothing in it may be read as a result.

When it happens, the findings go in §4 and this status line is replaced with who ran it and when.

---

## 1. What the assignment asks for

> Someone who did not help build it (a classmate, a friend, or a TA) runs your project from your README
> on a clean machine, and you write `STRANGER-RUN.md`: who it was, what they did, where they got stuck,
> and what you changed. If you cannot find anyone, say so and describe how you tested from a clean
> clone yourself.

## 2. What I am predicting, before it runs

Pre-registered in [MY-WORDS.md](MY-WORDS.md) on 2026-12-16, before any stranger was approached, as
prediction **P-R3**:

> I expect the offline parts to be straightforward for another person to run — standard library, no key,
> one command. I expect Docker and the local model configuration to be where a stranger gets stuck.

The point of writing this down first is that a stranger run whose findings are compared against nothing
tells you only that someone pressed some keys.

## 3. The protocol

**Rules for me.** I may not touch the keyboard, not even to fix a typo. I may not explain anything that
is not in the repository. If they ask me a question, the honest answer is "whatever the README says",
and the fact that they had to ask is itself the finding. I write down timestamps and exact words,
including the ones that are unflattering.

**Rules for them.** Start from the repository and nothing else. Say out loud what you are doing and
what you expected to happen. If you get stuck, stay stuck for two minutes before giving up on a step —
the stuck time is the data.

**The run, in order:**

| # | Step | What it should take |
|---|---|---|
| 1 | Clone the repo, open `README.md`, read nothing else first | — |
| 2 | Run the test suite | one command, no setup |
| 3 | Run `python3 scripts/verify_suite.py` | one command |
| 4 | Run the agent on one fault scenario | one command |
| 5 | Run `python3 scripts/claimcheck.py` | one command |
| 6 | Build the service with `./mvnw -q -DskipTests package` | downloads Maven on first run |
| 7 | Bring the service up with `./scripts/service-up.sh` | **needs Docker running** |
| 8 | Install Ollama, pull `qwen2.5:7b`, make one live call | ~5 GB download |
| 9 | Drive the gate: `show`, then `approve`, then `release` | needs a real terminal |

Steps 1–5 need no network, no key, no daemon. Steps 6–9 are where I expect it to break.

**What I record for each step:** the time it took, the exact error text if any, what they tried next,
and whether they recovered without me. A step they completed by guessing correctly is not a step the
README explained.

## 4. What happened

*Pending. To be written after the run, including the parts that go badly.*

## 5. What I changed because of it

*Pending. If nothing changed, this section says so and explains why, rather than inventing improvements
to look responsive.*

---

## If I cannot find a stranger

The assignment allows for this, and the honest fallback is a clean-clone test by me, clearly labelled
as not a stranger run. That is strictly weaker evidence: I know what the commands are, I know what the
errors mean, and I cannot un-know the layout of my own repository. The specific thing a stranger
provides and a self-test cannot is **finding the instructions that are only clear to the person who
wrote them**, and no amount of care substitutes for that.

If it comes to the fallback, this file will say so plainly in §4 rather than describing a self-test in
language that could be mistaken for a stranger run.
