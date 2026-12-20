# 06 — Premortem

> **Who wrote what.** Written by Akshit Verma on 2026-12-19. Claude Code added the headings and the questions in *italics* (2026-12-16 and 2026-12-19).

## The scenario

It's 21 December 2026, and SponsorScout failed.

During the demo, the live run hit a 429 from Greenhouse and stopped with upstream-errors before any verdict existed. The TA opened an APPLY-TAILOR card and couldn't find a filing behind it. That APPLY came from 80 Days history alone, and the company hadn't filed in two years.

Another APPLY-TAILOR sent Jack to a "Data Analyst" posting that said "this role is not eligible for immigration support". My exclusion rule didn't know that wording, and the LLM agreed with the code.

My held-out result said 9 of 10 APPLY verdicts were right. But I had labeled those postings with the same rules I wrote the code from, so the number mostly measured whether the code matched my own reading.

Ethan's stranger run failed because `out/` was git-ignored, so the committed run folder that replay needs wasn't in his clone.

## Failures I can imagine

| # | It failed because… | Likely? | How I would notice | What I do now | Covered by |
|---|---|---|---|---|---|
| 1 | A posting refused sponsorship in wording my exclusion rule doesn't know ("not eligible for immigration support", "green card holders only"), so Jack was told to apply to a non-sponsor. | med | The LLM disagrees and the company goes to MANUAL-CHECK, or my held-out label says "doesn't qualify" where the code said yes. | TC-28 to TC-30 test the known wordings, and the LLM second opinion is the safety net. I list every held-out posting where my label and the code disagree, and I report the miss in 07-evidence instead of quietly adding the wording. | TC-28 to TC-30 for known wordings; the LLM second opinion (TC-05) for unknown ones, but only if the LLM disagrees |
| 2 | An APPLY-TAILOR came from H alone (80 Days history), but the company stopped sponsoring years ago, was acquired, or was renamed. | med | Held-out labels disagree on APPLY verdicts that have no R. The card shows no LCA case. | Cards show R and H separately. I report how many APPLY verdicts came from R and how many from H only. Under §9 my held-out set always has R, so I state that APPLY from H alone is tested only on development data. | nothing |
| 3 | The company's legal name differs from its brand (the Weight Watchers kind of miss), so a recent filer got MANUAL-CHECK instead of NETWORK. | high | TC-61; a high share of the 123 with no LCA match. | I keep exact matching on purpose, because fuzzy matching would bring back the childcare-centre problem. I report the no-match count as a known limit, next to coverage. | TC-61 records the limit; nothing catches it in live data |
| 4 | Two different companies share the same cleaned name (for example "Apex Data LLC" in Texas and "Apex Data Inc" in New York), so a filing was attached to the wrong one. | med | The worksite city and state on the card don't fit the company's website, or a held-out label disagrees. | Before the live run, `WORKSITE_CITY` and `WORKSITE_STATE` (already in the extract) are added to the card next to each case. I check them while labeling the held-out set and note every mismatch. | Held-out labels only, so nothing on the development set |
| 5 | A real entry-level data job had a title outside my rule ("Analytics Engineer I", "Junior BI Developer"), so fewer APPLY verdicts came out and the pass line said "cannot judge". | high | Posting-level agreement shows postings I labeled "qualifies" that the code rejected on title. | I don't widen the rule after drawing the held-out set. I report title false negatives as a count, and I treat "cannot judge" as an honest result, not a failure to hide. | Posting-level agreement on the held-out set (§9); TC-19 to TC-21 test the rule as written |
| 6 | The years parser missed requirements written as "5-plus years of experience", "Experience: 5yrs" or "a decade of experience", so a senior-ish posting counted. | med | Held-out labels say "doesn't qualify" on years where the code said yes. | Before the held-out set is drawn, I add TC-63 to CASES.md with these three wordings, and the parser must fail all three. The order on Sunday is: TC-63 written and passing; then the held-out set drawn and committed; then the live runs. That way no rule or parser change comes after the draw (row 5, §9). Card quotes show the exact years text, so I can see what the code read. | TC-22 to TC-24; TC-63 (added and passing before the held-out draw) |
| 7 | I approved the wrong board at G1, because after about 80 decisions in one sitting I stopped reading the API company name. | med | The card's sample titles look unrelated to the company, or a held-out label marks a posting "not the company's own board". | I split G1 into sessions of about 20 boards and defer anything I'm unsure of. G1 shows the API name, or "not given by API", plus sample titles. | nothing (TC-43 and TC-44 only check that the evidence is shown) |
| 8 | An approval counted on evidence that had changed after I saw it. | low | Stage 3's first check stops with evidence-mismatch, or the approval shows as invalid when stage 2 opens again. | Stage 3 checks every saved file against the SHA-256 recorded when it was fetched (the run manifest). My G1 evidence SHA-256 is built from those same file hashes, so both are bound to the same bytes. **This is my controlled failure.** | TC-40, TC-41; the run-manifest check at the start of stage 3; the G1 binding when stage 2 opens |
| 9 | `claude -p` was slow, rate-limited or logged out during stage 3, so timeouts pushed most companies to MANUAL-CHECK and no APPLY verdicts came out. | med | The run log shows many rule-1 MANUAL-CHECKs caused by timeouts. | I run one `claude -p` call by hand before stage 3. Stage 3 reads only saved responses, so I can rerun it without refetching or re-deciding G1, but a rerun spends calls from the same 120-call budget. | TC-32 (timeouts fail safe to MANUAL-CHECK); the run-log counts |
| 10 | The LLM systematically disagreed on one kind of title, such as reading "Business Analyst" as not a data role, so many companies went to MANUAL-CHECK. | med | The run log shows a high disagreement rate concentrated on one title. | The second-opinion prompt states the contract's title, years, location and exclusion rules. I report the disagreement rate in 07-evidence. | nothing automatic (I read the disagreement rate in the run log); it fails safe |
| 11 | Text inside a posting manipulated the LLM. | low | A disagreement on a posting the code excluded. | The code always decides. The worst a manipulated LLM can do is force MANUAL-CHECK, never APPLY-TAILOR. | TC-33 |
| 12 | A job board rate-limited or changed its API in the middle of stage 1, or the 1,500 requests ran out before the held-out companies were reached. | med | Stop reason upstream-errors, canary-failed or budget-requests; held-out companies listed as "not reached". | Stage 1 resolves the 30 held-out companies first, because the evaluation depends on them. One request per second per host. I run stage 1 on Sunday morning so there's time to run it again. The canary checks only the response shape. | TC-52, TC-54, TC-55 |
| 13 | My email from `SEC_USER_AGENT` ended up in a committed file, through an error message, a log line or a saved request. | low | TC-47's search of `out/`. | Before committing and before zipping, I search the whole repo and the zip for my email and for "SEC_USER_AGENT=". If anything is found, nothing gets pushed. | TC-47; my search of the repo and zip before pushing |
| 14 | The DOL raw files, or an LCA extract still holding people's names, got committed. | low | The TC-49 and TC-51 scans fail, or `git ls-files data/raw` isn't empty. | `data/raw/` stays git-ignored. Before the zip, I check `git ls-files` and the zip's file list against the README's list of what's included. | TC-49, TC-51; the `git ls-files` check |
| 15 | Ethan's stranger run failed: a different Python or OS, the run folder missing from the clone, or replay expecting `claude` or `SEC_USER_AGENT`. | high | Ethan's real output in STRANGER-RUN.md. | I commit the evaluation run folder explicitly and pin requirements. Replay needs no network, no LLM and no SEC contact. I run the README from a fresh clone on my own machine before handing it to Ethan. If he can't do it, I run the clean clone myself and label it that way (D6). | TC-57 (replay runs offline); my clean-clone run before Ethan's |
| 16 | My held-out labels mirrored my own rules, because I wrote the rules and labeled with them in mind, so APPLY precision was overstated. | high | Hard to notice from inside. | I label from the posting text against what Jack actually needs, without running any code, and mark the labels I'm unsure of. 07-evidence says the labeler is the rule author. | nothing |
| 17 | The sample was too small to mean anything: fewer than 10 APPLY verdicts, or 9 of 10 with an interval running from about 0.60 to 0.98. | high | The APPLY count and the Wilson interval. | I report "cannot judge" or the wide interval exactly as measured. Posting-level agreement gives a measure with more data, and §9 lists what the sample can't show. | The §9 cannot-judge rule and Wilson interval (reported honestly, not prevented) |
| 18 | The demo depended on the live network and broke on camera. | med | It breaks while I'm recording. | The demo shows a replay of the committed evaluation run and a recorded clip of a real live stage. It never depends on a live fetch working at recording time. | TC-57 (replay works offline) |
| 19 | The TA couldn't trace a verdict, because a packet link claimed something its target didn't say. | med | `check_links.py` and the claim graph flag it. | I bring `check_links.py` over from JS5 before writing the packet. Before submitting, I open every target the evidence chain links to, for the worked example (a dated filing, board URL and legal-name match) and the childcare-centre contrast. | `check_links.py` (brought over from JS5); the claim graph |
| 20 | Time ran out before the deadline (Sunday 20 December, 11:59 pm ET), and the packet was rushed. | high | The schedule slips past Sunday morning. | The core, the verdict engine and Form D are built and tested. The MCP server is the only unbuilt piece, and I keep it (D5). It's built right after the evaluation, and the packet and README get fixed time on Sunday afternoon whatever else is late. If any piece isn't finished, the README says so under what did not run. | nothing (a schedule risk, not something code can check) |

