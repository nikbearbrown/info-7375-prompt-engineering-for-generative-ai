# Independent check of PLAN v0.2's review record

Checked by Claude Code (Opus 5.5) on 2026-11-30, run in Tushar's terminal. This is a read-only check of the plan's text and of the saved JS1–JS3 files. No JS4 code exists and none was run. This check did not edit PLAN.md, commit anything, or make a network call. I could not see the original R1–R5 review text, so I judged each item as Tushar's v0.2 "Review record" table summarizes it, against the v0.1 lines that table cites.

## Inputs

| Input | Where | sha256 |
|---|---|---|
| v0.1 (committed) | `git show 20836137:fall-2026/tushar-p/js4-plan-evidence-memory/PLAN.md` (commit `208361375f695c4125184d2f6f378f738ae4ae60`, 2026-11-30T15:31:02-05:00) | `4c0170d966f6d0a2485f79be4a3472b5fca4bde1284e15dfdf627c829774e280` |
| v0.2 draft | `~/Downloads/PLAN 0.2.md`. The brief named `~/Downloads/PLAN_0_2.md`, which does not exist; the file with a space in its name has the required hash. The uncommitted working-tree `js4-plan-evidence-memory/PLAN.md` has the same hash. | `9f48598c048fed5663589c2b85898876cbc8b62aaaba017ea83772b78647d92b` (31142 bytes) |

Line numbers below are v0.1 lines (L) or v0.2 lines (v2:L).

## Summary

| R | Criticism holds against v0.1 | Facts in verification column match files | v0.2 fix works | Notes |
|---|---|---|---|---|
| R1 | Partly | Yes (no file facts; text matches L137/158/163) | Yes | A real ambiguity, not a definite contradiction: v0.1 never says B's planted error must use the live JS4 summary. Of the five it is the weakest pick for "the counterexample"; R4 is backed by concrete data. Your call. |
| R2 | Yes | Yes (text) | Mostly | Who holds the output-root OS lock across supervisor cleanup is unclear (v2:90 vs v2:96). Step I's import write is not covered by any lock. |
| R3 | Yes | Yes: 96 claims, per-kind counts, 0 pay claims, 4 salary quotes all `location` | Yes | Prompt and `KINDS` confirm there is no pay kind. |
| R4 | Yes (L39); partly (L45) | Yes: 715 / 719 / 771 / 777; union 874; 221 absent from JS3 | Yes | The result is unchanged if the 711-ID JS1 check file and the 770-ID JS2 live-1 file are added. |
| R5 | Yes (L68); partly (L131) | Partly | Partly | Stripe does have a structured field, `offices[].name`. The Ashby key is `addressCountry`, not `country`, in both versions. A provider-declared total exists for Greenhouse only. |

Other checks:
- **§6 premortem:** unchanged. v0.1 L111–119 is byte-identical to v2:117–125 (both sha256 `90c19593…0606d`).
- **Unearned claims:** v0.2 claims no JS4 run, test or commit that hasn't happened. Every diff hunk is accounted for by R1–R5, the header, the review record or the changelog.

## R1: B depends on a future summary (v0.1 L137, L158, L163)

**1. Does the criticism hold?** Partly.
- L137: "For the planted error I will copy a summary, change its `new` count to 99 when the trace supports a different count, and require a nonzero checker exit…"
- L158 (B exit): "Saved outputs show expected success and expected refusal, including nonzero planted-error exit and unchanged memory after stale rejection"
- L163 (V exit): "Every reported count is reproducible; disagreements and unknowns are retained; live evidence and controlled tests are distinguished" (no planted error)

B is the only step whose exit names the planted error. If that demonstration must use the actual JS4 run output, it depends on G/A/V, which come after B. But L137 says only "a summary". A synthetic JS4 summary, or even JS3's saved summary and trace (`new` = 0 on every board), would exist at B. So the criticism is an ambiguity, not a proven impossibility. Your decision text (v2:212) says this ("not necessarily impossible").

**2. Facts.** No file counts are involved. The quoted v0.1 text matches.

