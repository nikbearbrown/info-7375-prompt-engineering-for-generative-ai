# Brief

## The need

A job seeker on F-1 OPT, early in their career, looking for data and ML engineering roles, faces two problems at once. Public job boards list far more postings than one person can read. And many postings are closed to someone who needs visa sponsorship, while most say nothing about sponsorship or security clearance at all. The candidate needs a **short list worth a manual look**, and needs the system to stay honest: a posting that says nothing about sponsorship must stay "unknown", never quietly become "open to you".

This project filters the 47 postings bundled from the earlier assignments (JS2–JS4): Databricks and Stripe on Greenhouse, Spotify on Lever. It does so for one candidate profile, [`inputs/candidate_scope.json`](../inputs/candidate_scope.json):
- needs sponsorship;
- F-1 OPT;
- excludes roles that need an active clearance;
- open to remote.

A gate ([`agent/gate.py`](../agent/gate.py)) decides propose, skip, defer or escalate for every posting and proposes at most 10.

## Who owns it

The author is the only owner and the only approver ([`AUTHOR_GATE_CONTRACT.md`](../AUTHOR_GATE_CONTRACT.md)). The author decides what the agent may do ([`APPROVAL.md`](../APPROVAL.md), decision D6), approves or refuses every proposal in their own terminal ([`agent/approve.py`](../agent/approve.py)), authorizes any live request (`--live`), and can stop the loop (`STOP`) or the supervised run (`PAUSE`). See [`REGISTER.md`](../REGISTER.md) Section 2.

## Who is affected

**Priya Nair, a fictional candidate** (JS1 persona). No real job seeker's data is used, and no real person receives a recommendation. The employers whose public postings are evaluated are affected only in that their public content is read. Nothing is sent to them. The author is affected as the person whose name and signature authorize the one action.

## What success looks like

1. **A real approval acts.** The author signs a fresh proposal with `python3 -m agent.approve`, and `python3 -m agent.supervised_run` appends exactly those postings to `output/approved_shortlist.json`. *Not yet done:* it needs a `--live` run and the author's key.
2. **A changed shortlist is refused.** The same approval applied to a changed proposal is refused by Rule 1, and a record edited to match is refused by Rule 16. *Shown with a fake signer* in [`tests/test_rule16.py`](../tests/test_rule16.py); not yet with the real key.
3. **Unsigned or forged production records are refused.** *Shown* in [`output/controlled_failure_demo.txt`](../output/controlled_failure_demo.txt), commit `1ca2785`.
4. **The gate matches the frozen held-out labels.** *Observed:* 10/10 ([`eval/held_out/results_report.md`](../eval/held_out/results_report.md)). [`evidence.md`](evidence.md) explains why that is weaker evidence than it looks.
5. **The loop stays inside its budget and permissions.** *Tested* in [`tests/test_loop.py`](../tests/test_loop.py) and [`tests/test_register.py`](../tests/test_register.py).

## What it is NOT for

- **Not an application tool.** It never applies, fills in a form, or opens an `applyUrl`. The only action is `shortlist_for_manual_review`, a line in a local file.
- **Not an eligibility judgment.** Every shortlist entry carries `not_an_eligibility_claim: true`. `sponsorship_unverified` and `clearance_unverified` mean "nobody has checked", not "fine".
- **Not a messaging or outreach agent.** It sends no email, message or connection request.
- **Not a crawler.** It reads only the 47 bundled postings and, with `--live`, sends at most one GET per posting to two allow-listed API hosts.
- **Not a ranking of fit.** The JS3 score orders the review queue only. It is a board split (Spotify 100, Greenhouse 60), not a measure of fit.

## What would make it inappropriate

- **Using it for a real job seeker** without their informed consent, a way to see and contest every outcome ([`REGISTER.md`](../REGISTER.md) Section 4), and a fresh review of the labels. The current labels are one person's judgments for a fictional profile.
- **Treating a skip as "this person is ineligible", or a proposal as "this person is eligible".** Sponsorship and clearance policy is unknown for all 47 postings.
- **Running it on stale evidence**, or with a seeded clock presented as real.
- **Letting anyone other than the author approve,** or loading the signing key into ssh-agent, where any process could sign with it.
- **Extending the board list or the request volume** without checking each ATS's terms of service. Those were not checked in JS4, JS5 or here.
