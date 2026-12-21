# Held-out faults

The final packet asks for "a held-out set": cases set aside before anything was tuned. Klaxon's eight cases were built, tuned on and graded by the same team, and in week 8 each loop named the cause on all 18 fault-case runs (`STATUS.md`, week 8, item 3). They cannot show what Klaxon misses. So one or two faults are held out. Aravind writes their causes alone and fixes the file with a SHA-256 before anything else in the agent changes. The file is shown only after the agent is frozen and tagged (decided 2026-11-26; `DECISIONS.md`).

## The steps

1. **Write the causes (Aravind, by Fri Nov 27).** Use a plain-text file outside this repo, in a folder no Klaxon session works in. Write it alone: do not ask your AI coding agent for ideas, show it the file, or talk about it in any of its chats. For each fault, a few lines:
   - a short name;
   - what breaks, in which service, and how it gets in (a deploy of a service and what it changes, or something that is not a deploy);
   - what customers and the books would see, and which alert should fire: `PaymentsErrorsHigh`, `PaymentsLatencyHigh`, `ConsumerLagHigh`, `BooksBehindProvider` or `MoneyCheckFailed`;
   - the root cause a right diagnosis must name, and the right fix: one of the nine kinds (rollback, restart, replay, scale, config_change, code_change, data_repair, none, other).

   For one of them, add a decoy: an innocent deploy of another service, just before the fault, that changes something harmless.

   Limits:
   - It runs on this Mac's demo system.
   - It is not one of the six faults, nor one of them with a new value.
   - Klaxon's read-only tools could find it: metrics, logs, traces, deploys, health and the money check.
   - A cause that is not a new deploy setting is best. If it is one, that is fine: before the freeze, the deploys tool stops listing setting names, so a new name does not stand out.

2. **Fix it (Aravind).** In Terminal, in the file's folder:

       chmod 444 <the file>
       shasum -a 256 <the file>

   Keep a second copy somewhere private. Do not open the file in an editor again: one changed byte changes the hash.

3. **Commit the hash.** Paste only the 64 characters in the chat. They say nothing about the text. Leave out the file's path. The hash goes in the table below, committed at your word.

4. **Until the freeze.** The agent changes only as planned (`PLAN.md`, "The plan to Dec 20"). The last change before the freeze: the deploys tool no longer lists setting names in its description.

5. **The freeze (Dec 6, or sooner if another deadline comes first).**
   - The agent is tagged `heldout-freeze`.
   - Aravind shows the file, and its SHA-256 is checked against the table.
   - The faults are built in the fault injector and the harness only (`klaxon.faults`), never in the agent.
   - Each runs on the frozen plain loop with seeds 7, 8 and 9.
   - He labels the runs, and the statistics run again.

## What it shows, and what it does not

- The hash shows the file did not change after the commit. It does not show that nobody read it. The AI coding agent is told never to open it, and its path is in no Klaxon file.
- The tag shows the agent did not change after the freeze: for the held-out runs, `git diff heldout-freeze -- src/klaxon/agent` is empty.
- One or two faults with three seeds each is a small sample. A miss says more than a hit.
- The hash came with a pasted note that named two operations the faults use, and two Klaxon coding chats saw it (2026-11-28). Neither will change the agent. The agent changes left before the freeze were all planned on 2026-11-26 (`PLAN.md`); they will be made in a chat that has not seen the note, and `git log <this row's commit>..heldout-freeze -- src/klaxon/agent` will list each one. One of the two chats also said one operation may need a setting changed on the demo stack when the faults are built. Correction (2026-12-16): this did not hold as written. Week 8's item 5, a separate review, ran on 2026-11-29 in the chat that committed the hash, which had seen the note. Its findings in agent code, on the multi-agent loop and the Claude Code adapter, were handed to the week 9 chat, which had not, and fixed there: nine of the 14 agent commits before the freeze (`DECISIONS.md`, 2026-11-29; `STATUS.md`, "The freeze"). None of the six held-out runs named the cause, so nothing shows the note helped, but the test is not a clean blind one.

## The commitment

| Committed (UTC) | SHA-256 of the private file | Faults in it |
|---|---|---|
| 2026-11-29 | `5df480e04433c65cc8e78a32e855736c947b558f3a81be64af928510eca925c5` | not stated |

On 2026-12-12 one line of `src/klaxon/agent/mcp_server.py`, in its opening docstring, was reworded to name nothing narrower than Northeastern University (`78d8bff`). No code under `src/klaxon/agent/` has changed since the tag: `git diff heldout-freeze -- src/klaxon/agent` shows only that line.