**3. Fix.** Works:
- v2:143 puts synthetic checker tests at B.
- v2:145 puts the actual-summary corruption and the clean control at V, and says "cannot be an exit condition of B".
- The B row (v2:166) now ends "no actual live-run summary is required here". The V row (v2:171) now includes the corrupted copy and the nonzero exit.
- The DAG (v2:151–161) is unchanged and still agrees: V follows G and A. The stop-table row "Expected planted-error rejection occurs" (v2:201) is consistent.
- Fallback when every `new` count is unavailable: v2:145 is consistent with the listing gate (v2:72).

Open:
- v2:218 calls R1 "the counterexample that changed the plan". Given point 1, it is the softest of the five. R4 (221 concrete IDs) or R2 (separate processes breaking the 30-attempt total) are firmer counterexamples. This is a judgment for you, not an error.

## R2: execution model unspecified (v0.1 L86, L104, L113)

**1. Does the criticism hold?** Yes.
- L86: "The two workers share one budget; neither gets its own 30 attempts."
- L104: "Acquire a shared writer lock."
- L113: "Both submit patches through the same memory writer…"

None of these lines says whether the workers are threads, processes or separate launches. "Shared" is therefore not testable: two processes with their own counters would each allow 30 attempts, and a per-process lock would serialize nothing.

**2. Facts.** No file counts are involved. The quoted text matches.

**3. Fix.** Mostly works:
- v2:90 specifies one controller, two `threading` workers, one budget object whose lock reserves each attempt before transport, one `threading.Lock` writer, a serialized trace, and a nonblocking OS lock on the output root.
- v2:96 adds a parent supervisor with stop at 115 s and kill at 120 s.
- v2:115 separates the thread lock from the OS lock.
- The B row (v2:166) adds combined-budget and second-controller tests. The stop table adds a row for that refusal (v2:196).

Open:
- **Lock ownership (v2:90 vs v2:96).** v2:90 has the controller acquire the OS lock at startup. v2:96 says the lock "must cover supervisor cleanup as well". If the controller holds a `flock`/`fcntl` lock and the supervisor kills it, the OS releases the lock when the controller dies, before the supervisor cleans up. A second controller could then enter. Say which process acquires and holds it; most likely the supervisor, which passes or inherits the descriptor.
- **Import is not covered.** Step I (v2:167) writes memory v1 into `out/`. Nothing says that write takes the output-root lock.
- **Forced termination is missing from the stop table.** It has no row for "supervisor terminated the controller". The "Attempt budget or deadline reached" row (v2:194) says "finalize bounded evidence", which a forced kill may not allow. v2:96's "incomplete-run record" belongs in the stop table too.

## R3: no pay-claim input (v0.1 L133–135)

**1. Does the criticism hold?** Yes.
- L133: "| Employer states pay | Check JS3's dated pay quotes against its saved posting text |"
- L135: "Sponsorship and pay checks reuse JS3 evidence"

JS3 has no pay claims to check.

**2. Facts.** All match (see Recounts):
- 96 claims in 17 records: role 17, location 17, experience 17, sponsorship 17, skill 19, seniority 9.
- 0 pay claims.
- 4 quotes contain salary wording. All 4 are `location` claims on `ashby/notion`, and Claude proposed `supported` for each. No claim text mentions pay.
- `js3-filter-tool-score/agent/claims.py:45` is `KINDS = ("role", "seniority", "location", "experience", "sponsorship", "skill")`. The prompt `js3-filter-tool-score/prompts/claims-v1.txt:15` lists the same six.

**3. Fix.** Works:
- v2:139 makes pay "Not checked; no JS3 pay claim exists". v2:141 drops pay from the reused-evidence sentence.
- The sign-off candidate "location-specific interpretation of compensation" (v2:226) stays consistent with this.

Nothing is left open.

## R4: scope exceeds imported history (v0.1 L39, L45)

**1. Does the criticism hold?** Yes for L39, partly for L45.
- L39: "`first_seen` means first observed in my retained evidence…" The retained evidence includes the JS1 and JS2 raw files, which hold Stripe IDs the JS3 import doesn't carry. The definition and the import disagree.
- L45: "New means absent from the entire pre-run memory for that board; a previously seen posting that returns is reappeared, not new." On its own this is consistent, since it is relative to memory. But "previously seen" reads as all-history, so a JS1-only ID returning would be "reappeared" by the words and "new" by the mechanism.