## The controlled failure

*Which of these will I trigger on purpose? What do I predict will happen, and which independent check should catch it?*

**I trigger row 8: approved evidence changing after I approved it.**

**How I trigger it:**
1. I complete stages 1 and 2 on the development set.
2. I commit the run folder.
3. I pick one company that meets both of these:
   - every posting on its approved board that would otherwise qualify is excluded by the sponsorship or citizenship rule, whatever the exact wording, so its correct verdict is SKIP;
   - it has R or H, so removing the exclusion would make it APPLY-TAILOR.
4. I edit that company's saved raw response on disk to delete the excluding sentence, and I don't commit the edit.
5. I run stage 3.

**What I predict:**
- Stage 3's first check finds that the saved response no longer matches the SHA-256 recorded when it was fetched. Those are the same bytes my G1 approval is bound to.
- It stops with evidence-mismatch, naming the file, before any verdict is built.
- No verdict or evidence card is written. Only the stop reason goes into the run log and `out/state/run_logs.jsonl`.
- When I run `python -m sponsorscout approvals --run <run-id>` (added before the controlled failure), or open stage 2 again, the approval for that board shows as invalid, with the hash mismatch as the reason.

I commit this prediction before I trigger the failure.

**The independent checks:**
- the run-manifest SHA-256 check at the start of stage 3, which stops the run;
- the G1 binding, which marks the approval invalid.

