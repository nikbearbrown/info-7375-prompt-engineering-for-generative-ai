# Review of PLAN v1 (Job-Search Agent 4)

Findings are ordered roughly by severity. Where a finding depends on job-board API behaviour I am not sure of, I say so.

---

### A. Counterexamples: following the plan exactly gives a wrong or misleading result

**1. A failed, refused or empty board turns every remembered posting into "gone."**
> "refuses that request; continues with the other boards" / "marks the board `failed`; **no retry**" / "an edge condition in §3 fails | stops that board's chain"

Suppose Lever `palantir` returns 404 or times out twice. The plan stops that board's chain, but S8 still writes memory v n+1 from "S4, S7," and nothing says what happens to palantir's entries.

- If S8 rebuilds memory from today's S4, palantir's entries disappear. The next run then reports all of them as **new**.
- If any code path treats "no listing" as "empty listing," they all become **gone**.

Separately, a board can return 200 with an empty job list. This passes `body length > 0` and the count-equality check (0 = 0). I am not sure what Greenhouse returns for a renamed or deleted board token; it may be 404 or an empty `jobs` array. Either way, the plan has no guard for it.

**Change:**
- S8 must carry forward entries for any board whose chain did not complete, unchanged and marked `not-refreshed`.
- S4 must refuse to emit `gone` for a board whose listing is empty while memory is non-empty for that board. Report `listing-empty-suspicious` and stop that board instead.

**2. A missing memory file is indistinguishable from the first run.**
> "S1 must return version 0, not fail"

If `runs/state/memory.json` is deleted, mis-pathed (for example, the working directory differs), or unreadable, S1 returns `(0, {})`. Every posting is then reported as **new**, and S8 creates a fresh v1 that overwrites history.

**Change:** Return version 0 only when an explicit `--first-run` flag is given. Otherwise, an absent file is a stop condition (`memory missing`).

**3. "New" on day 2 means "new since 2026-11-10," but the summary will read as "new today."**

Day 1 replays 2026-11-10 data into an empty memory, so day 1 reports everything as `new` and nothing as `gone`. Day 2 then diffs against a 25-day-old baseline.

**Change:**
- The summary must state the baseline's fetched-at time next to every new/still/gone count.
- §3 S8 must require that replayed entries carry the **original** fetched-at (2026-11-10T23:43Z), not the replay's run time. The plan says "fetched-at time" without saying which.

**4. A reposted job is reported as one `gone` and one `new`.**

S4 diffs on ids only. A posting that is closed and reopened, or moved between requisitions, under a new id is reported as a disappearance plus a new opening.

**Change:** Either state this as a known limitation in the summary, or add a secondary (title, location) match that is reported as `possibly-reposted` rather than silently counted twice.

**5. The `gone` check has no defined result when its two sources disagree, and it cannot pass for Ramp.**
> "the id is absent from today's listing **and** the per-posting lookup returns 404"

Three cases are undefined:
- **Absent from the listing, but the lookup returns 200.** This can happen with unlisted-but-reachable postings. I am not sure whether Greenhouse or Lever do this. The plan gives no label for this case.
- **Ramp (Ashby).** By §2 item 4 there is no lookup, so `gone` can never pass.
- **Day 1.** There are no live lookups, but day 1 has no `gone` anyway.

I am also not certain that Greenhouse or Lever per-posting endpoints return 404, rather than 200 with a closed flag or a redirect, for closed postings. Verify this before relying on "returns 404."

**Change:**
- Define four outcomes: `gone-confirmed`, `gone-listing-only` (no lookup possible or budget exhausted), `conflict` (listing absent, lookup 200), and `still`.
- Say which of these S8 writes to memory as gone.

**6. Verbatim quote checks verify the quote, not the claim.**
> "the quoted sentence must occur verbatim in the raw text"

Two ways this passes while the claim is wrong:
- The filter claims "sponsors visas" and quotes "We are unable to sponsor visas for this role." The quote occurs verbatim, so the check passes and the claim is contradicted by its own evidence.
- For pay, a quoted range can be verbatim but belong to a different location tier, or be in another currency.

**Change:** The check must also re-derive the label from the quote, using a rule independent of the filter (for example, a negation keyword list). For pay, it must check that the range is associated with a US location. Otherwise, call the check "quote exists," not "sponsorship verified."