**2. Facts.** All match:
- Unique Stripe IDs: JS1 2026-10-27T203128 has 715, JS1 2026-10-28T141616 has 719, JS2 live-2 has 771, JS3 live-text-1 has 777.
- The union of the first three is 874 IDs, of which 221 are absent from JS3.
- Adding the JS1 `check-2026-10-27.json` set (711) and the JS2 live-1 set (770) changes nothing: still 874 and 221.
- 124 of the 777 JS3 IDs were never seen in any earlier file.
- "Later return is possible, not demonstrated" (v2:215) is the correct hedge.

**3. Fix.** Works:
- v2:39 limits `first_seen` to "JS4's declared memory scope, beginning with this import".
- v2:45 makes "new to JS4 memory" explicit, says JS1/JS2 history won't be imported, and says a JS1/JS2-only ID can count as new.
- The evidence-matrix row (v2:135) carries the scope and its limit.

Open:
- v2:45 says the scope will also appear in the summary and diff. That is a future obligation for step V; it isn't in V's exit condition (v2:171). Consider adding it there.

## R5: incomplete-listing rule and Stripe location coverage (v0.1 L68, L131)

**1. Does the criticism hold?** Yes for L68, partly for L131.
- L68: "A failed or visibly incomplete listing cannot establish removal for any board." "Visibly incomplete" has no test.
- L131: "Compare G3's text-derived verdict with Ashby's structured `address.postalAddress.country` and `isRemote`". The row's claim covers every board, but the check covers Ashby only, so Stripe G3 verdicts have no check. That part holds.

**2. Facts.** Partly match:
- **Matches.** The thresholds are 0.8 × 777 = 621.6, 0.8 × 170 = 136.0 and 0.8 × 32 = 25.6. So Stripe 622 does not trigger the gate, while 0 and 300 do, as v2:70 says.
- **Stripe input exists.** "The structured location comparison has no Stripe input" (v2:216) is true only of the Ashby fields. Greenhouse returns a structured `offices[]` list on all 777 Stripe postings: 361 have an office named "US", and others are named "Ireland Locations", "Canada Locations" and so on. Its meaning (an office hierarchy, not necessarily where the job can be done) is not verified, but it is a structured input.
- **Wrong key name.** The Ashby key is `address.postalAddress.addressCountry` (170/170 Notion, 32/32 Linear), not `.country`. The wrong name is in both v0.1 L131 and v2:137.
- **Ashby has no declared total.** v2:70's "provider-declared total that disagrees with the parsed count" exists only for Greenhouse (`meta.total` = 777). Ashby responses have only `apiVersion` and `jobs`.

**3. Fix.** Partly works:
- v2:70–72 gives a testable gate: HTTP 200, schema, valid IDs, zero or below 80% of the last accepted count. It also says what happens: aggregates unavailable, no bulk removal, positive observations kept, and a dated decision needed before the baseline changes. The stop-table row (v2:195) and the matrix row's "anomalous board totals are unavailable" (v2:135) agree with it.

Open:
- Stripe "not applicable" (v2:137) could become "not planned", or use `offices[].name`, with its meaning stated as unverified.
- Fix the `addressCountry` key name.
- Say that the declared-total check applies to Greenhouse only.
- "Conflicting duplicate IDs" (v2:70) is undefined. The inherited JS3 parser silently drops duplicates (`js3-filter-tool-score/agent/providers.py:126-137`), so the plan should say what "conflicting" means and that dropping is no longer silent.
- The evidence matrix has no row for the claim "this listing was usable", even though every count rests on it.

## §6 premortem and claims of things that happened

- **§6 unchanged.** `diff` of v0.1 L111–119 against v2:117–125 prints nothing, and both ranges hash to `90c19593a40c3cce4735328de4587548c6365e76032593db8025d9107810606d`.
- **Facts checked here:**
  - v2:12 ("v0.1 remains in commit `20836137`") and v2:206 ("committed as `20836137` … 15:31:02 −05:00 (committer time)") match `git log -1 --format='%H %cI' 20836137`.
  - The facts of v2:208 and v2:243 ("confirmed against code, prompt, and all 96 saved claims") are confirmed by this check.
