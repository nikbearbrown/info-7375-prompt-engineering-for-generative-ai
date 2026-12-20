"""CONTRACT §8: the three stages (fetch, decide, verdict) and replay. Each ends with exactly one stop reason."""
from pathlib import Path

from sponsorscout import ats, formd, gates, lca, llm as llm_mod, names, persona as persona_mod, util, verdict as V
from sponsorscout.budget import Budget, StopRun
from sponsorscout.http import Http

FAKE_SLUG = "zz-sponsorscout-canary-0"


def evidence_sha(run, files) -> str:
    """The board URL together with each saved raw response (CONTRACT §5)."""
    return util.sha256_text(util.canonical([{"url": f["url"], "status": f["status"],
                                             "body_sha256": util.sha256_file(run.path(f["path"]))} for f in files]))


def _budget(run, overrides):
    return Budget.load(run.path("budget.json"), run.clock, overrides)


def _save_budget(run, b):
    util.write_json(run.path("budget.json"), b.to_dict(), run.out_root)


# ── stage 1: fetch ──────────────────────────────────────────────────────────
class _Fetcher:
    def __init__(self, run, http):
        self.run, self.http, self.cache, self.probes = run, http, {}, []

    def get_saved(self, url, rel):
        if url in self.cache:
            return self.cache[url]
        r = self.http.get(url)
        self.run.write_bytes(rel, r.body)
        rec = {"url": url, "status": r.status, "error": r.error, "path": rel}
        self.cache[url] = (rec, r.body)
        return rec, r.body

    def probe(self, company, ats_name, slug, rule, from_alias=False):
        url = ats.PROBE[ats_name].format(slug=slug)
        rec, body = self.get_saved(url, f"raw/{ats_name}/{slug}/probe.body")
        c = ats.classify(ats_name, company, rec["status"], body)
        self.probes.append({"company": company, "ats": ats_name, "slug": slug, "rule": rule, "url": url,
                            "status": rec["status"], "outcome": c["outcome"], "from_llm_alias": from_alias})
        if c["outcome"] in ("not-found", "error"):
            return c, None
        files = [rec]
        postings_file, fetch_ok, fetch_error = rec["path"], True, None
        if ats_name == "greenhouse":
            jurl = ats.GREENHOUSE_JOBS.format(slug=slug)
            jrec, jbody = self.get_saved(jurl, f"raw/{ats_name}/{slug}/jobs.body")
            files.append(jrec)
            postings_file = jrec["path"]
            if jrec["status"] != 200:
                fetch_ok, fetch_error = False, f"HTTP {jrec['status']}"
        titles, count = [], c.get("posting_count")
        if fetch_ok:
            try:
                items = ats.postings(ats_name, self.run.read_bytes(postings_file))
                titles, count = [i["title"] for i in items[:6]], len(items)
            except (ValueError, KeyError, TypeError) as e:
                fetch_ok, fetch_error = False, f"unreadable postings ({type(e).__name__})"
        prop = {"company": company, "ats": ats_name, "slug": slug, "rule": rule, "outcome": c["outcome"],
                "from_llm_alias": from_alias, "board_url": ats.HUMAN[ats_name].format(slug=slug),
                "api_company_name": c.get("api_company_name"), "posting_count": count, "sample_titles": titles,
                "evidence_files": files, "postings_file": postings_file, "fetch_ok": fetch_ok,
                "fetch_error": fetch_error}
        prop["evidence_sha256"] = evidence_sha(self.run, files)
        return c, prop


def _plan(company, known):
    plan, seen = [], set()
    for k in known.get(company, []):
        if (k["ats"], k["slug"]) not in seen and names.SLUG_RE.match(k["slug"]):
            plan.append((k["ats"], k["slug"], f"known:{k.get('source', 'earlier')}"))
            seen.add((k["ats"], k["slug"]))
    for slug, rule in names.slug_candidates(company):
        for a in ats.ATS_ORDER:
            if (a, slug) not in seen:
                plan.append((a, slug, rule))
                seen.add((a, slug))
    return plan


def canary(http, run, cfg):
    known = {"greenhouse": ats.GREENHOUSE_JOBS.format(slug=cfg["greenhouse"]),
             "lever": ats.PROBE["lever"].format(slug=cfg["lever"]),
             "ashby": ats.PROBE["ashby"].format(slug=cfg["ashby"])}
    for a, url in known.items():
        r = http.get(url)
        run.write_bytes(f"raw/canary/{a}-known.body", r.body)
        if not ats.canary_shape_ok(a, r.status, r.body):
            raise StopRun("canary-failed", f"{a} known board {url} answered {r.status} without the expected JSON")
    fake = cfg.get("fake", FAKE_SLUG)
    for a in ats.ATS_ORDER:
        r = http.get(ats.PROBE[a].format(slug=fake))
        run.write_bytes(f"raw/canary/{a}-fake.body", r.body)
        if r.status != 404:
            raise StopRun("canary-failed", f"{a} fake slug {fake!r} answered {r.status}, not 404")


