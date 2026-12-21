# 01 · Brief

> Drafted by Claude Code (2026-12-20) from the files it links. It restates; it decides nothing. Every link names, in
> a comment, a phrase its target must contain; `scripts/check_links.py` opens each target and checks it.

**What it is.** SponsorScout tells an international student, for each H-1B sponsor, whether to apply, network,
check by hand or skip, with the public record behind every answer
([CONTRACT.md §1](../CONTRACT.md#1-purpose) <!-- says: "SponsorScout is for international students looking for entry-level data jobs" -->).
It reads dated DOL LCA filings, the 80 Days to Stay sponsor history, live postings on the companies' own
Greenhouse, Lever and Ashby boards, and SEC Form D funding.

**Who it is for.** Jack Spencer, a fictional pre-OPT MS student on F-1, graduating in December 2026, looking for
entry-level data roles ([CONTRACT.md §4](../CONTRACT.md#4-the-person-and-the-persona) <!-- says: "Jack Spencer is fictional." -->).

**Who decides.** Akshit Verma, at two gates, typed in a real terminal: G0 (the persona the run uses) and G1 (that a
proposed board belongs to the company). There is no verdict gate, because SponsorScout never acts on a verdict;
Jack does ([CONTRACT.md §5](../CONTRACT.md#5-gates-what-a-person-approves-refuses-or-defers) <!-- says: "**No verdict gate.**" -->).

**What it never does.** Apply, submit a form, contact anyone, log in, download DOL files by script, give visa
advice, or predict whether an employer will sponsor
([CONTRACT.md §10](../CONTRACT.md#10-out-of-scope) <!-- says: "SponsorScout v1 won't do any of these, even if asked:" -->).

**What a verdict may and may not say.** A past filing shows a filing on a date; a live posting shows a job was open
when fetched; neither means sponsorship now. Each input's limits are set out source by source in
[CONTRACT.md §2](../CONTRACT.md#2-inputs-and-what-each-one-may-be-used-to-say) <!-- says: "It must never be used to claim the company" -->.

**Where it came from.** The film's board resolver (2026-11-23) took coverage of the 123 Assignment 1 companies from
16 to 50, with known failures: an unrelated company with the same name, a legal-name miss and five empty boards
([CONTRACT.md §2 facts](../CONTRACT.md#2-inputs-and-what-each-one-may-be-used-to-say) <!-- says: "**Film results (2026-11-23).**" -->).
The film's counts in the contract read differently, so here is how they reconcile, from the film's `summary.json`,
`decisions.json` and `coverage.json`: 38 companies were proposed and 1 more had a name mismatch, so 39 companies
reached G1; they received 44 decisions because 5 companies were decided twice; by their last decision, 34 were
approved (16 + 34 = 50 covered) and 5 refused.
SponsorScout adds dated filings, gates in a real terminal bound to SHA-256, a budget, replay and a held-out
evaluation.

**Where to start reading.** [README.md](../README.md) <!-- says: "## What ran, and what did not" --> for what ran;
[07 · Evidence](07-evidence.md) <!-- says: "# 07 · Evidence" --> for what the run shows.
