# Build 5 report: the "prefers" vs "requires" pair

Date: 2026-12-16. Built by Claude Code. Nothing is staged or committed.

The expected outcomes are in tests/expected/prefers_requires_cases.md (R1 to R6), committed in FINAL-CP38 before this build. This build adds one tool and one test file. It changes no shared code and no .md file except this report. It ran no real step of the pair: not the R1 check, the rules, the judge chats or the report.

This report contains no sealed id, title or posting text. The only posting named is row 31 (greenhouse:stripe 8204227), which is JS3 development data, and its constructed twin.

## What changed, file by file

### tools/pair.py (new)

A tool outside the agent with six commands: `check` (R1), `rules` (R3), `prep NAME` and `save NAME` (R4, R5), `report` (R6) and `rebuild`. NAME is `row31` or `twin-constructed`.

It reuses existing functions unchanged:
- From tools/eval_final.py: `require_committed`, `persona`, `rules_fields`, `block`, `read_prompt`, `build_prompt`, `check_reply_text` (judge-v2 with D6's rule), `write_new` (create-only), and the constants `MAPPED`, `CONDITIONS`, `CHECKER_RULE`.
- From tools/label_view.py: `check_final_seal` and the cleaning functions.
- From tools/filter_run.py: `read_sealed` and `read_checked_corpus`.
- From agent/filter.py: `judge` with `V2_OPTIONS`.

It writes only under eval/pair/. That keeps eval/judge_replies/ and eval/final/ untouched, so eval_final.py's own reply listing and both of its rebuilds are unaffected.

How each part works, and why:

- **Which copy of row 31.** Row 31 is read from the 2026-10-25 file the twin was built from (`../js1-contract-and-watch/evidence/stripe_jobs_content_true_2026-10-25.json`), as you decided. Every corpus file is first checked against vault/corpus_manifest.tsv. Then only the one posting with that board and id is taken from that file. `check` also finds the latest corpus copy of row 31 (FILTER.md §3) and writes one line saying whether its title, location and text are the same as the copy used: `yes` or `no`.
- **The twin.** It must be committed and unchanged. It must also hash to the SHA-256 that eval_set.md records for E12 (pinned in the code as `d62c1777…`). Its single job's id is read from the file.
- **Sealed sets first.** Before any posting is read, row 31's board and id are checked against both sealed sets, with every rank recomputed by `read_sealed`. The twin's own id is checked as soon as its file is read, before anything else in it is used. A hit refuses with one fixed line that names no id.
- **Refusal order.** Every command checks, in this order:
  1. its arguments and the name;
  2. for save only, the `--from-file` read;
  3. the sealed set's hash;
  4. the committed files its step needs, as a chain:
     - check needs hand_verdicts.tsv, the twin and the judge prompt;
     - rules adds check.txt;
     - prep and save add rules.tsv;
     - report adds every reply file;
  5. the hand file's shape;
  6. its own existing output.

  Only after all of these does it read the sealed sets, the twin and the corpus.
- **R1 comparison.**
  - Title and location are compared whole. The cleaned texts (label_view's cleaning) are compared word by word with `difflib`, with 8 words of context.
  - It passes only when title and location are the same and the texts differ in exactly one span. That span's row 31 side must contain "prefer" and its twin side "requir", in any case (your change 2).
  - Other job fields that differ (for example `id`) are listed by name only, marked as read by no verdict.
  - On failure, every difference is printed and nothing is written.
- **One text everywhere.** Each member's rules text must equal label_view's text, as eval_final's `same_text` requires, or the command refuses.
- **What the judge sees (R5).** The block is `eval_final.block` of label_view's title, location and text only, so no id, URL or "constructed" key can reach the judge. The constructed label lives in the name `twin-constructed`, the file names, the records (`"constructed": true`) and the report.
- **The "construct" guard (my addition; approved by you on 2026-12-16 after the build).** The Step 1 plan said a twin whose content carries "constructed" is caught. The mechanism I chose:
  - `check` refuses if the twin's title, location or text contains "construct" (any case) more often than row 31's.
  - `prep` reruns the whole R1 comparison and this guard on the exact text it is about to copy, and copies nothing if either fails.

  Comparing the twin's count with row 31's, instead of banning the word outright, means a real posting that happens to say "construction" does not trip it. The guard matters because a marker inside the changed span (for example "Required (constructed)") is still one span and would pass the span rule alone. You approved it as built: R5 enforced in code rather than by reading.
- **rules.** Writes the columns name, constructed, verdict, mapped, failed and missing. It does not write C4's reason text, as agreed.
- **prep and save.** They follow eval_final's rules exactly:
  - An empty reply is refused, and so is a pasted prompt.
  - `--retry` is allowed only after an invalid first reply, and there is no third attempt.
  - After a failed retry, `NAME_abstained.json` is written.
  - Each record holds the name, constructed, the source file and its SHA-256, the attempt, the model and chat statement as you typed them, the prompt's version and SHA-256, the time, the reply's SHA-256, the checker result and rule, the verdict and the problems.
  - prep prints only the name, the set, the prompt version and the character count. save prints the paths, the byte count and the checker's word. Neither prints a reply.
- **report.** It is deterministic and contains no timestamp:
  - The table has the columns posting, my verdict, rules (failed), judge and full. "Full" is the judge's verdict when its reply is valid, otherwise the rules' verdict; it shows "(retry)" or "invalid (abstained)" where they apply.
  - It includes the agreed limits paragraph word for word.
  - It lists the model and checker for each reply, and the SHA-256 of each input file in the folder.
  - It refuses while either name has neither a valid reply nor an abstention.
- **rebuild.** Your change 3: it rebuilds the report from the committed eval/pair/ files and compares it byte for byte with report.md. It prints `identical: eval/pair/report.md`, or `differs: …` with exit code 1, and writes nothing.

### tests/test_pair.py (new)

Six tests, one per case, each with a part that works and a part that must refuse or be caught.

- Each test builds its own project folder in a temporary directory:
  - constructed sealed sets (from test_label_view's Fixture);
  - a constructed development posting in two corpus files (an older one the twin is built from, and a later one);
  - a twin file, a manifest and the sealed-set hash;
  - copies of the persona and the judge prompt;
  - a hand file and a temporary git repository.
- No test reads the real vault, corpus or replies, or touches the clipboard.
- An audit hook checks that sealed refusals happen before any corpus file is opened.
- Without git, the tests skip and say why.

As an extra check, I made 14 deliberate faults in a copy of pair.py and ran the tests against each. All 14 were caught, and the file was restored byte for byte. The faults removed:
- either sealed check;
- the case-insensitive match;
- the construct guard;
- prep's second comparison;
- the hash pin;
- the same-text check;
- the hand-file commit check;
- the retry mark;
- the rebuild comparison;
- the abstention fallback;
- the third-attempt refusal;
- the one-change rule.

The last fault made the tool use the wrong corpus file.

### No other file changed

agent/, the other tools, the existing tests and every .md file except this report are unchanged.

## Case to test

| Case | Test | Works | Refused or caught |
|---|---|---|---|
| R1 | `test_R1_the_pair` | One span, Preferred to Required. check.txt names the older file and both SHA-256s, lists `id` as the only other differing field, and says `yes` for the latest copy. A later copy with different text gives `no`, and the older copy is still used. Lowercase "preferred" against uppercase "REQUIRED" passes. | Row id in the final's set, row id in JS3's set, or twin id in the final's set: one fixed line with no id, no corpus file opened. A second change prints both and writes nothing. A span that is not prefer/requir is refused. A twin hash mismatch is refused before the corpus is read. |
| R2 | `test_R2_hand_verdicts_written_first` | The report reads `worth` and `not_worth` from the committed hand file. | Hand file not committed. Hand file changed after its commit (caught at prep). A missing name, a bad verdict, or no header. |
| R3 | `test_R3_the_rules` | rules.tsv shows both members not_relevant, failed C4, nothing missing. | check.txt not committed. The rules' text differing from label_view's. |
| R4 | `test_R4_the_judge` | A valid reply is saved byte for byte, with the full record. An invalid reply followed by a valid retry is accepted. Two invalid replies record an abstention. | A second chat or an overwrite after a valid reply. A third attempt (both save and prep). A pasted prompt. A retry with no first reply. An empty reply. An unknown name. A `--from-file` that does not exist. A changed prompt. Saving before rules.tsv is committed. |
| R5 | `test_R5_what_the_judge_sees` | The twin's copied prompt equals row 31's with "Preferred Qualifications" swapped for "Required Qualifications". It holds no "construct" in any case, no id, no URL, no department and no date, and it equals `build_prompt` over label_view's cleaned block. | A twin whose span reads "Required (constructed)": check refuses, and prep refuses and copies nothing even with a check.txt committed. |
| R6 | `test_R6_the_report` | The exact table rows, including "(retry)". The limits paragraph, the model and checker line, the input SHA-256s, and no timestamp. rebuild prints identical and writes nothing. An abstention falls back to the rules. | Report with no replies, with a retry pending, or with a retry uncommitted. A second report (no overwrite). rebuild after report.md is edited says differs. rebuild with no report is refused. |

## Test counts

| Interpreter | Before (Step 0) | After |
|---|---|---|
| python3.11 3.11.16 | 743, OK | 749, OK |
| python3.12 3.12.16 | 743, OK | 749, OK |
| python3.13 3.13.17 | 743, OK | 749, OK |
| python3.16 3.16.0a1 | 743, OK | 749, OK |

The last three lines on each, after the build (`<python> -B -m unittest discover -s tests`):

```text
== python3.11 3.11.16
Ran 749 tests in 27.514s

OK
== python3.12 3.12.16
Ran 749 tests in 28.254s

OK
== python3.13 3.13.17
Ran 749 tests in 27.727s

OK
== python3.16 3.16.0a1
Ran 749 tests in 27.115s

OK
```

## On the real repo

These are the only commands I ran on the real files. eval/pair/ did not exist before or after them.

```text
$ python3.13 -B tools/eval_final.py rebuild
rebuild mode: plain (committed files in this folder only; trusts the checker results saved with each reply)
identical: eval/final/report.md, eval/final/judge_set.tsv
[exit 0]
$ python3.13 -B tools/eval_final.py rebuild --from-corpus
rebuild mode: from corpus (recomputes the rules from the corpus and re-checks every reply against its posting, then the report)
identical: eval/final/report.md, eval/final/rules.tsv, every reply's checker result, eval/final/judge_set.tsv
[exit 0]
$ python3.13 -B tools/pair.py check
refused: eval/pair/hand_verdicts.tsv is not committed, or differs from its commit (git); the pair's steps run on committed files, in order
[exit 1]
$ python3.13 -B tools/pair.py rules
refused: eval/pair/hand_verdicts.tsv is not committed, or differs from its commit (git); the pair's steps run on committed files, in order
[exit 1]
$ python3.13 -B tools/pair.py prep row32
refused: the name must be row31 or twin-constructed
[exit 1]
$ python3.13 -B tools/pair.py save row31 --model Sonnet-5.5 --chat x --from-file /nonexistent
refused: cannot read --from-file (FileNotFoundError)
[exit 1]
$ python3.13 -B tools/pair.py report
refused: eval/pair/hand_verdicts.tsv is not committed, or differs from its commit (git); the pair's steps run on committed files, in order
[exit 1]
$ python3.13 -B tools/pair.py rebuild
refused: cannot read eval/pair/report.md (FileNotFoundError); nothing to compare
[exit 1]
```

Each refusal comes before any posting is read. The only file opened before them is vault/final_heldout_ids.tsv, and only to hash it. The exception is prep with an unknown name, which refuses before even that.

## What you run next, in order

Run every command from final-project. Commit after each numbered step. The commit labels are only suggestions; number them as you like. First commit this build (tools/pair.py, tests/test_pair.py and this report), after running the tests yourself.

**1. Your hand verdicts.** Write eval/pair/hand_verdicts.tsv by hand, tab-separated, ending with a newline:

```text
name	verdict
row31	worth
twin-constructed	not_worth
```

```bash
git add eval/pair/hand_verdicts.tsv && git commit -m "FINAL-CP40: hand verdicts for the prefers/requires pair, before any step"
```

**2. The R1 check.** Read what it prints. If it refuses, nothing is written: stop and tell me what it printed.

```bash
python3.13 -B tools/pair.py check
```

```bash
git add eval/pair/check.txt && git commit -m "FINAL-CP41: R1 check of the prefers/requires pair"
```

**3. The rules.**

```bash
python3.13 -B tools/pair.py rules
```

```bash
git add eval/pair/rules.tsv && git commit -m "FINAL-CP42: FILTER v2 on the pair"
```

**4. Judge chat for row31.** Open a new, fresh incognito chat with Sonnet-5.5. Copy the prompt to the clipboard:

```bash
python3.13 -B tools/pair.py prep row31
```

Paste it as the only message. Copy Claude's whole reply to the clipboard, then save it (word `--chat` as you did in the sealed run):

```bash
python3.13 -B tools/pair.py save row31 --model Sonnet-5.5 --chat "fresh Incognito chat, prompt pasted by hand, reply copied by hand"
```

```bash
git add eval/pair/replies && git commit -m "FINAL-CP43: judge reply for row31"
```

**5. Judge chat for twin-constructed,** in its own new fresh incognito chat. Never reuse row31's chat.

```bash
python3.13 -B tools/pair.py prep twin-constructed
```

```bash
python3.13 -B tools/pair.py save twin-constructed --model Sonnet-5.5 --chat "fresh Incognito chat, prompt pasted by hand, reply copied by hand"
```

```bash
git add eval/pair/replies && git commit -m "FINAL-CP44: judge reply for twin-constructed"
```

If save prints `checker: invalid`, use the one retry for that name in a new fresh chat: run `prep NAME` again, then `save NAME ... --retry`, then commit. If the retry is also invalid, save records the abstention, and the report falls back to the rules' verdict.

**6. The report.**

```bash
python3.13 -B tools/pair.py report
```

```bash
git add eval/pair/report.md && git commit -m "FINAL-CP45: prefers/requires pair report"
```

**7. Optional checks after the commit.** These write nothing.

```bash
python3.13 -B tools/pair.py rebuild
```

```bash
python3.13 -B tools/eval_final.py rebuild
```

```bash
python3.13 -B tools/eval_final.py rebuild --from-corpus
```

## What your cases did not cover

These are points where I followed the agreed plan or eval_final's existing behaviour:

- **The model name.** It is recorded as typed and cannot be checked against the sealed run's records, because that would mean reading eval/judge_replies/.
- **The `--chat` wording.** It is free text, as in eval_final.
- **Words of row 31 in check.txt.** check.txt and check's printed output hold up to 8 words of row 31's text on each side of the change, plus the changed words. Row 31 is development data, so this is allowed, but they are posting words inside a committed file.
- **The construct guard.** It is my mechanism for the R5 "caught" case, described above. It was not in the cases or the Step 1 plan; you approved it as built after the build.
- **Persona changes.** The committed chain does not include resume_persona.json. Its own check (`load_checked_persona`) runs, but a persona changed between rules and save would not be caught as uncommitted. eval_final behaves the same way.
- **An invalid reply in the report.** The report counts a member's result only from its valid reply or its abstention. A first invalid reply with no retry yet blocks the report; it is not shown as a result.

## What I did not check

- **The real pair.** By your instruction I did not run any real step. So these are unverified:
  - whether row 31 and the twin differ in exactly one span;
  - whether the rules really reject both on C4;
  - which other job fields check will list;
  - what the latest-copy line will say.

  The tests show the code handles each outcome. They do not show which outcome the real files give.
- **The clipboard.** pbcopy and pbpaste were never called. Tests inject copy and paste functions, and the save tests use `--from-file`.
- **Other commands.** I did not run `scripts/validate_course.py` or any other command on the real repo beyond those listed above.
- **Sealed and other files.** I did not open eval/judge_replies/, eval/final/, vault/final_labels.tsv, the sealed id files' contents, the corpus files, or anything under ~/final-vault/.
- **Coverage tools.** I did not measure line coverage.

## git status --short .

```text
?? review/build5_pair_prompt_2026-12-16.md
?? review/build5_pair_report_2026-12-16.md
?? tests/test_pair.py
?? tools/pair.py
```