def stage_fetch(run, companies, known, lca_snapshot, transport, llm_runner, canary_cfg, budget_overrides=None):
    ok, why = gates.g0_approved(run)
    if not ok:
        return run.stop("fetch", "g0-stopped", why)
    run.write_json("companies.json", {"companies": companies})
    run.write_json("lca_rows.json", lca_snapshot)
    b = _budget(run, budget_overrides)
    b.start_stage()
    log = run.logger("fetch")
    http = Http("fetch", transport, b, log, run.clock)
    f = _Fetcher(run, http)
    proposals, done, reason, detail = [], [], "done", ""
    alias_records = []
    try:
        canary(http, run, canary_cfg)
        for c in companies:
            name = c["company_name"]
            log("observe", company=name)
            for a, slug, rule in _plan(name, known):
                b.check_time()
                res, prop = f.probe(name, a, slug, rule)
                if prop:
                    proposals.append(prop)
                if res["outcome"] in ats.STRONG:
                    break
            done.append(name)
        unresolved = [c for c in companies if not any(p["company"] == c["company_name"] for p in proposals)]
        lm = llm_mod.LLM("fetch", llm_runner, b, log, run.clock)
        for i in range(0, len(unresolved), llm_mod.ALIAS_BATCH):
            batch = unresolved[i:i + llm_mod.ALIAS_BATCH]
            rec = lm.ask("alias", llm_mod.ALIAS_SYSTEM, llm_mod.alias_user_text(batch))
            suggestions = llm_mod.parse_aliases(rec, batch)
            rec["parsed"] = suggestions
            run.write_json(f"llm/alias/batch-{i // llm_mod.ALIAS_BATCH + 1:02d}.json", rec)
            alias_records.append(rec)
            for c in batch:
                tried = {(a, s) for a, s, _ in _plan(c["company_name"], known)}
                for slug in suggestions.get(c["company_name"], []):
                    found = False
                    for a in ats.ATS_ORDER:
                        if (a, slug) in tried:
                            continue
                        b.check_time()
                        res, prop = f.probe(c["company_name"], a, slug, "llm-alias", from_alias=True)
                        if prop:
                            proposals.append(prop)
                        if res["outcome"] in ats.STRONG:
                            found = True
                            break
                    if found:
                        break
    except StopRun as e:
        reason, detail = e.reason, e.detail
    except Exception as e:                 # not a designed stop: record what happened, then let it surface
        log("crash", error=f"{type(e).__name__}: {e}"[:500])
        raise
    finally:
        b.end_stage()
        _save_budget(run, b)
        not_reached = [c["company_name"] for c in companies if c["company_name"] not in done]
        run.write_json("proposals.json", {"proposals": proposals, "stage1_stop": reason, "not_reached": not_reached})
        run.write_json("probes.json", {"probes": f.probes, "requests_sent": http.sent})
    return run.stop("fetch", reason, detail)


# ── stage 2: decide ─────────────────────────────────────────────────────────
def stage_decide(run, io):
    return gates.decide(run, io)


# ── stage 3: verdict ────────────────────────────────────────────────────────
def labels_ok(eval_dir):
    lp, sp = Path(eval_dir) / "heldout_labels.json", Path(eval_dir) / "heldout_labels.sha256"
    if not lp.exists() or not sp.exists():
        return False, "committed labels or their SHA-256 are missing"
    if util.sha256_file(lp) != sp.read_text(encoding="utf-8").split()[0].strip().lower():
        return False, "labels SHA-256 differs from the committed one"
    return True, ""


def _inputs(run):
    persona = util.read_json(run.path("persona.json"))
    snap = run.read_json("lca_rows.json")
    return (run.read_json("companies.json")["companies"], run.read_json("proposals.json"),
            persona.get(persona_mod.LOCATIONS_KEY) or [], snap.get("rows", {}), snap.get("newest_decision_date"))