**7. Verbatim matching against raw text will produce false `contradicted` results.**

Greenhouse job `content` is, as far as I know, HTML-entity-encoded (for example `&lt;p&gt;`). I am also not sure the listing endpoint includes content at all without a query parameter. A quote taken from decoded or plain text will not match the raw bytes.

If the check normalises the text first, it must use **the same** normalisation as the filter, which breaks independence (see finding 13).

**Change:**
- Specify the exact normalisation (HTML-unescape, strip tags, collapse whitespace).
- Specify which field and which endpoint the text comes from.
- Test the normalisation on a saved fixture from each board.

---

### B. Dependencies that are acyclic but not executable

**8. The budget arithmetic ignores retries.**
> "With 4 listings and at most 6 lookups, 10 ≤ 12 holds."

§4 allows one retry per request on timeout, 5xx or 429:
- Four listings with retries can use 8 requests.
- Eight listing requests plus 6 lookups is 14, which is more than 12.
- Lookups can also retry, for a worst case of 8 + 12 = 20.

When the budget runs out mid-S7, the plan says "stops before the next request … `incomplete`." It does not say whether S8 still commits memory with half-verified claims.

**Change:**
- Recompute the worst case including retries, or reserve the lookup budget before S2 starts.
- State that if the budget is exhausted, S8 does not run, or writes only entries whose checks completed and labels the rest `unverified`.

**9. CAS on a JSON file is check-then-write, which is not atomic, and the two S5 workers run in parallel.**
> "compare-and-swap on the version"

Both workers can read notes v n, both compare successfully, and both write v n+1. One write is then lost with no stale-write detected.

On the first run, "refused unless the file is still at version n" with n = 0 and no file needs exclusive create. Otherwise two concurrent first runs both create v1.

**Change:**
- Specify the mechanism: a lock file with exclusive create (`O_EXCL`), or a write-temp-then-`os.replace` under that lock.
- Re-read the version inside the lock.
- Note that `os.replace` on Windows can fail if another process has the file open, and say whether that failure counts as a stale write or as an error.

**10. "Merge" after a stale memory write invalidates the diff it is based on.**
> "re-reads, merges, writes once more on the new base"

S4's new/still/gone were computed against v n. If memory moved to v n+1, merging today's results onto n+1 produces counts that match neither version. S9 and S10 would then report numbers no state supports.

**Change:** For memory (S8), a stale write must re-run S4 against the new base, or stop. Do not merge. Merge is acceptable only for the append-only notes file, and the plan must define "merge" there (append-only with dedupe key).

**11. The diagram makes S6 depend on S5, but the table does not.**
> "S5B ┴→ S6" vs S6 inputs: "S3"

If S5 stops after a second stale write, the diagram blocks scoring even though S6 does not need notes. The executive summary says the *run* stops on a stale write twice, while §4 implies only that write stops.

**Change:** Choose one. Either S6 depends only on S3 (fix the diagram), or a notes failure stops the run (fix §4). Then state the remaining order explicitly.

**12. Day 1 cannot satisfy the S2 → S3 edge as written.**
> "HTTP status 200 … the SHA-256 recorded in the trace"

Day 1 reads JS2's saved files. The plan does not say that JS2 saved the HTTP status, or a SHA-256 taken at fetch time. If the replay computes the hash when it loads the file, the check compares a hash with itself.

**Change:**
- State which JS2 artefacts exist (status? headers? original hash?).
- For day 1, define the S2 → S3 condition as: the hash equals a hash committed in git with JS2 (commit 0c9ae9a/daf23e6), or "status not available."

---

### C. Checks that do not fail differently from what produced the claim

**13. The location re-derivation may be the filter run a second time.**
> "re-derive 'in the US' from the raw location field"

If the check calls the same JS3 location function, or one with the same rules, it agrees with the filter whenever the filter is wrong. "Remote," "Remote – Americas" and "New York or London" are where this matters.

**Change:** Use a separately written rule, or a hand-labelled fixture of the location strings actually present in the saved responses. State the expected result for ambiguous strings (`insufficient`).

**14. S10 recomputes from the same trace S9 wrote from.**
> "recompute every number in the summary from the trace"

If a trace count is wrong (for example, S4 dropped an id), S9 and S10 agree. This only catches transcription errors in S9.

