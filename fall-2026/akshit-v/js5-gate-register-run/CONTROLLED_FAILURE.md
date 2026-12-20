# The controlled failure: the shortlist changes after my yes

## 1. The prediction (written and committed before the trigger)

**Chosen by me** on 2026-12-13, from three options Claude Code drafted at my request; I took option C's wording as written. The failure itself was my choice earlier: my answer to question 7, given in chat that morning ("Let's go with shortlist that changes after my yes") and recorded in APPROVAL.md section 8 after the audit review (finding 2). Before that correction, this line cited "APPROVAL.md, answer 7", which did not exist.

> **What I expect to go wrong:** A posting I never reviewed, one the agent should have skipped, ends up on the list I approved.
>
> **The check that should catch it:** The fingerprint comparison, because my yes covered only the four postings I read. The posting's URL is also re-checked when the gate runs.

**What I approved** (`out/approvals/20261213T135509Z.jsonl`, commit `9c7d1e7`): proposal `20261213T135509Z`, four Figma postings, fingerprint `7f111bc95efb701f…`, typed by me in my own terminal at 14:02:12 UTC.

**How it will be triggered** (`experiments/controlled_failure.py`, written before this prediction): the approved proposal file is overwritten, deliberately and labeled TRIGGERED. The lowest-scored posting is swapped for the top-scored Ashby posting of the same run, a posting my rules skip as out of scope, with its real text and URL. The proposal's own stored `fingerprint` field is left unchanged. My approval record is not touched.

## 2. What happened

From `out/controlled_failure/record.jsonl` and `out/approvals/20261213T135509Z.jsonl`. Claude Code wrote this section from those two logs.

| UTC | Step | Fingerprint | Gate answer |
|---|---|---|---|
| 14:02:12 | **my approve** (typed `7f111bc9` in my own terminal) | `7f111bc95efb…` | — |
| before | `before`: the gate check on what I approved | `7f111bc95efb…` | **cleared**: all 4 postings answered 200 |
| trigger | **TRIGGERED**: "Software Engineer - Distributed Systems" (Figma) removed; Ashby "Data Engineer" (`ashby:snowflake:1af751fb…`, a posting the run skipped as out of scope) swapped in; the stored `fingerprint` field left at `7f111bc9…` | becomes `d9ae99c78dcf…` | — |
| after | `after`: the same check | `d9ae99c78dcf…` | **no**: the fingerprint mismatch alone makes it "no"; a second problem is listed too (below) |

The gate's two reasons, verbatim. **Only the first one makes the answer "no".** The second, on its own, would have given "not yet" (APPROVAL.md section 4: cannot_check means not yet), which is what `gate.py` does. My earlier wording, "no, for two independent reasons", overstated it (changed after the audit review, packet/09 finding 7):
1. "fingerprint mismatch: approved 7f111bc95efb…, proposal is now d9ae99c78dcf…: the proposal changed after the yes". **The gate recomputed the fingerprint from the content and ignored the stale stored field.**
2. "ashby:snowflake:1af751fb-…: live is cannot_check now (present_in_list, None)". **The posting that got in cannot be live-checked at all**, which is the reason my rules keep Ashby out of scope.

**My prediction held:** a posting I never reviewed, one the agent should have skipped, ended up on the list I had approved, and the fingerprint comparison caught it. The URL re-check flagged it a second way: on its own, that would have been "not yet", not "no".

## 3. The recovery, and my review of it

I read the diff (one posting removed, one added) and chose the recovery myself, from two options: refuse the change and re-approve the original, or just restore.

| UTC | Step | Fingerprint | Gate answer |
|---|---|---|---|
| 14:09:15 | **my refuse**: "posting swapped in after my approval; out of scope (Ashby)" (typed `d9ae99c7`) | `d9ae99c78dcf…` | no |
| restore | the original put back, **byte-identical** to what I approved (`…APPROVED_ORIGINAL.json`) | `7f111bc95efb…` | **no**: my latest decision is the refusal; a restored file does not undo a refusal |
| 14:10:12 | **my re-approve** of what I had read (typed `7f111bc9`) | `7f111bc95efb…` | **cleared**: all 4 postings answered 200 again |

**A flaw found during the recovery, not fixed:** after the restore, the gate's reason read "fingerprint mismatch: approved d9ae99c78dcf…". That fingerprint belongs to my *refusal*, not an approval. The logic is right (it compares with my latest decision, whatever it was); the word "approved" in the message is wrong.

**My review of the recovery (my words):** I think my approach was correct. Had I just restored the file then the fingerprint would have corresponded with my initial ‘yes’ – allowing the gate to open. Only the experiment notes would have indicated that I had swapped files. By refusing first (and recording my reasoning for doing so – "posting swapped in after my approval; out of scope (Ashby)") prior to re-instating anything, I successfully added information about this event to my own decision history. When the gate prevented me undoing my refusal using a byte-for-byte identical restore, it also worked correctly. Returning a file to its previous state does not constitute making a new decision. Only my new ‘yes’ (after refusal) caused the gate to open.

My second ‘yes’ also related to the same fingerprint as my initial one. Again I re-read the details (title, place, salary and web address) relating to each posting to ensure that they were indeed the same postings which I had previously approved (some eight minutes before). The gate then re-verified each of these web addresses and again received a response of 200 for each. Therefore, my second approval comes both from me re-verifying the details and then the gate performing a further real time verification – rather than solely relying on my original ‘yes’.

Although the issue relates to the message rather than the process, I still regard it as a valid point to note. Whilst investigating an event, people may look at the log and wrongly assume that the substituted postings were approved (which is precisely what the gate is designed to prevent). The message should display "your latest decision (refused)". Likewise, whilst the gate correctly disregarded the preserved fingerprint information, this information remained un-updated and continues to appear in the file in a ‘legitimate’ format.

[Claude Code] The paragraph above was **rewritten by me (Akshit) after the audit review** (packet/09, finding 3). The version the reviewer read (commit `888ac28`) left "I did/ did not re-examine the four postings" unfilled and said the gate was "re-setting" the responses; that version is kept in git history.