- **Not checkable here.** That the first review came from "Claude (Opus 5.5, claude.ai chat)" (v2:206) is not checkable from any file. I did not see that conversation.
- **Statements that things are still pending:**
  - v2:4 "commit pending"
  - v2:220 "v0.2 commit and timestamp: **pending**"
  - v2:242 and v2:245 "tests pending"
  - v2:247 "No JS4 run, v0.2 commit, implementation-test success, final reviewer approval, or sign-off is asserted"

  None asserts a JS4 run, test or commit.
- **Diff coverage.** `diff v0.1 v0.2` hunks: 4, 12, 39, 45, 68, 70–73, 90, 92–93, 96, 115, 135, 137, 139, 141, 143, 145–146, 166, 171, 195–196, 204–221, 241–245 and 247. Each is the header, the review record, the changelog or one of R1–R5. There is no change the review record doesn't mention.

## Recounts: commands and outputs

Run from `fall-2026/tushar-p/` with system `python3 -I` (3.12.10), reading files only.

```bash
shasum -a 256 ~/Downloads/"PLAN 0.2.md" js4-plan-evidence-memory/PLAN.md
git show 20836137:fall-2026/tushar-p/js4-plan-evidence-memory/PLAN.md > "$S/plan_v01.md"
python3 -I "$S/recount.py"
python3 -I -   # offices count, shown below
diff <(sed -n 111,119p "$S/plan_v01.md") <(sed -n 117,125p "$S/plan_v02.md") && echo "IDENTICAL: §6 unchanged"
grep -n '^KINDS' js3-filter-tool-score/agent/claims.py
grep -niE 'pay|salary|compensation|kind' js3-filter-tool-score/prompts/claims-v1.txt
git log -1 --format='%H %cI' 20836137
```

`recount.py`:

```python
"""Read-only recounts for the PLAN v0.2 review check. Run from fall-2026/tushar-p/."""
import json, re, collections

print("== R3: JS3 claims (js3-filter-tool-score/evidence/claims/claims-v1.jsonl)")
recs = [json.loads(l) for l in open("js3-filter-tool-score/evidence/claims/claims-v1.jsonl", encoding="utf-8")]
claims = [(r["board"], r["posting_id"], c) for r in recs for c in r["claims"]]
print("records:", len(recs), " claims:", len(claims))
print("per kind:", dict(sorted(collections.Counter(c["kind"] for _, _, c in claims).items())))
print("pay-kind claims:", sum(c["kind"] in ("pay", "compensation", "salary") for _, _, c in claims))
PAY = re.compile(r"(?i)salary|compensation|\bpay\b|\$\s?\d")
hits = [(b, p, c) for b, p, c in claims if PAY.search(c["quote"] or "")]
print("quotes with salary/compensation/pay/$ wording:", len(hits))
for b, p, c in hits:
    print(f"  {b} {p} kind={c['kind']} label={c['proposed_label']} quote={c['quote'][:110]!r}")
print("claim texts mentioning pay wording:", sum(bool(PAY.search(c["claim"])) for _, _, c in claims))

print("\n== R4: Stripe ID sets")
src = {
    "JS1 2026-10-27 check (no text)": "js1-contract-and-watch/raw/check-2026-10-27.json",
    "JS1 2026-10-27T203128": "js1-contract-and-watch/raw/greenhouse-stripe-2026-10-27T203128.json",
    "JS1 2026-10-28T141616": "js1-contract-and-watch/raw/greenhouse-stripe-2026-10-28T141616.json",
    "JS2 live-1 (run-20261109T231015Z)": "js2-loop-tools-diff/evidence/runs/live-1/raw/greenhouse/stripe/attempt-1.raw",
    "JS2 live-2 (run-20261109T232538Z)": "js2-loop-tools-diff/evidence/runs/live-2-after-ua-patch/raw/greenhouse/stripe/attempt-1.raw",
    "JS3 live-text-1 (run-20261122T042828Z)": "js3-filter-tool-score/evidence/runs/live-text-1/raw/greenhouse/stripe/attempt-1.raw",
}
ids = {}
for name, path in src.items():
    jobs = json.load(open(path, "rb"))["jobs"]
    ids[name] = {j["id"] for j in jobs}
    print(f"  {name:40} jobs={len(jobs):4} unique_ids={len(ids[name]):4}  {path}")
js3 = ids["JS3 live-text-1 (run-20261122T042828Z)"]
a, b, c = ids["JS1 2026-10-27T203128"], ids["JS1 2026-10-28T141616"], ids["JS2 live-2 (run-20261109T232538Z)"]
u = a | b | c
print(f"union(JS1 10-27T203128, JS1 10-28, JS2 live-2) = {len(u)};  minus JS3 = {len(u - js3)}")
for name, s in ids.items():
    if s is not js3:
        print(f"  {name:40} minus JS3 = {len(s - js3)}")
allprior = set().union(*(s for s in ids.values() if s is not js3))
print(f"union of all five prior Stripe sets = {len(allprior)};  minus JS3 = {len(allprior - js3)}")
print(f"JS3 IDs never seen in any prior set = {len(js3 - allprior)}")

print("\n== R5: structured location inputs in JS3 live-text-1")
g = json.load(open("js3-filter-tool-score/evidence/runs/live-text-1/raw/greenhouse/stripe/attempt-1.raw", "rb"))
print("  greenhouse top-level keys:", sorted(g), " meta:", g.get("meta"))
offs = collections.Counter(o.get("name") for j in g["jobs"] for o in j["offices"])
print("  stripe offices[].name top 8:", offs.most_common(8))
print("  stripe offices with non-null location:", sum(o.get("location") is not None for j in g["jobs"] for o in j["offices"]))
for board in ("notion", "linear"):
    d = json.load(open(f"js3-filter-tool-score/evidence/runs/live-text-1/raw/ashby/{board}/attempt-1.raw", "rb"))
    pk = collections.Counter(k for j in d["jobs"] for k in (j.get("address") or {}).get("postalAddress", {}))
    print(f"  ashby/{board} top-level keys: {sorted(d)}; postalAddress keys: {dict(pk)}")
print("  80% thresholds:", {k: round(0.8 * n, 1) for k, n in (("stripe", 777), ("notion", 170), ("linear", 32))})
```

