# The attack's report, word for word

Returned by the subagent at 2026-12-07T04:59:45Z (Claude Opus 5.5, model id `claude-opus-5-5`). It attacked `job_agent/approval.py` as committed in 63b7469 and the working-tree APPROVAL.md 1.1 draft. The scripts it names under `/private/tmp/...` are copied to `scripts/` beside this file. Everything below the line is its text, unchanged.

---

## Red-team report: the approval gate (`job_agent/approval.py`) against APPROVAL.md 1.1

**Setup.** Every attempt ran for real. I used temp folders outside the repo, fixed UTC clocks, and a fake `fetch_boards`. Where it mattered I used the real `fetch_fresh` with a fake `get` and a temp repo root.

- Scripts: `/private/tmp/claude-501/s/934604547478/scratchpad/rt/` (a02 to a17).
- Snippet file: `/private/tmp/claude-501/s/934604547478/scratchpad/rt/report_snippets.py`. Its top 25 lines are a prelude (`P`, `O`, `FF`, `mk`, `ok`, `forge`) that the snippets below use. `PYTHONDONTWRITEBYTECODE=1 python3 report_snippets.py` runs s1 to s12.
- I wrote nothing in the repo; `git status` still shows only APPROVAL.md modified.
- Two things appeared in the repo during my run that I did not create: `js5/eval/` (23:49) and `tools/check_approval.py` (23:57).

### REAL HOLES (most severe first)

**1. A decision that was never reviewed, dated in the future, is used (HIGH).**
- `use` never compares the record with review.json or REVIEW.md, and never checks `decided_at` against the clock or `created_at`.
- So rule 4's 24 hours can stretch to 9999, and Section 3's "tied to the page I saw" is not checked at use. The measured review time can also be faked.
- The same works with `decided_at` an hour before the proposal existed (a02).
```python
pr, f, q = mk([P(1)])        # no review(), no decide()
# decision.json: valid keys, review_page_sha256 "0"*64,
# review_started_at 9999-12-29T00:00:00Z, decided_at 9999-12-30T00:00:00Z, expires_at 9999-12-31T00:00:00Z
g.use(f, datetime(2027,6,1,tzinfo=timezone.utc), fetch_boards=FF([P(1)]), queue_root=q)  # "used"   (s1)
```

**2. Replay by copying the folder (HIGH).**
- `closed.json` is per folder, and nothing ties the folder name to `proposal_id`. A used decision copied into `p-2026-12-08T000000Z/` is used again and writes queue.v2.
- If I had deleted the queue files by hand (the rollback), the copy re-adds all the postings to a new queue.v1.
- Section 9 claims replays are refused, and the CLI regex accepts `use d-p-2026-12-08T000000Z`.
```python
pr,f,q = mk([P(1)]); ok(pr,f,[P(1)]); g.use(f,D,fetch_boards=FF([P(1)]),queue_root=q)
c = f.parent/"p-2026-12-08T000000Z"; c.mkdir(); [shutil.copy(f/n,c/n) for n in ("proposal.json","decision.json")]
g.use(c, D+timedelta(minutes=1), fetch_boards=FF([P(1)]), queue_root=q)   # "used"   (s2)
```

**3. "Not yet" forgets a change it already fetched (MEDIUM-HIGH, no forged files).**
- `check` returns not_yet as soon as any board is unverified, before it compares the boards that did answer.
- Run: posting A changed while board B answered 503. Result: not_yet, no `closed.json`, and the attempt record does not mention the change. An hour later the text is back and `use` writes the queue.
- With both boards verified, the same sequence is cancelled for good.
- Variant (real `fetch_fresh`): a board answering 200 with an empty jobs list (every posting closed) gives not_yet. The posting came back and was used.
- This breaks rule 3 and Section 4's "stays cancelled even if the text later changes back". G22's "stays open" wording conflicts with it.
```python
a,b = P(1), P(2,system="greenhouse",board="verkada",id="2"); pr,f,q = mk([a,b]); ok(pr,f,[a,b])
g.use(f,D,fetch_boards=FF([dict(a,description="Now requires TS/SCI.")],unv=[{"board":"greenhouse:verkada","why":"503"}]),queue_root=q)  # not_yet
g.use(f,D+timedelta(hours=1),fetch_boards=FF([a,b]),queue_root=q)   # used   (s3)
```

