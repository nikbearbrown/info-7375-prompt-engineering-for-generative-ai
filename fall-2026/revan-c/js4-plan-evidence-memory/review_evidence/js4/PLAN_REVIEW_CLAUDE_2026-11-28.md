# First review of PLAN.md v1 — Claude (Opus 5.5), 2026-11-28

**Reviewed:** `PLAN.md` at commit `5c89148` (2026-11-28 22:19:37 -0500). The frozen copy `review_evidence/js4/PLAN_v1.md` is byte-identical; Revan checked it with `cmp`.
**Reviewer:** Claude, acting as first reviewer in a Claude Code session. Nothing in JS4 had been built or run when I wrote this.
**Status of every finding:** these are unverified criticisms. Revan decides for each one whether to verify, accept, modify, or reject it, and records that in PLAN.md §10. I am not proposing a counterexample for §10 myself. The plan says it must come from a real review finding, and Revan should pick it from the findings below after checking them.

I checked facts with read-only Python over the saved snapshot `evidence/js2/2026-11-10T06-33-08Z_*.body`, and with `grep` over the repo. A command to reproduce each fact follows its finding.

---

## Major

### R1. A two-watcher order can break the plan's own "no partial day" rule (§3, §5, §8)

§5 says: *"If any board fails, no day-level memory update is approved."* §2–§3 give each watcher its own S6→S7 (propose, then commit). The only join they name is "S7 must finish for both watchers **before S8**." Nothing makes W-GH wait for W-LV's S2–S5 before W-GH's own S7.

**Concrete interleaving:** on day 2, W-GH fetches klaviyo and duolingo (both 200), checks its claims, and commits memory version *n+1*. Then W-LV's patchmypc GET fails (timeout or 5xx). The run is correctly `incomplete`. But memory now holds day-2 facts for the two Greenhouse boards and day-1 facts for Lever, which is the partial day the plan says it forbids. Every edge in this order respects the graph, so the graph allows a run that the stop rule prohibits.

**Decision needed (Revan):** either
(a) add a join so that both watchers' S5 must pass before **any** S7, which keeps "no partial day"; or
(b) keep per-watcher commits and change §5 to make memory per-board. Each board's records then carry their own observation time, and the diff reports a failed board as `unknown` rather than `gone`.
Under (a), the stale-write premortem still happens: both watchers read version *n* during S6, before the join.

### R2. The stale-write recovery is a back-edge in a graph called acyclic (§3)

§3 argues the graph is acyclic because "every edge moves forward by step number." Its own recovery path, *"W-LV must re-read version 1, recompute its operations … and propose once more"*, goes from S7 back to S6. As written, the graph has a cycle S6→S7→S6. The plan bounds it at one extra attempt, so it terminates, but the acyclicity argument as stated is not true.

**Suggested fix:** unroll the retry into separate nodes, S6′ (re-read and re-propose) and S7′ (second commit), which exist only after a rejection. Then the graph really is acyclic, and its executability depends on a stated bound: at most one S6′ per watcher. This is also a direct answer to the assignment's "acyclic is not the same as runnable."

### R3. The S1→S3 hash condition can't be tested as written (§4)

S1→S3 requires that each seeded file's *"SHA-256 matches the recorded hash."* The JS2 trace `runs/js2/2026-11-10T06-33-08Z_normal.json` records no hash. Its board entries have `raw_path` and `raw_bytes` only. So no recorded SHA-256 exists to compare against.

**Options:** compare against the **git blob** of each body in the JS2 commit that added it (`d7f1508`). That record already exists and is dated, and the test is `git hash-object FILE` equals `git rev-parse d7f1508:FILE`. Alternatively, compare `raw_bytes` and record a SHA-256 now, saying the hash was first recorded on 2026-11-28 and not on 11-10.

```bash
grep -c sha256 runs/js2/2026-11-10T06-33-08Z_normal.json
```

```bash
git hash-object evidence/js2/2026-11-10T06-33-08Z_klaviyo.body && git rev-parse d7f1508:evidence/js2/2026-11-10T06-33-08Z_klaviyo.body
```

### R4. The injection test as planned can pass while the notes format still breaks (§9)

§9 tests a posting string that contains a **newline** and a fake record. `json.dumps` always escapes `\n`, so that test passes for any JSON writer. It doesn't exercise the boundary.

The weaker spot is the reader. This repo writes JSON with `ensure_ascii=False` (for example `tools/mcp_tap.py:25`, which is also a JSONL writer, and `jsloop/loop.py:248`). With that setting, U+2028 LINE SEPARATOR and U+2029 are written raw. Python's `str.splitlines()` splits on them, but `bytes.split(b"\n")` and file iteration do not. I checked: `json.dumps({"t": "a b"}, ensure_ascii=False).splitlines()` gives **2** parts, and with `ensure_ascii=True` it gives **1**. A notes reader that uses `splitlines()` would turn one note into two broken lines. If the attacker controls what follows the U+2028, the second line can be a well-formed fake record.