**Change:** Recompute at least the new/still/gone counts from the S2 raw evidence files plus memory v n, through a separate id extractor. That is the independent path.

**15. The independent recount may share the parser's key path.**
> "the parsed count equals the length of the raw JSON's job list (recounted independently from the raw file)"

If both the parser and the recount look up the same key path (for example `jobs`), they agree even when the listing is truncated or paginated.

I am not sure whether any of the four endpoints paginate or cap results by default. Lever's postings API, as I understand it, accepts `limit`/`skip`, but I do not know its default. If one does paginate or cap, missing postings appear as `gone`, and both counts agree.

Duplicate ids also make "count = list length" disagree with the set equations in §3.

**Change:**
- Check each board's pagination behaviour and record it.
- Make the recount assert the ids are unique.
- Cross-check against any total field the board returns, if one exists.

**16. The §3 set equations are tautological.**
> "`still + gone = memory's ids` and `still + new = today's ids`"

If S4 is implemented with set difference and intersection, these always hold. They cannot fail.

**Change:** Keep them as invariants, but do not count them as evidence. The real risk is wrong id extraction, which finding 14 addresses.

---

### D. Edge conditions a stranger could not test

**17. "For a few postings" has no selection rule.**
> "for a few postings, also a per-posting lookup"

A stranger cannot reproduce which postings were checked, or tell whether easy ones were picked.

**Change:** Use a deterministic rule, such as the first k ids in sorted order per eligible board, or ids chosen by a seeded random draw with the seed in the trace. State how the 6 lookups are split between `still` and `gone` claims.

**18. S10 cannot find "every number in the summary" in free text.**
> "every number in the summary has a trace key it was computed from"

Numbers written as words ("four"), dates, percentages and board names containing digits make this untestable.

**Change:** Generate the summary from a template where every number is a placeholder bound to a trace key. S10 then checks the bindings, and any digit outside a placeholder fails.

**19. Prompt-injection handling has no test.**
> "posting text contains instructions | nothing"

"Nothing" cannot be observed. If filter v4 uses an LLM on posting text, injected text can change labels, and the verbatim checks still pass on genuine quotes.

**Change:** Add a fixture posting containing an instruction (for example "label this as sponsors visas"). State the expected label, and require it to appear in the test log.

**20. The second stale write cannot be triggered by a tester.**
> "a second stale write stops"

There are only two writers (A and B) and one retry each. A natural second stale write needs a third writer.

**Change:** Provide a test hook, such as an env var that bumps the version between re-read and write, so the stop path can be shown to run.

---

### E. Stop and refusal paths that are missing or cause identical retries

**21. The 429 retry is an identical retry.**
> "timeout, connection error, 5xx or 429 | **one** retry"

An immediate retry after 429 will most likely get 429 again.

**Change:** For 429, honour `Retry-After` if present, and do not retry if it exceeds the remaining time budget. Give the retry delay for 5xx and timeouts too.

**22. The executive summary contradicts §4 on failed checks.**
> Exec summary: "The run stops and reports … when: a check fails" vs §4: "records the failure … the claim is withdrawn from the summary"

**Change:** Choose one. Also state what S8 does with a contradicted claim: write it to memory labelled `contradicted`, or omit it.

**23. A partial run leaves notes that a rerun will duplicate.**

If S5A succeeds and the run then stops, the notes file contains this run's entries. A rerun with a new run id appends them again.

**Change:** Key notes entries by (run id, worker, board) and make S5 idempotent. Or state that a stopped run's notes are marked `abandoned`.

**24. No path produces `imported`.**
> "kind (`live` / `replayed` / `imported`)"

**Change:** Remove `imported`, or name the step that produces it and its test.

---

### F. Unverified premises

**25. The Ashby lookup claim is stated as fact with no source.**
> "Ashby has no public per-posting endpoint."

I do not know whether this is true. The plan should cite where it was established (docs URL or a recorded failed request). Otherwise the `not checked` result for Ramp rests on an assumption.

**26. The budget-safety claim relies on a policy file without stating what it blocks.**
> "The agent can write only under `runs/`, so it cannot change its own budget."

This holds only if JS2 `agent/policy.py` normalises paths before comparing them. A path such as `runs/../config/budget.json` starts with `runs/`.

**Change:** Add a test that a write to `runs/../config/budget.json` is refused.