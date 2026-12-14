# 8. Artifact

*Packet document 8 of 10. Previous: [evidence](evidence.md "says: How each kind of evidence was produced"). Next: [audit-note](audit-note.md "says: Audit note"). Written by Claude Code, 2026-12-12.*

## The usable output

The output is **a gated reading list**: a proposal file, the gate's verdict on it, and a released list once Omkar's yes holds. Today's proposal is [`proposals/2026-12-12T09-57-52Z-day5-live-4aae4cb3bfe7fccc.json`](../proposals/2026-12-12T09-57-52Z-day5-live-4aae4cb3bfe7fccc.json "says: 4aae4cb3bfe7fccc"). It was built from day 5 at 2026-12-12T10:02:03Z and expires 2026-12-13T10:02:03Z.

| # | posting | company | release recheck 2026-12-13T07:45:16–17Z | what the run's checks said |
|---:|---|---|---|---|
| 1 | Product Engineer (`ashby:linear:0c7c2e26-…`) | Linear | listed, same content (list membership only) | live: not checkable (no per-posting endpoint) |
| 2 | Software Engineer II (Mobile Developer – Android/Kotlin) (`greenhouse:klaviyo:7792539003`) | Klaviyo | live, same content | see the run's REPORT |
| 3 | Software Engineer, Conversational Products & Agent Workflows (`greenhouse:klaviyo:8041054003`) | Klaviyo | live, same content | see the run's REPORT |
| 4 | Software Engineer II – Flows Experience (`greenhouse:klaviyo:8199437003`) | Klaviyo | live, same content | see the run's REPORT |
| 5 | Software Engineer II, Support AI (`greenhouse:toast:8386144`) | Toast | live, same content | see the run's REPORT |

**Caveats carried by this yes** (added by Claude Code on 2026-12-13 in response to review finding R-1, which Omkar judged genuine and chose to revise; [audit-note §4](audit-note.md "says: Each finding, judged")). The gate approved because every rule it has held; it does **not** check years, stack fit, or contradicted pay or location claims (only a contradicted `live` claim refuses, APPROVAL §4). The released list therefore includes items with known problems, and Omkar approved it as a **human reading list**, knowing them ([CONTROLLED-FAILURE Part D](../CONTROLLED-FAILURE.md "says: I noticed the Android role")):
- item 2 (Klaviyo Android): Android/Kotlin is the core requirement; the persona lists neither. Location claim **contradicted** (title and text say remote, structured field says Boston);
- item 3 (Klaviyo Conversational): asks for 3+ years; the persona has about 2.5;
- item 5 (Toast): location claim **contradicted** (structured "Remote, US", text says hybrid) and pay claim **contradicted** (104,000–213,000 merges different pay zones);
- item 1 (Linear): liveness only by board-list membership.

The per-claim tables (location, sponsorship, pay, each verified, contradicted or not checkable) are in [the day-5 REPORT](../runs/2026-12-12T09-57-52Z-day5-live/REPORT.md "says: Kept postings and their claims").

**State: APPROVED and released.** **[Omkar]** recorded `approve` at his terminal at 2026-12-13T07:44:32Z with the reason "yes for software development" ([`approvals/decisions.jsonl`](../approvals/decisions.jsonl "says: Omkar Salian")). The gate's own check at 07:44:46Z said APPROVED ([gate-log](../gate-log/4aae4cb3bfe7fccc-2026-12-13T07-44-46Z-check-live.json "says: APPROVED")). Claude Code ran `release` at 2026-12-13T07:45:17Z ([gate-log](../gate-log/4aae4cb3bfe7fccc-2026-12-13T07-45-17Z-release-live.json "says: APPROVED")): a fresh recheck found all 5 items live (the Linear item by board-list membership only), and the gate wrote the released list [`approved/2026-12-12-4aae4cb3bfe7fccc.md`](../approved/2026-12-12-4aae4cb3bfe7fccc.md "says: Reading list 2026-12-12 · proposal 4aae4cb3bfe7fccc"). The list applies to nothing; it is a reading list. Before the decision, every check said DEFERRED (A1: no decision).

## Reproduce it (offline first)

From the folder:

```bash
python3 -m js5.proposal show proposals/2026-12-12T09-57-52Z-day5-live-4aae4cb3bfe7fccc.json
python3 -m js5.gate check proposals/2026-12-12T09-57-52Z-day5-live-4aae4cb3bfe7fccc.json         # offline: DEFERRED (recheck not run)
python3 -m js5.gate check proposals/2026-12-12T09-57-52Z-day5-live-4aae4cb3bfe7fccc.json --live  # network: the recheck
python3 -m js5.demo --offline                                                                    # every verdict, from saved bytes
```

After the expiry, `check` returns DEFERRED (A4). A new list needs a new run: `python3 -m js4.run --mode live --label day6-live`, then `python3 -m js5.proposal build --run runs/<that run>`.

## What the artifact does not claim

It does not claim that these jobs are open, right for Aarav, or safe to act on. "Live" means the employer's endpoint answered 200 for that id (Linear: was on a fresh board list) at the release recheck, 2026-12-13T07:45:16–17Z ([release log](../gate-log/4aae4cb3bfe7fccc-2026-12-13T07-45-17Z-release-live.json "says: APPROVED")); the first recheck, at 10:02:04Z on 2026-12-12, said the same. "Same content" means the title, location and text hash matched the run's copy. The broader claim was removed as an orphan ([CLAIMS.md](../CLAIMS.md "says: Every shortlisted job is live.")).