**4. A posting moves to another country without any change in `bound` (MEDIUM-HIGH, no forged files).**
- `bound` keeps only the location text. FILTER's R2 also reads Ashby `address.postalAddress` and Lever `workplaceType` + `country`.
- Ashby "Remote" with a California, US address: kept, score 70. Same text with an Ontario, Canada address: rejected. The bound postings are identical, and the real `fetch_fresh` path writes the queue (a12b).
- Lever country US to CA: score 70 to 60, and the yes was used.
- Rule 3 says "locations"; Section 2 narrowed that to the text. His Trick B is exactly this question.
```python
g.bound_posting("ashby","acme",us) == g.bound_posting("ashby","acme",ca)  # True; flt.judge: kept vs rejected   (s4)
```

**5. Duplicate ids in the fresh answer: the last copy wins (MEDIUM, board-controlled).**
- `fetch_fresh` overwrites by key. A changed copy listed first and the approved copy last: used. The reverse order: refused.
- A padded id (`"f-1 "`) is trimmed into the same key, so a "Hardware Test Automation" copy disappears silently (a06, s5).
```python
body = json.dumps({"jobs":[dict(job,id="f-1 ",title="Software Engineer 1 - Hardware Test Automation"), job]})
# fetch_fresh(["ashby:openai"], ...) keeps only the original; use passes
```

**6. Board text can hide or forge parts of REVIEW.md (MEDIUM, board-controlled).**
- Greenhouse content is unescaped twice. `&amp;lt;!-- US citizens only; TS/SCI required --&amp;gt;` becomes a raw HTML comment in the bound description and in REVIEW.md, and Markdown previews hide comments.
- Ashby lone `\r` characters reach REVIEW.md (5 such bytes in a11b). CommonMark treats them as line endings, so they end the quote, and lines like `## 2. Software Engineer, Payments` and `- **Cautions:** none` render as page structure.
- I checked the raw bytes only; I did not render the page, because no Markdown renderer is installed.
```python
c="&lt;p&gt;Build APIs.&lt;/p&gt;&lt;p&gt;&amp;lt;!-- US citizens only; TS/SCI required --&amp;gt;&lt;/p&gt;"   # s6
```

**7. The intake pause undercounts (MEDIUM, breaks rule 5).**
- `waiting_pool` counts only today's top 10 plus postings whose decision sent them back. Postings proposed or listed as waiting in undecided proposals drop out once they leave the top 10.
- Run: 20 postings were on Section 6's waiting list. The gate counted 10, did not pause, and let 10 new postings in.
- Repro: the G3 block of `a09_waiting.py`.

**8. An older yes is used after a newer no (MEDIUM).**
- `propose` proposes the postings of an undecided proposal again, so one posting can sit in two proposals.
- Approve it in P1, refuse it in P2 five minutes later, use P1: the queue is written, and `statuses` then calls the queued posting "refused". Repro: s12.

**9. A planted queue version gets carried forward (MEDIUM-LOW, needs a planted file).**
- `write_queue` copies the previous version's postings without checking where they came from.
- A hand-placed `queue.v1.json` holding an unapproved posting showed up in the gate's queue.v2.json under the new decision id and fingerprint. Repro: s8.

**10. Non-ASCII digits in times are accepted (LOW).**
- `\d` and `strptime` accept full-width and Arabic-Indic years such as "２０２６" and "٢٠٢٦", and such a record is used (s7).
- `statuses` sorts by the raw string, so an older full-width "defer" outranks a newer "refuse", and the refused, unchanged postings were proposed again (a04b).