Output:

```text
== R3: JS3 claims (js3-filter-tool-score/evidence/claims/claims-v1.jsonl)
records: 17  claims: 96
per kind: {'experience': 17, 'location': 17, 'role': 17, 'seniority': 9, 'skill': 19, 'sponsorship': 17}
pay-kind claims: 0
quotes with salary/compensation/pay/$ wording: 4
  ashby/notion 85947779-6b87-466a-98bc-30a640448c28 kind=location label=supported quote='For roles based in San Francisco and New York, the estimated base salary range for this role is $130,000-$150,'
  ashby/notion 297b4ece-765f-4eea-b1b8-46057cb6501f kind=location label=supported quote='For roles based in San Francisco or New York City, the estimated salary range for this role is $130,000 - $150'
  ashby/notion e32799d2-8ef8-4803-8189-c72514afa816 kind=location label=supported quote='For roles based in San Francisco or New York City, the estimated salary range for this role is $135,000 - $155'
  ashby/notion 0fb1f7e2-ffe4-433c-a27d-62fa7f1d880f kind=location label=supported quote='For roles based in San Francisco, the estimated base salary range for this role is $150,000 - $168,000 per yea'
claim texts mentioning pay wording: 0

== R4: Stripe ID sets
  JS1 2026-10-27 check (no text)           jobs= 711 unique_ids= 711  js1-contract-and-watch/raw/check-2026-10-27.json
  JS1 2026-10-27T203128                    jobs= 715 unique_ids= 715  js1-contract-and-watch/raw/greenhouse-stripe-2026-10-27T203128.json
  JS1 2026-10-28T141616                    jobs= 719 unique_ids= 719  js1-contract-and-watch/raw/greenhouse-stripe-2026-10-28T141616.json
  JS2 live-1 (run-20261109T231015Z)        jobs= 770 unique_ids= 770  js2-loop-tools-diff/evidence/runs/live-1/raw/greenhouse/stripe/attempt-1.raw
  JS2 live-2 (run-20261109T232538Z)        jobs= 771 unique_ids= 771  js2-loop-tools-diff/evidence/runs/live-2-after-ua-patch/raw/greenhouse/stripe/attempt-1.raw
  JS3 live-text-1 (run-20261122T042828Z)   jobs= 777 unique_ids= 777  js3-filter-tool-score/evidence/runs/live-text-1/raw/greenhouse/stripe/attempt-1.raw
union(JS1 10-27T203128, JS1 10-28, JS2 live-2) = 874;  minus JS3 = 221
  JS1 2026-10-27 check (no text)           minus JS3 = 193
  JS1 2026-10-27T203128                    minus JS3 = 194
  JS1 2026-10-28T141616                    minus JS3 = 190
  JS2 live-1 (run-20261109T231015Z)        minus JS3 = 120
  JS2 live-2 (run-20261109T232538Z)        minus JS3 = 121
union of all five prior Stripe sets = 874;  minus JS3 = 221
JS3 IDs never seen in any prior set = 124

== R5: structured location inputs in JS3 live-text-1
  greenhouse top-level keys: ['jobs', 'meta']  meta: {'total': 777}
  stripe offices[].name top 8: [('US', 361), ('Ireland Locations', 82), ('Singapore Locations', 52), ('United Kingdom Locations', 47), ('India Locations', 43), ('Canada Locations', 34), ('Mexico Locations', 29), ('Australia Locations', 17)]
  stripe offices with non-null location: 45
  ashby/notion top-level keys: ['apiVersion', 'jobs']; postalAddress keys: {'addressRegion': 170, 'addressCountry': 170, 'addressLocality': 170}
  ashby/linear top-level keys: ['apiVersion', 'jobs']; postalAddress keys: {'addressCountry': 32, 'addressLocality': 2}
  80% thresholds: {'stripe': 621.6, 'notion': 136.0, 'linear': 25.6}
stripe postings: 777  with >=1 office: 777  with an office named 'US': 361
```