def stage_verdict(run, transport, llm_runner, sec_user_agent=None, heldout=False, eval_dir=None,
                  budget_overrides=None):
    ok, why = gates.g0_approved(run)
    if not ok:
        return run.stop("verdict", "evidence-mismatch", why)
    bad = run.verify(prefixes=["raw/", "companies.json", "lca_rows.json", "proposals.json", "persona.json", "g0.json"])
    if bad:
        return run.stop("verdict", "evidence-mismatch", f"{bad[0][0]}: {bad[0][1]}")
    if heldout:
        ok, why = labels_ok(eval_dir or util.ROOT / "eval")
        if not ok:
            return run.stop("verdict", "labels-missing", why)
    companies, props, excluded, lca_rows, newest = _inputs(run)
    proposals = props["proposals"]
    decisions = gates.valid_decisions(run, proposals)
    b = _budget(run, budget_overrides)
    b.start_stage()
    log = run.logger("verdict")
    lm = llm_mod.LLM("verdict", llm_runner, b, log, run.clock)
    http = Http("verdict", transport, b, log, run.clock, sec_user_agent=sec_user_agent)
    cards, reason, detail = {}, "done", ""
    stage1_missing = set(props.get("not_reached", []))
    try:
        for c in companies:
            name, key = c["company_name"], util.company_key(c["company_name"])
            if name in stage1_missing:
                continue
            b.check_time()
            card, sent, evals = V.compute(run, c, proposals, decisions, excluded, lca_rows, newest, None, None)
            if sent:
                rec = lm.ask("second_opinion", llm_mod.SECOND_SYSTEM.format(locations=", ".join(excluded)),
                             llm_mod.second_user_text(name, sent))
                rec["sent_text_sha256"] = [s["text_sha256"] for s in sent]
                run.write_json(f"llm/second_opinion/{key}.json", rec)
                card, _, _ = V.compute(run, c, proposals, decisions, excluded, lca_rows, newest, rec, None)
            cards[name] = card
        network = [n for n, cd in cards.items() if cd["verdict"] == "NETWORK"]
        if sec_user_agent:
            for n in network:
                rec = formd.lookup(http, run, n)
                run.write_json(f"formd/{util.company_key(n)}.json", rec)
                cards[n]["funding"] = rec
    except StopRun as e:
        reason, detail = e.reason, e.detail
    except Exception as e:                 # not a designed stop: record what happened, then let it surface
        log("crash", error=f"{type(e).__name__}: {e}"[:500])
        raise
    finally:
        b.end_stage()
        _save_budget(run, b)
        formd_recs = {n: cd["funding"] for n, cd in cards.items() if isinstance(cd.get("funding"), dict)}
        order = formd.network_order([n for n, cd in cards.items() if cd["verdict"] == "NETWORK"], formd_recs)
        rows = []
        for c in companies:
            n = c["company_name"]
            if n in cards:
                cd = cards[n]
                run.write_json(f"cards/{util.company_key(n)}.json", cd)
                rows.append({"company": n, "verdict": cd["verdict"], "rule": cd["rule"], "status": "decided"})
            else:
                rows.append({"company": n, "verdict": None, "rule": None, "status": "not reached",
                             "stop_reason": "stage 1: " + props.get("stage1_stop", "") if n in stage1_missing else reason})
        run.write_json("verdicts.json", {"run_id": run.run_id, "verdicts": rows, "network_order": order,
                                          "sec_checked": bool(sec_user_agent), "stop": reason})
        run.write_bytes("cards.md", ("# Evidence cards: " + run.run_id + "\n\n" +
                                     "\n".join(V.card_markdown(cards[r["company"]]) for r in rows
                                               if r["company"] in cards)).encode("utf-8"))
    return run.stop("verdict", reason, detail)


# ── replay ──────────────────────────────────────────────────────────────────
def replay(run, report_dir=None) -> dict:
    """Rebuild every verdict from the committed run's saved evidence: no network, no LLM, no gates (CONTRACT §8)."""
    problems = [f"{rel}: {why}" for rel, why in run.verify()]
    ok, why = gates.g0_approved(run)
    if not ok:
        problems.append(why)
    recomputed = 0
    if not problems:
        companies, props, excluded, lca_rows, newest = _inputs(run)
        proposals = props["proposals"]
        decisions = gates.valid_decisions(run, proposals)
        saved = run.read_json("verdicts.json")
        by_name = {r["company"]: r for r in saved["verdicts"]}
        formd_recs = {}
        for c in companies:
            n, key = c["company_name"], util.company_key(c["company_name"])
            row = by_name.get(n)
            if row is None or row["status"] != "decided":
                continue
            rec = run.read_json(f"llm/second_opinion/{key}.json") if run.exists(f"llm/second_opinion/{key}.json") else None
            fd = run.read_json(f"formd/{key}.json") if run.exists(f"formd/{key}.json") else None
            card, _, _ = V.compute(run, c, proposals, decisions, excluded, lca_rows, newest, rec, fd)
            recomputed += 1
            if (card["verdict"], card["rule"]) != (row["verdict"], row["rule"]):
                problems.append(f"{n}: saved {row['verdict']} (rule {row['rule']}), replay gives "
                                f"{card['verdict']} (rule {card['rule']})")
            if fd:
                formd_recs[n] = fd
        order = formd.network_order([r["company"] for r in saved["verdicts"] if r["verdict"] == "NETWORK"], formd_recs)
        if order != saved["network_order"]:
            problems.append("NETWORK order differs")
    reason = "done" if not problems else "replay-mismatch"
    report = {"run_id": run.run_id, "reason": reason, "recomputed": recomputed, "problems": problems,
              "at": util.iso(run.clock.now())}
    rd = Path(report_dir) if report_dir else run.out_root / "replays"
    util.write_json(rd / f"{run.run_id}.json", report, run.out_root)
    return report
