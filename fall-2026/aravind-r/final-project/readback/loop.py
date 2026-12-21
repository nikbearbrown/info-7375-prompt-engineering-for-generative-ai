"""The Readback loop (CONTRACT.md §6–§9, §12).

observe  : grade every clause × item with judges A and B (policy-limited context), check
           every cited quote, compute per-clause agreement and coverage;
decide   : stop if every clause clears; else probe the lowest unresolved agreement first;
act      : regrade the split items, classify each split, and for the first WORDING split
           ask the analyst for one question and a phrase-limited edit;
record   : every step is a ledger event;
stop     : all_clauses_agree, budget_exhausted, round_cap, nothing_to_ask, awaiting_human,
           human_refused / human_deferred (written by the gate), run_error.
Model text never changes control flow: only parsed verdict fields and counters do.
"""
import concurrent.futures
import fcntl
import json
import math
import os
import re
import sys
from pathlib import Path

from .attribution import WORDING, agreement, check_edit, classify, clears, probe_order
from .canon import canonical, sha256_hex
from .grounding import check_cites, shared_evidence
from .inputs import PROJECT_ROOT, InputError, Rubric, load_dataset, load_rubric, project_relative
from .ledger import Ledger, LedgerError
from .policy import GuardedReader, GuardedWriter, PolicyDenied
from .prompts import ANALYST_SYSTEM, JUDGE_SYSTEM, analyst_prompt, judge_prompt, parse_analyst, parse_judge
from .providers import make_provider

THRESHOLD = 0.80
BUDGET = 150
LIVE_CAP = 260
ROUND_CAP = 3
PROBES = 2
JUDGES = ("A", "B")
DISPLAY_KEYS = ("card_id", "run_id", "rubric_sha256", "clause_id", "old_text", "proposed_text", "phrase",
                "question", "reading_a", "reading_b", "item_ids", "ledger_seqs")
FABRICATED = "The team signed the supplier contract on Tuesday and agreed to ship in March."
RUN_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
VERSION = re.compile(r"^rubric-v(\d+)\.md$")
FINAL = ("all_clauses_agree", "nothing_to_ask", "round_cap", "human_refused", "human_deferred")


class BudgetExhausted(Exception):
    pass


class Refused(Exception):
    """An invalid invocation or a refused operation: exit 2."""