**Suggested change:** the planted injection should include `\n`, `\r`, U+2028, and U+0085 cases. The plan should also pin both sides: the writer uses `ensure_ascii=True`, and the reader splits only on `b"\n"` and rejects a line that is not exactly one object with the fixed keys.

```bash
.venv/bin/python -c 'import json; print(len(json.dumps({"t":"a b"},ensure_ascii=False).splitlines()), len(json.dumps({"t":"a b"}).splitlines()))'
```

---

## Moderate

### R5. The plan doesn't say which postings get claims (§7)

§7 says the matrix covers *"every consequential claim actually emitted"* but never says which postings emit claims. In the snapshot, 132/149 Klaviyo and 48/61 Duolingo bodies contain a `$`-digit pattern. 4 Klaviyo bodies mention "sponsor", and 5 Klaviyo plus 1 Duolingo mention work authorization or visas. 3 of the 5 Lever postings have a structured `salaryRange`, and 2 have `null`. Claims for all 215 postings would produce a matrix of several hundred rows that nobody can review by hand. JS3's shortlist had 4 kept postings.

**Decision needed:** state the scope. For example: liveness and new-ness for every ID (cheap, set arithmetic), and location, sponsorship and pay for kept postings plus any posting that mentions sponsorship. That way the sponsorship check has real positive cases to run on.

```bash
.venv/bin/python - <<'EOF'
import json,re
for b in ("klaviyo","duolingo"):
    jobs=json.load(open(f"evidence/js2/2026-11-10T06-33-08Z_{b}.body"))["jobs"]
    print(b,len(jobs),"$digit",sum(bool(re.search(r"\$\s?\d",j["content"] or "")) for j in jobs),
          "sponsor",sum(bool(re.search("sponsor",j["content"] or "",re.I)) for j in jobs))
lv=json.load(open("evidence/js2/2026-11-10T06-33-08Z_patchmypc.body"))
print("lever salaryRange present",sum(p.get("salaryRange") is not None for p in lv),"of",len(lv))
EOF
```

### R6. The planted error has no false-alarm control (§7)

The 149→99 summary must be refused. That is good. But a checker that refuses **every** summary would also pass this test. Add the paired case: the unmodified summary must be accepted. Then "refused" means something.

### R7. The plan doesn't say how the premortem interleaving is forced (§9)

The premortem needs both watchers to read version 0 before either commits. If W-GH and W-LV run one after the other, or only usually interleave, the test proves nothing. The plan should say how the interleaving is **forced**: for example, a test-only hook that pauses W-LV between S6 and S7 until W-GH has committed. Also consider one control run with the version check switched off, in a test only. It should show the lost update actually happening (W-GH's keys missing). Without it, the premortem predicts a failure that is never shown to be real.

### R8. The plan doesn't say where a stale-write rejection is recorded (§8, §9)

§7's S7 row says *"a logged stale-write rejection,"* and §4 S7→S8 says a rejected write leaves the state bytes unchanged. The plan doesn't say **where** the rejection is logged: `notes.jsonl`, the run trace, or both. That matters because the assignment asks you to *show* the rejection, and §9 says notes are appended under the same lock as an accepted commit.

---

## Minor

- **M1. One run or two?** §2's S0 says "each run," but §3 places day-1 S9 before day-2 S2 as though both days are one run. If day 1 (seeded) and day 2 (live) are separate invocations, the 45 s budget and the exit status apply to each separately. Say which.
- **M2. "Present at fetch time" versus memory's "live".** §1 defines live well. §8 then uses `present_at_fetch` and `gone_from_listing`, while the assignment's wording is "a posting your memory lists as live." Pick one vocabulary, or map the terms explicitly, so the fresh-is-not-true example reads as one claim being checked.
- **M3. ID keys hold up.** Lever IDs are UUIDs and Greenhouse IDs are integers. There is 0 overlap in the snapshot, and IDs are unique within each board (149/149, 61/61). Keying on `board:id` is still right, because the data can't prove that future IDs won't collide.
- **M4. §1 "Started from".** This is accurate. JS3's server and `.mcp.json` remain active in this folder. Opening Claude Code here appended to the JS3 transcript (16 lines on 2026-11-28, restored by Revan). Consider whether JS4 runs should happen with that server registered.

## Things I checked that look sound

- The allow-list matches JS2's exact three URLs. The missing demo board is excluded.
- The definition of "new" (relative to the 11-10 response, not employer publication) and the warning about "gone" (not "closed") are both accurately limited.
- The budget table names who can change each budget, and the seeded day costs zero requests.
- The independence statement in §9 is accurate: different data, same code, not two opinions.