**11. Zero-width text counts as a reason (LOW).**
- A reason of `"​"`, an escalation target of `"​⁠"` and a revocation reason of `"​"` are all recorded (a14).

### CRASHES
1. **Impossible times.**
   - `24:00:00`, `2026-02-30`, a `:60` second, or a full-width hour digit makes `strptime` raise ValueError.
   - In `use` nothing is written and no attempt is recorded.
   - `statuses` and `status_report` crash too, so one bad decision.json crashes `propose` and `gate-status` for every proposal. Section 6 says an invalid record should count as no decision and be listed.
   - Repro: s9.
2. **Odd files in the queue folder, after closing.**
   - `queue.v02.json`, `queue.v２.json` or `queue.v٢.json` gives FileNotFoundError. A malformed previous version gives KeyError.
   - Each happens after `closed.json` (by use) is written, with no queue-written.json, and `statuses` then reports the postings as "queued", so they never come back. The spec says a new decision is needed.
   - `Queue.v2.json` on this case-insensitive disk causes an infinite loop: O_EXCL keeps failing while the name regex ignores the file. I killed it after 8 s; the decision was already consumed.
   - Repro: s10 and a08.
3. **A lone surrogate from a board.**
   - `"\ud800"` in a description makes `propose` raise UnicodeEncodeError and leaves an empty proposal folder. A second `propose` in the same second is refused.
   - Any board can block proposals this way. Repro: s11.
4. **Minor (nothing written unless noted).**
   - An empty `closed.json` gives JSONDecodeError.
   - A naive clock gives TypeError.
   - Scope entries `ashby`, `ashby:Open_AI` and `workday:acme` raise ValueError or an uncaught BrokenInput, each leaving an empty folder in js5/runs.
   - `revoke` on a record without `decision_id` gives KeyError.
   - A 5000-digit integer gives ValueError (Python 3.12) in `use` and `statuses`.
   - Two decisions used in the same second: the second raises Refused (the run folder exists) and nothing is recorded.
   - A list-valued description in a hand-built proposal gives AttributeError in `review`.
   - Repro: a13 and a17.

### SPEC GAPS
- **Queued postings are never re-checked.** After posting X changes, its old text is copied into queue.v2 and v3, even after X disappears. The new text is never proposed, because X stays "queued" forever. Section 4's carry-forward clashes with rule 7's wording and rule 1's "exactly as I reviewed them" (a10).
- **Strike-through tags are dropped.** "sponsorship: `<s>not</s>` available" is bound as "not available" (a15).
- **`action` and `target.queue` are not validated.** "email-recruiters-and-apply" with queue `/etc` passes `proposal_problems`; `use` still writes only the queue (a17).

### Refusal the rules say should pass
- An id that changes only from NFD to NFC has the same fingerprint under Section 2, but the posting is looked up by its raw key. It counts as gone and the decision is cancelled for good (a14).

### NON-ISSUES (verified by running)
- All 28 whitespace, homoglyph, full-width and wrong-type variants of `approver`, `outcome` and `confirmation` were refused.
- Duplicate keys, floats and NaN were refused.
- A revoke or a cancel landing between use's check and its close was refused, with nothing written.
- `decide` dated before the review was refused.
- Canonical-form collisions come only from whitespace kinds, NFC singletons and location order; none changes the meaning.
- The CLI id regexes block path traversal.

**Summary.** The decision record's structure checks hold up against Unicode, whitespace and type tricks, and checking and closing really are one step. The real holes are in what the predicate never checks or never looks at:
- The use-time check ignores the review files, the folder identity and the clock, so a never-reviewed, future-dated or copied record still passes.
- The not-yet path throws away a change it already fetched.
- `bound` leaves out the location facts the filter actually uses.
- Duplicate ids in a board's answer, and Markdown in board text, are accepted silently.
- The waiting-list logic undercounts the intake pause and lets an older yes beat a newer no.

The serious crashes fail closed, but several happen after the decision is already closed, and the gate then reports postings as "queued" that never reached the queue.
