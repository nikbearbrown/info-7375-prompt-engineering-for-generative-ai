# The demo's narration

The text the student sent on 2026-12-18, beat by beat, as sent: nothing here is edited. The student recorded it in their own voice the same day, and the demo plays their recording; where it differs from this text is listed at the end ([README.md](README.md), "The narration").

## B0 · Fine Print · a demo

> Hi, I’m Suketh Reddy Produtoor, and this is my Fine Print demo.

## B1 · 1 · A fresh clone from GitHub

> Fine Print reads new-grad machine learning postings for Alex Morgan, a fictional F-1 student. Claude reads each posting and picks actions from a fixed menu. The code applies my rules to decide whether a posting is worth a look, ruled out or needs a person. A posting reaches the shortlist after I approve it at the gate. In this fresh GitHub clone of the pushed commit, all 454 tests pass offline without Claude.

## B2 · 2 · The loop · fineprint/loop.py

> In loop.py, read_posting handles one posting at a time. Each turn, the code builds a prompt with the posting, unresolved categories, what happened to the last reply’s actions and the remaining budget. It calls Claude once, parses the reply, checks each action before running it and writes the turn to the trace. The loop allows up to four model calls per posting. The six exits are resolved, escalated, budget-exhausted, model-error, refused and call-failed. It refuses finish while any category is unresolved.

## B3 · 3 · The tools and their policy · fineprint/tools.py, fineprint/policy.py

> The five actions are record, abstain, lookup, escalate and finish. Every record must quote the posting word for word. A reply with a field like “meets” or “outcome” fails validation. The policy refuses actions outside the menu and rejects finish while a category is unresolved. It allows one lookup per posting, with my approval, at that posting’s own Greenhouse address.

## B4 · 4 · Replay from the public files · SIMULATED

> I use three constructed postings and their constructed replies to exercise the same run code without a model call. Replay rebuilds each prompt, checks its SHA-256 against the saved hash and reproduces the decisions. For S1, the loop rejects a deliberately wrong quote and accepts the correction on the next turn. This checks replay from the public files. Accuracy on real postings needs separate evidence.

## B5 · 5 · The held-out result · with the evidence bundle

> I keep the 141-file evidence bundle on my computer because it contains employers’ full posting text. It includes raw board responses, the labelling page and saved prompts with replies. On 15 December, Fine Print read 30 held-out postings once with frozen prompt fp-3. Replay reproduces all 30 decisions from those replies without a model call. Under my Rule 10, agreement failed at 17 out of 19, with 18 needed. Both misses went to “needs a person”. The report shows zero false exclusions against the reference labels and zero accepted misquotes. The checks caught all six planted faults on real postings.

## B6 · 6 · The controlled failure · PLANTED

> I predicted an exact quote could be misread. The loop and checks processed a planted reply marking a synthetic posting’s “Nice to have” line as required. CF1, fixed beforehand, caught the false exclusion. I approved adding “nice to have” to Rule 3. The rerun flags it and returns “worth a look”.

## B7 · 7 · The human gate · fineprint/gate.py

> Gate.py names me as sole approver. Each page holds up to eight postings and expires after 24 hours. Shortlisting needs an open-status check within six hours. Review prints the page and its SHA-256. Gate-decide binds the receipt to those bytes and rejects the old fingerprint if the page changes. On 17 December, I ran both commands on all four pages. The gate accepted all four decisions and shortlisted nine postings. I later withdrew L01, leaving eight. All 19 gate tests pass, including the changed fingerprint, wrong approver name and 24-hour boundary.

## B8 · Fine Print · the end

> The held-out run failed on agreement. The test set is small, and I used assisted reference labels. I’m deferring live use and keeping Fine Print as an offline course prototype. I’ll review that decision on 15 January 2027.

## The cards

The student's line for both cards, as sent: "For the synthesised cut, replace the authorship line on both cards with:"

> Fine Print by Suketh Reddy Produtoor. Narration read by a synthesised voice (Kokoro am_eric).

The first cut carried that line. The demo now plays the student's own recording, so both cards carry its first sentence only; the student sent no replacement for the second ([README.md](README.md), "The cards").

## Where the recording differs from this text

Claude Code transcribed the student's recording with two speech models, `small.en` and `base`, and compared both transcripts with this text. Where they differ from it, it scored the text's wording against the alternatives with both models. The times are in the finished demo; [voice.json](voice.json) gives each cut's place in the recording.

### Cut

| Beat | The recording | The text | In the demo |
|---|---|---|---|
| B2 | "Each turn, the c-, the code builds" | "Each turn, the code builds" | "Each turn, the code builds" |
| B3 | "and rejects finish by a category is unresolved." | "and rejects finish while a category is unresolved." | The clause is cut, so the sentence ends at "outside the menu". B2 already says the loop refuses finish while any category is unresolved |
| B5 | "the labelling page and shared prompts with replies" | "the labelling page and saved prompts with replies" | "the labelling page and prompts with replies": "shared" would say the prompts were shared |
| B5 | "Replay produce, reproduces" | "Replay reproduces" | "Replay reproduces" |
| B8 | "The held-out run failed an agreement, I mean, failed on agreement." | "The held-out run failed on agreement." | "The held-out run failed on agreement." |

### Left in

Both models' wording scores favour the recording's words here, and at least one model's transcript has them. Each is inside a sentence that a cut would break.

| Beat | At | The recording | The text |
|---|---|---|---|
| B1 | 0:08 | "for Alex Morgan, fictional F-1 student" | "for Alex Morgan, a fictional F-1 student" |
| B2 | 0:46 | "passes the reply" | "parses the reply" |
| B4 | 1:43 | "reproduces the decision" | "reproduces the decisions" |
| B4 | 1:47 | "a deliberately wrong code" | "a deliberately wrong quote" |
| B7 | 3:36 | "wrong approval name" | "wrong approver name" |
| B8 | 3:46 | "I am deferring live use and keep Fine Print" | "I’m deferring live use and keeping Fine Print" |
| B8 | 3:51 | "I will review" | "I’ll review" |

### In doubt

Here the two models disagree with each other:

| Beat | At | The text | What the models hear |
|---|---|---|---|
| B5 | 2:26 | "needs a person" | "need a person" or "meet a person" |
| B6 | 2:49 | "CF1, fixed beforehand, caught" | "CF1 fixer beforehand" or "CF1 fixture beforehand" |
| B7 | 3:06 | "expires after 24 hours" | The scores favour 24 (`base`) and 25 (`small.en`); `small.en`'s transcript has "1 hours" |

A speech model can write another word where a word is said in a way it is less used to: in B3, where the text says "must quote the posting", one model writes "quote" and the other "code". So some of these may be the text's word, said differently. Before approving the cut, the student was given the times of four of these places: "passes", "24 hours", "approval" and "keep".