class LiveCap(object):
    """Project-wide count of outbound live attempts, reserved before each dispatch."""

    def __init__(self, path, cap=LIVE_CAP):
        self.path = Path(path)
        self.cap = cap

    def used(self):
        try:
            return json.loads(self.path.read_text())["attempts"]
        except (OSError, ValueError, KeyError):
            return 0

    def reserve(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(str(self.path), "a+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.seek(0)
            try:
                n = json.loads(f.read() or "{}").get("attempts", 0)
            except ValueError:
                raise LedgerError("live attempt store %s is corrupt" % self.path)
            if n >= self.cap:
                raise BudgetExhausted("live cap of %d attempts reached" % self.cap)
            f.seek(0)
            f.truncate()
            f.write(json.dumps({"attempts": n + 1, "cap": self.cap}))
            f.flush()
            os.fsync(f.fileno())


def default_live_cap():
    return LiveCap(Path(os.environ.get("READBACK_STATE_DIR") or PROJECT_ROOT / "out" / "state") / "live-attempts.json")


def parse_inject(spec):
    if spec is None:
        return None
    m = re.match(r"^fabricate-quote:judge=(A|B),clause=([^,\s]+),item=([^,\s]+)$", spec)
    if not m:
        raise Refused("--inject must look like fabricate-quote:judge=B,clause=C2,item=ES2007a")
    return {"judge": m.group(1), "clause": m.group(2), "item": m.group(3)}


def _norm(s):
    return re.sub(r"\s+", " ", s.casefold()).strip()


class Engine(object):
    def __init__(self, ds, provider, ledger, reader, budget, cache_dir, inject=None, live_cap=None):
        self.ds, self.provider, self.ledger, self.reader = ds, provider, ledger, reader
        self.budget, self.cache_dir, self.inject, self.live_cap = budget, Path(cache_dir), inject, live_cap
        self.prefetched = {}
        self.completed = {}
        self.calls = 0
        for e in Ledger.read(ledger.path) if ledger.path.exists() else []:
            p = e["payload"]
            if e["type"] in ("judge.call", "analyst.call"):
                self.calls += 1
            if e["type"] in ("judge.verdict", "judge.incomplete"):
                key = (p["round"], p["purpose"], p["clause"], p["item"], p["judge"], p["clause_sha256"])
                self.completed[key] = self._result(e, p)

    @staticmethod
    def _result(e, p):
        valid = e["type"] == "judge.verdict"
        return {"valid": valid, "verdict": p.get("verdict") if valid else None, "test": p.get("test"),
                "cites": p.get("cites", []), "denied": p.get("denied", False), "seq": e["seq"],
                "judge": p["judge"], "model": p.get("model")}

    # -- budget -------------------------------------------------------------------------
    def reserve(self):
        if self.calls >= self.budget:
            raise BudgetExhausted("run budget of %d calls used" % self.budget)
        if self.live_cap is not None:
            self.live_cap.reserve()
        self.calls += 1

    # -- cache --------------------------------------------------------------------------
    def _cache_path(self, ckey):
        return self.cache_dir / ("%s.json" % ckey)

    def _cache_get(self, ckey):
        try:
            return json.loads(self._cache_path(ckey).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def _cache_put(self, ckey, obj):
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        tmp = self._cache_path(ckey).with_suffix(".tmp")
        tmp.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")
        os.replace(str(tmp), str(self._cache_path(ckey)))

    # -- one judge, one clause, one item --------------------------------------------------
    def _prepare(self, rubric, clause, item, judge, purpose):
        text = rubric.clause(clause).text
        sources = {s: self.reader.read(clause, item, s, judge=judge) for s in self.reader.allowed(clause)}
        prompt = judge_prompt(clause, text, sources, purpose)
        model = self.provider.model(judge)
        psha = sha256_hex(JUDGE_SYSTEM + "\n" + prompt)
        ckey = sha256_hex("%s|%s|%s" % (self.provider.name, model, psha))
        return text, sources, prompt, model, psha, ckey

    def _injected(self, base, attempt):
        i = self.inject
        return (i is not None and attempt == 1 and base["purpose"] == "grade"
                and (i["judge"], i["clause"], i["item"]) == (base["judge"], base["clause"], base["item"]))

    def grade(self, rubric, clause, item, judge, purpose, round):
        text, sources, prompt, model, psha, ckey = self._prepare(rubric, clause, item, judge, purpose)
        csha = sha256_hex(text)
        key = (round, purpose, clause, item, judge, csha)
        if key in self.completed:
            return self.completed[key]
        base = {"judge": judge, "clause": clause, "item": item, "purpose": purpose, "round": round}
        meta = {"clause_sha256": csha, "prompt_sha256": psha, "model": model}
        cached = None if self._injected(base, 1) else self._cache_get(ckey)
        if cached is not None:
            e = self.ledger.append("judge.verdict", dict(base, cached=True, denied=False, **dict(cached, **meta)))
            self.completed[key] = self._result(e, e["payload"])
            return self.completed[key]
        repaired, denied, attempt = False, False, 0
        while True:
            attempt += 1
            raw = self.prefetched.pop(key, None) if attempt == 1 else None
            if raw is None:
                self.reserve()
                self.ledger.append("judge.call", dict(base, attempt=attempt, provider=self.provider.name,
                                                      model=model, prompt_sha256=psha))
                raw = self.provider.judge(judge, clause, item, purpose, attempt, text, sources, prompt)
            obj, err = parse_judge(raw)
            if err:
                self.ledger.append("judge.malformed", dict(base, attempt=attempt, error=err))
                if not repaired:
                    repaired = True
                    self.ledger.append("verdict.rerun", dict(base, attempt=attempt + 1, reason="malformed"))
                    if hasattr(self.provider, "backoff"):
                        self.provider.backoff(attempt)
                    continue
                return self._incomplete(key, base, meta, "malformed", denied)
            injected = self._injected(base, attempt)
            if injected and obj["cites"]:
                obj["cites"][0]["quote"] = FABRICATED
            checks = check_cites(obj["cites"], lambda s: self.reader.read(clause, item, s, judge=judge))
            denied = denied or any((r["reason"] or "").startswith("policy:") for r in checks)
            ok = bool(checks) and all(r["ok"] for r in checks)
            qc = dict(base, attempt=attempt, ok=ok, results=checks)
            if injected:
                qc.update(injected=True, label="INJECTED")
            self.ledger.append("quote.check", qc)
            if not ok:
                self.ledger.append("verdict.quarantine", dict(
                    base, attempt=attempt, injected=injected, label="INJECTED" if injected else "natural",
                    verdict=obj["verdict"], cites=obj["cites"], reason="no citation" if not checks else "invalid citation"))
                if not repaired:
                    repaired = True
                    self.ledger.append("verdict.rerun", dict(base, attempt=attempt + 1, reason="quote"))
                    continue
                return self._incomplete(key, base, meta, "invalid_quote", denied)
            e = self.ledger.append("judge.verdict", dict(base, cached=False, attempt=attempt, denied=denied,
                                                         verdict=obj["verdict"], test=obj["test"],
                                                         reason=obj["reason"], cites=obj["cites"], **meta))
            if not denied:
                self._cache_put(ckey, {k: obj[k] for k in ("verdict", "test", "reason", "cites")})
            self.completed[key] = self._result(e, e["payload"])
            return self.completed[key]

    def _incomplete(self, key, base, meta, reason, denied):
        e = self.ledger.append("judge.incomplete", dict(base, reason=reason, denied=denied, **meta))
        self.completed[key] = self._result(e, e["payload"])
        return self.completed[key]

    def _prefetch(self, rubric, clauses, items, purpose, round):
        """Live only: reserve and log first attempts in deterministic order, dispatch up to
        `concurrency` at once, then process responses in that same order."""
        jobs = []
        try:
            for c in clauses:
                for i in items:
                    for j in JUDGES:
                        text, sources, prompt, model, psha, ckey = self._prepare(rubric, c, i, j, purpose)
                        key = (round, purpose, c, i, j, sha256_hex(text))
                        if key in self.completed or self._cache_get(ckey) is not None:
                            continue
                        self.reserve()
                        base = {"judge": j, "clause": c, "item": i, "purpose": purpose, "round": round}
                        self.ledger.append("judge.call", dict(base, attempt=1, provider=self.provider.name,
                                                              model=model, prompt_sha256=psha))
                        jobs.append((key, (j, c, i, purpose, 1, text, sources, prompt)))
        except BudgetExhausted:
            pass  # the sequential pass stops at the first job that could not be reserved
        with concurrent.futures.ThreadPoolExecutor(max_workers=self.provider.concurrency) as pool:
            futs = [(key, pool.submit(self.provider.judge, *args)) for key, args in jobs]
            for key, fut in futs:
                try:
                    self.prefetched[key] = fut.result()
                except Exception as e:  # transport failure is handled like a malformed reply
                    self.prefetched[key] = "TRANSPORT ERROR: %s" % e

    def score(self, rubric, clauses, items, purpose, round):
        if getattr(self.provider, "concurrency", 1) > 1:
            self._prefetch(rubric, clauses, items, purpose, round)
        out = {}
        for c in clauses:
            for i in items:
                for j in JUDGES:
                    out[(c, i, j)] = self.grade(rubric, c, i, j, purpose, round)
        return out

    def propose(self, clause, clause_text, item, reading_a, reading_b, attempt=1):
        """Analyst proposal. Returns (proposal or None, error, seq of its analyst.reply).

        The full reply is logged as analyst.reply; the gate reads the proposal's reading
        ("implements") from that entry, never from the card. Valid replies only are cached, keyed
        by provider, model, attempt and the hash of system prompt plus prompt, so the retry is a
        fresh call and a changed system prompt never reuses an old reply."""
        prompt = analyst_prompt(clause, clause_text, item, reading_a, reading_b)
        model = self.provider.model("analyst")
        psha = sha256_hex(ANALYST_SYSTEM + "\n" + prompt)
        ckey = sha256_hex("%s|%s|analyst|%d|%s" % (self.provider.name, model, attempt, psha))
        meta = {"clause": clause, "item": item, "provider": self.provider.name, "model": model,
                "prompt_sha256": psha, "attempt": attempt}
        cached = self._cache_get(ckey)
        if cached is not None:
            self.ledger.append("analyst.cached", meta)
            raw = cached["raw"]
        else:
            self.reserve()
            self.ledger.append("analyst.call", meta)
            raw = self.provider.analyst(clause, clause_text, item, reading_a, reading_b, prompt)
        obj, err = parse_analyst(raw)
        text = raw if isinstance(raw, str) else repr(raw)
        e = self.ledger.append("analyst.reply", {"clause": clause, "item": item, "attempt": attempt,
                                                 "cached": cached is not None, "reply": text,
                                                 "reply_sha256": sha256_hex(text), "ok": obj is not None,
                                                 "error": err})
        if obj is not None and cached is None:
            self._cache_put(ckey, {"raw": raw})
        return obj, err, e["seq"]


def _reading(r):
    return {"judge": r["judge"], "model": r["model"], "test": r["test"], "verdict": r["verdict"], "cites": r["cites"]}


def _flags(a0, b0, a1, b1, read):
    """`read(source)` returns the permitted source text for this clause and item."""
    valid = a1["valid"] and b1["valid"]
    flip = (a1["valid"] and a1["verdict"] != a0["verdict"]) or (b1["valid"] and b1["verdict"] != b0["verdict"])
    same_evidence = valid and shared_evidence(a1["cites"], b1["cites"], read)
    same_test = valid and _norm(a1["test"]) == _norm(b1["test"])
    return {"policy_denied": any(r["denied"] for r in (a0, b0, a1, b1)), "self_flip": flip,
            "same_test": same_test, "same_evidence": same_evidence, "distinct_readings": valid and not same_test}


def write_card(writer, ledger, run_dir, display, seeded=False):
    """The digest covers the display payload only (CONTRACT.md); a SEEDED label sits beside it."""
    digest = sha256_hex(canonical(display))
    card = dict(display, card_sha256=digest)
    if seeded:
        card["label"] = "SEEDED"
    writer.write(run_dir / "cards" / ("%s.json" % display["card_id"]), canonical(card) + b"\n")
    return card, digest


def survey(engine, writer, run_dir, run_id, rubric, items, round, threshold=THRESHOLD,
           stop_at_card=True, round_cap_reached=False, seeded=False):
    """One round: score, then probe. Returns (stop_reason, cards)."""
    led = engine.ledger
    results = engine.score(rubric, rubric.ids, items, "grade", round)
    stats = {}
    for c in rubric.ids:
        pairs = {i: (results[(c, i, "A")]["verdict"], results[(c, i, "B")]["verdict"]) for i in items}
        stats[c] = agreement(pairs, items)
        led.append("agreement", dict(stats[c], clause=c, round=round, threshold=threshold,
                                     clears=clears(stats[c], threshold)))
    cleared = [c for c in rubric.ids if clears(stats[c], threshold)]
    if len(cleared) == len(rubric.ids):
        return "all_clauses_agree", []
    cards = []
    n_cards = sum(1 for e in Ledger.read(led.path) if e["type"] == "card.created")
    for c in probe_order(stats, rubric.ids, exclude=cleared):
        splits = stats[c]["splits"]
        if not splits:
            led.append("probe", {"clause": c, "round": round, "n": 0, "items": [], "outcome": "no_valid_split"})
            continue
        led.append("probe", {"clause": c, "round": round, "n": 1, "items": splits, "action": "regrade"})
        regrade = engine.score(rubric, [c], splits, "regrade", round)
        wording = None
        for i in splits:
            a0, b0, a1, b1 = (results[(c, i, "A")], results[(c, i, "B")], regrade[(c, i, "A")], regrade[(c, i, "B")])
            flags = _flags(a0, b0, a1, b1, lambda s, c=c, i=i: engine.reader.read(c, i, s))
            cls = classify(**flags)
            e = led.append("attribution", dict(flags, clause=c, item=i, round=round, **{"class": cls}))
            if cls == WORDING and wording is None:
                wording = (i, a1, b1, sorted({a0["seq"], b0["seq"], a1["seq"], b1["seq"], e["seq"]}))
        if wording is None:
            continue  # resolved without a question; classifications are in the ledger
        if round_cap_reached:
            return "round_cap", cards
        i, a1, b1, seqs = wording
        old = rubric.clause(c).text
        last_err = None
        for n in range(1, PROBES + 1):
            if n > 1:
                led.append("probe", {"clause": c, "round": round, "n": n, "items": [i], "action": "analyst_retry"})
            prop, err, reply_seq = engine.propose(c, old, i, _reading(a1), _reading(b1), attempt=n)
            if prop is None:  # malformed reply, including a missing or invalid "implements"
                last_err = err
                led.append("probe", {"clause": c, "round": round, "n": n, "items": [i],
                                     "outcome": "analyst_malformed", "error": err, "reply_seq": reply_seq})
                continue
            legal = (check_edit(old, prop["phrase"], prop["proposed_text"])
                     and "|" not in prop["proposed_text"] and "\n" not in prop["proposed_text"])
            if not legal:
                last_err = "edit is not limited to one unique phrase"
                led.append("probe", {"clause": c, "round": round, "n": n, "items": [i], "outcome": "edit_rejected",
                                     "error": last_err, "reply_seq": reply_seq})
                continue
            n_cards += 1
            display = {"card_id": "r%d-%s-%d" % (round, c, n_cards), "run_id": run_id,
                       "rubric_sha256": rubric.sha256, "clause_id": c, "old_text": old,
                       "proposed_text": prop["proposed_text"], "phrase": prop["phrase"],
                       "question": prop["question"], "reading_a": _reading(a1), "reading_b": _reading(b1),
                       "item_ids": [i], "ledger_seqs": seqs}
            card, digest = write_card(writer, led, run_dir, display, seeded=seeded)
            led.append("card.created", dict({"card_id": display["card_id"], "card_sha256": digest, "clause": c,
                                             "round": round, "item_ids": [i], "provenance": "analyst",
                                             "author": "analyst", "analyst_reply_seq": reply_seq},
                                            **({"label": "SEEDED"} if seeded else {})))
            cards.append(card)
            break
        else:
            led.append("analyst.error", {"clause": c, "item": i, "round": round, "attempts": PROBES,
                                         "error": last_err})
        if cards and stop_at_card:
            return "awaiting_human", cards
    return ("awaiting_human" if cards else "nothing_to_ask"), cards


def run_base_rubric(ds, run_dir, start):
    """The rubric a run started from: v0, or for a planted case its variant, which must match
    the sha256 recorded in run.start (so an edited rubric-variant.md is refused)."""
    if not (start or {}).get("planted_case"):
        return ds.rubric
    path = Path(run_dir) / "rubric-variant.md"
    raw = path.read_bytes()
    if sha256_hex(raw) != start.get("rubric_sha256"):
        raise InputError("%s does not match the rubric_sha256 recorded at run.start" % path)
    return Rubric(raw.decode("utf-8"), name=path.name)


def latest_rubric(ds, run_dir, base=None):
    versions = sorted((int(VERSION.match(p.name).group(1)), p) for p in Path(run_dir).glob("rubric-v*.md")
                      if VERSION.match(p.name) and p.name != "rubric-v0.md")
    if not versions:
        return (base or ds.rubric), 0
    n, path = versions[-1]
    return load_rubric(path), n


def print_card(card, out):
    display = {k: card[k] for k in DISPLAY_KEYS}
    if card.get("label") == "SEEDED":
        out.write("SEEDED card: drafted on a planted vague rubric variant, not on the real rubric. "
                  "The label is outside the digest.\n")
    out.write("Card awaiting your decision. Exact display payload (the digest covers these bytes):\n")
    out.write(canonical(display).decode("utf-8") + "\n")
    out.write("card_sha256: %s\n" % card["card_sha256"])
    out.write("Decide with: python3 -m readback gate --run <run dir> --card %s --sha %s "
              "(--approve --answer A|B | --refuse | --defer | --rewrite TEXT)\n" % (card["card_id"], card["card_sha256"]))


def _start_payload(ds, split, items, provider_name, scenario, inject, threshold):
    return {"data_root": project_relative(ds.root), "split": split, "items": items, "provider": provider_name,
            "fixture_scenario": scenario if provider_name == "fixture" else None, "inject": inject,
            "rubric_v0_sha256": ds.rubric.sha256, "split_sha256": ds.split_sha256,
            "items_sha256": sha256_hex((ds.root / "items.jsonl").read_bytes()),
            "policy_sha256": sha256_hex((ds.root / "policy.json").read_bytes()), "threshold": threshold,
            "label": "FIXTURE" if provider_name == "fixture" else "LIVE"}


def run(data, split, provider, out_root, run_id, fixture_scenario="default", inject=None, budget=BUDGET,
        resume=False, out=None, threshold=THRESHOLD):
    """Run (or resume) the loop. Returns the process exit code."""
    out = out or sys.stdout
    try:
        if not RUN_ID.match(run_id or ""):
            raise Refused("--run-id must be letters, digits, '.', '_' or '-'")
        if split != "dev":
            raise Refused("run scores the dev split only; held-out is scored once by `eval heldout`")
        inj = parse_inject(inject)
        if inj and provider != "fixture":
            raise Refused("--inject is a fixture-only controlled failure")
        if budget < 0:
            raise Refused("--budget must be >= 0")
        ds = load_dataset(data)
        prov = make_provider(provider, fixture_scenario)
        items = ds.split_ids(split)
        writer = GuardedWriter(out_root)
        run_dir = writer.path(run_id)
        ledger_path = run_dir / "ledger.jsonl"
        if ledger_path.exists() and not resume:
            raise Refused("%s already exists; pass --resume to continue it" % project_relative(ledger_path))
        if resume and not ledger_path.exists():
            raise Refused("nothing to resume at %s" % project_relative(ledger_path))
    except (Refused, InputError, ValueError, PolicyDenied) as e:
        out.write("refused: %s\n" % e)
        return 2

    try:
        ledger = Ledger(ledger_path, run_id)
    except LedgerError as e:
        out.write("integrity error: %s\n" % e)
        return 1
    writer.record = ledger.record
    start = _start_payload(ds, split, items, provider, fixture_scenario, inj, threshold)
    round = 0
    if resume:
        entries = Ledger.read(ledger_path)
        first = next((e["payload"] for e in entries if e["type"] == "run.start"), None)
        if first != start:
            out.write("refused: inputs, provider, scenario or injection differ from this run's start\n")
            return 2
        stops = [e["payload"] for e in entries if e["type"] == "stop"]
        last = stops[-1]["reason"] if stops else None
        round = stops[-1]["round"] if stops else 0
        if last in FINAL:
            out.write("refused: run already stopped with %s\n" % last)
            return 2
        if last == "awaiting_human":
            rubric_now, nv = latest_rubric(ds, run_dir)
            if nv == round:  # no approval yet: show the active card again
                from .gate import Gate
                card = Gate(run_dir).active_card()
                if card:
                    print_card(card, out)
                ledger.append("stop", {"reason": "awaiting_human", "round": round, "calls_used": None})
                return 0
            round = nv
    else:
        ledger.append("run.start", start)

    rubric, nv = latest_rubric(ds, run_dir)
    reader = GuardedReader(ds.root, ledger.record, items=ds.items, policy=ds.policy)
    live_cap = default_live_cap() if provider != "fixture" else None
    engine = Engine(ds, prov, ledger, reader, budget, writer.root / "cache", inj, live_cap)
    n = len(items)
    out.write("Readback run %s · %s · split %s (%d items) · rubric %s (v%d)\n" % (
        run_id, start["label"], split, n, rubric.sha256[:12], nv))
    out.write("Threshold %.2f: a clause clears only with %d/%d matching valid pairs%s.\n" % (
        threshold, math.ceil(threshold * n - 1e-9), n, " (unanimous)" if math.ceil(threshold * n - 1e-9) == n else ""))
    cards = []
    try:
        reason, cards = survey(engine, writer, run_dir, run_id, rubric, items, round, threshold,
                               stop_at_card=True, round_cap_reached=round >= ROUND_CAP)
        code = 0
    except BudgetExhausted as e:
        reason, code = "budget_exhausted", 0
        out.write("budget: %s\n" % e)
    except (LedgerError, OSError, InputError, PolicyDenied) as e:
        reason, code = "run_error", 1
        out.write("run error: %s\n" % e)
    ledger.append("stop", {"reason": reason, "round": round, "calls_used": engine.calls, "budget": budget})
    for e in Ledger.read(ledger_path):
        if e["type"] == "agreement" and e["payload"]["round"] == round:
            p = e["payload"]
            a = "N/A" if p["agreement"] is None else "%.2f" % p["agreement"]
            out.write("  %s agreement %s coverage %.2f %s\n" % (p["clause"], a, p["coverage"] or 0,
                                                              "clears" if p["clears"] else "below threshold"))
    out.write("stop: %s · calls used %d of %d\n" % (reason, engine.calls, budget))
    if reason == "awaiting_human" and cards:
        print_card(cards[-1], out)
    return code