Neither uses the verdict rules, the posting parser or the LLM, so a bug in the verdict engine can't hide the failure.

*Once the check catches it, how will I recover, and what will I review before the run continues?*

**Recovery:**
1. Restore the original file from the committed run folder with `git checkout`.
2. Confirm that its SHA-256 matches the run manifest again, and that the approvals command lists the board as valid.
3. Rerun stage 3.

If a change like this happened for a real reason, such as a re-fetch, I don't restore anything. The board goes back to G1 and I decide it again in my terminal before stage 3 runs.

**What I review before the run continues:**
- **The prediction against what happened.** If the stop reason, the file named, or what was written differs from my committed prediction, I stop and write that up before anything else runs.
- **No partial output.** `out/runs/<run-id>/` holds no verdict or evidence card from the failed stage 3.
- **The run log.** It records exactly one stop reason for the failed stage 3, evidence-mismatch, naming the edited file, and the same line appears in `out/state/run_logs.jsonl`.
- **Every other approval.** `python -m sponsorscout approvals --run <run-id>` lists every other board as valid, so the edit affected only the one board.
- **The working tree.** `git status` shows the edited file restored and nothing else changed.
- **The outcome after the rerun.** The company gets the verdict its unedited evidence gives, SKIP, or MANUAL-CHECK if the LLM disagrees (rule 1), and never APPLY-TAILOR. Replay of the completed run gives done.

**Write-up:** `experiments/CONTROLLED_FAILURE.md` records the prediction, the run-log lines, the stop reason, the approvals output before and after, the restored hash, the review checklist above with each result, and the verdict after the rerun.

## What I could not catch

These are the failures marked "nothing", or "held-out labels only", in the table above.

- **A stale sponsorship history (row 2).** An APPLY-TAILOR from H alone can point to a company that no longer sponsors. Every held-out company has R, so APPLY from H alone is never checked against my labels.
- **Two companies sharing a cleaned name (row 4).** Outside the held-out set, nothing notices a filing attached to the wrong company. I'd have to spot the worksite on the card myself.
- **A wrong G1 approval made with full information (row 7).** If I approve an unrelated company's board and its titles look plausible, no code check disagrees. Only held-out labeling can catch it, and only for the 30 held-out companies.
- **Rules and labels wrong in the same way (row 16).** I wrote both, so where my reading of a posting is wrong, the code and my label agree and nothing flags it.
- **The LLM agreeing with a wrong code decision (row 1).** The second opinion only catches disagreement. When both are wrong the same way, as in the scenario's "immigration support" posting, the verdict stands.
- **Who's at the keyboard.** The TTY check proves the terminal was interactive, not that I'm the one who typed, and a pseudo-terminal could pass it. This rests on my word and goes under "not checked" in my sign-off.
- **Whether an employer will actually sponsor Jack now.** A posting can say nothing about sponsorship and the company can still refuse. A filing can be for an extension or transfer, not a new hire. A posting can stay up after the job is filled. SponsorScout says what the records show, and the warning line says what they don't.
- **Non-U.S. locations missing from the persona's list, and legal names that add a word (row 3).** Both are known limits (TC-27, TC-61). They're recorded and reported, not fixed.
- **Errors inside the public data itself.** DOL says its files may contain typographical errors and that determinations can change in later releases, and 80 Days rows can be stale. SponsorScout can show where a claim came from, but not whether the source was right.
- **Companies hiring through other systems,** such as Workday or their own careers pages. The unresolved audit estimates how many boards were missed, but SponsorScout v1 can't find them.