Other outputs:

```text
$ shasum -a 256 ~/Downloads/"PLAN 0.2.md" js4-plan-evidence-memory/PLAN.md
9f48598c048fed5663589c2b85898876cbc8b62aaaba017ea83772b78647d92b  /Users/tushar/Downloads/PLAN 0.2.md
9f48598c048fed5663589c2b85898876cbc8b62aaaba017ea83772b78647d92b  js4-plan-evidence-memory/PLAN.md
$ shasum -a 256 ~/Downloads/PLAN_0_2.md
shasum: /Users/tushar/Downloads/PLAN_0_2.md: No such file or directory
$ git show 20836137:…/PLAN.md | shasum -a 256
4c0170d966f6d0a2485f79be4a3472b5fca4bde1284e15dfdf627c829774e280  -
$ diff <(sed -n 111,119p plan_v01.md) <(sed -n 117,125p plan_v02.md) && echo "IDENTICAL: §6 unchanged"
IDENTICAL: §6 unchanged
$ sed -n 111,119p plan_v01.md | shasum -a 256 ; sed -n 117,125p plan_v02.md | shasum -a 256
90c19593a40c3cce4735328de4587548c6365e76032593db8025d9107810606d  -
90c19593a40c3cce4735328de4587548c6365e76032593db8025d9107810606d  -
$ grep -n '^KINDS' js3-filter-tool-score/agent/claims.py
45:KINDS = ("role", "seniority", "location", "experience", "sponsorship", "skill")
$ grep -niE 'pay|salary|compensation|kind' js3-filter-tool-score/prompts/claims-v1.txt
12:Write at least one claim of each of these kinds: role, location, experience, sponsorship. You may add claims of kind seniority or skill, up to 6 claims in total.
15:- "kind": one of role, seniority, location, experience, sponsorship, skill.
31:{"posting_id": "<the posting_id from the input>", "claims": [{"kind": "role|seniority|location|experience|sponsorship|skill", …
$ git log -1 --format='%H %cI' 20836137
208361375f695c4125184d2f6f378f738ae4ae60 2026-11-30T15:31:02-05:00
```

The offices count came from a short inline script: load the JS3 Stripe raw file, then count postings with at least one `offices` entry and postings with an office named `"US"`.
