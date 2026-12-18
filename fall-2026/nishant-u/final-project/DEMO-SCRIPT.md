# DEMO-SCRIPT — Final Project (nishant-u)

**Script drafted by Claude; narrated by Nishant.** Claude Code drafted it on 2026-12-18. Nishant U edits it,
narrates it in their own voice and records it. Target: under 5 minutes. The drafted narration is 578 words (about 4
minutes at a normal pace), with the controlled-failure facts filled in on 2026-12-18.

Rules for the recording: show only what ran. Anything in [brackets] is a placeholder to replace with the real
result before recording. If a part is SIMULATED, say so out loud and keep the label on screen. Run
everything from `fall-2026/nishant-u/final-project` in a scratch root unless the step says otherwise.

Recording (Nishant U, 2026-12-18): [Upadhyay_Nishant_INFO7375_FinalProject_demo.mp4](https://1drv.ms/v/c/2e64315a14d61ea9/IQDAbYDF2_U5S4IfpSVnLQVSAdYqdEsC9UONcR4oemS-dPc?e=SaWGRd) (OneDrive, anyone with the link can view), duration 4:05,
SHA-256 `921b45ecaf706127abdb06311b9ecf12e092d726730a84c62a3c25f0320309ba`. The MP4 is not in GitHub. Personal UI details were blurred after recording
([FRICTIONAL.md](FRICTIONAL.md)).

---

## 0:00–0:30 — What it is

**Screen:** README.md, top section.

> This is my final project: a job-board agent for a fictional data-analytics graduate, Priya Nair. It reads
> three public job boards (Faire, Instacart and Poshmark), keeps a versioned memory of every posting, and
> proposes a shortlist. It can do one thing on its own: write an approved shortlist file, and only after I
> approve the exact batch I reviewed. It never applies, emails or logs in, and the agent itself calls no
> model.

## 0:30–1:15 — The loop and its budget

**Screen:** `agent4/run.py` (the P1–P10 steps), then `config/budgets.json` next to PLAN.md's budget section,
then `runs/2026-12-12-r7-live/report.md`.

> Each run is a loop. It takes a snapshot, fetches the boards, diffs against memory, checks some postings one
> by one, records claims with the text behind them, and commits a new memory version. It stops on a budget,
> not when anything says it's done: 10 requests, 60 seconds, 6 per-job checks, one retry. If this file
> doesn't match my plan, the run refuses to start. My last live run, on December 12, ended "incomplete",
> because the per-job backlog is bigger than the budget. That's a designed exit.

## 1:15–1:50 — Tools and the permission policy

**Screen:** `agent4/policy.py` (`ALLOWED`), then run:

```bash
python -m unittest tests.test_final_allowlist -v
```

> The agent's only tool for the outside world is an HTTP GET. The permission policy is code: an allow-list
> of hosts and paths. Anything else is refused before a request is sent. For my held-out test I added two
> more boards, Stitch Fix and Rent the Runway, but only in a held-out mode. These tests show that the other
> boards are still refused.

## 1:50–2:50 — The review page and the gate

**Screen:** in a scratch root:

```bash
python -m agent5 --root runs/scratch-demo propose --run-id 2026-12-12-r7-live
P=$(ls -t runs/scratch-demo/approved/proposals/*.json | head -1)
python -m agent5 --root runs/scratch-demo review-page --proposal "$P"
```

Open the page and scroll through two entries.

> The agent proposes, and I decide. The review page shows eight postings at a time, and for each one: the
> location, any seniority or years-of-experience lines, any sponsorship lines, and the skills it matched. It
> runs only on my own machine. To approve, I type the first 12 characters of the batch's fingerprint, so my
> approval is bound to exactly this batch. The page also records which postings I opened. Opening them is
> optional, and the record is information only. A posting that requires work authorization without
> sponsorship never reaches this page: the propose step skips it, with a note to ask a school adviser.

## 2:50–3:40 — The live re-check refusing

**Screen:** CONTROLLED-FAILURE-FINAL.md, the prediction, then the terminal output of the apply and the
`outcomes.jsonl` line.

> Before an approval takes effect, apply checks every approved posting again, live. I wrote down beforehand
> what I expected: at least one of the approved jobs would have closed, and the live re-check would catch
> it. I was wrong. Both postings were still live, so apply checked them and wrote the shortlist. Nothing had
> closed, so this refusal comes from a simulated replay where I chose which posting plays the closed one:
> "The approved batch is no longer valid. Require a fresh review and approval." It shows the check works on
> a 404. It doesn't show a real posting closing. Then the recovery, also simulated: a fresh check, a new
> proposal without the closed posting, and I reviewed and approved a batch of one, the Faire posting.

## 3:40–4:30 — The evaluation that can say no

**Screen:** EVALUATION-FINAL.md (the confusion table and the "What this set can and cannot measure"
section), then DELIBERATE-FAILURES.md.

> I labelled 20 held-out postings blind, and the agent was run on them once. It agreed on all 20. I had
> guessed it would disagree on two. But every one of my labels was "not fit", and 16 of the 20 were rejected
> just on the title, so this set can only catch wrong keeps, not missed fits. Real fits only show up in my
> development cases, which aren't held-out evidence. On ten deliberate failure cases, seven came out as
> expected. The agent kept a 3-to-5-year role, an 8-plus-year role and a people-manager role, because it has
> no seniority rule. I predicted those three before the run.

## 4:30–4:55 — Where I land

**Screen:** packet/transfer-reflection.md.

> NARROW: use it only for watching boards; I check every posting myself.

---

Before recording, check:
- [ ] Every [bracket] is replaced with a real result, or the section is cut.
- [ ] Nothing on screen shows a real email address, your real résumé, or your local user path.
- [ ] A SIMULATED part, if any, is said out loud and labelled on screen.
- [ ] Time it: under 5:00.
