"""The evidence-bound human gate (CONTRACT.md sections 3-11).

NEW, written by Claude Code on 2026-12-16 to the approved CONTRACT.md, after Yash's commit 7c1e2cd2.
JS5 js5-gate-register-run/gate.py (commit 48ac7b53) was the REFERENCE: its expiry rule and create-only shortlist
versions are carried over; the card hash, reasons, verification and staleness are new.

What it does
  submit()           one human decision from the review page (approve, refuse, defer, needs_advice).
                     Every condition is checked in the C6.4 order: paused; bad_host, bad_origin, bad_token; then
                     A1 to A7. Every failing condition is logged; the first is reported. A valid decision is
                     stored create-only in decisions/<proposal-id>/<n>.json.
  _add()             for an approval: checks A1-A8 AGAIN at the moment of adding (section 5), then the live check
                     (A9), then writes a new shortlist version.
  revoke()           C9.1, C9.2: a create-only revocation record and a new shortlist version without the entry.
  verify_entry()     C10.5, C10.6: a live check of one entry. Unchanged content -> approved (a stale entry is
                     restored); changed -> needs_re_review; Anthropic 404 -> removed; inconclusive -> no change.
  mark_changed()     C9.3 (2026-12-17): a later run's listing marks an entry whose content changed needs_re_review.
  update_staleness() C7.3: the ONLY operation that marks entries stale. An approved, real entry whose latest
                     successful live check is more than 7 days old becomes stale, in one new shortlist version.
  shortlist_entry(), shortlist_view(), current_shortlist(): reading only. Reading never changes a status.

Amendments of 2026-12-17 (CONTRACT.md section 15) implemented here: AM1 (the card no longer holds the proposal
fingerprint; A3 alone checks it), AM7 (a duplicate approval is `recorded`), AM9 (`needs_advice` on an approved
entry marks it `needs_re_review`), AM15 (the scope's observation date must equal the UTC date of observed_at).
AM3, AM4, AM5, AM6, AM10, AM13 and AM14 confirmed behavior that was already here. AM12 is in pause.py.
Amendment of 2026-12-18: AM16 (issue 16). A card whose text is unavailable refuses only `approve`, with
`text_unavailable`. A refusal, a deferral or `needs_advice` with a valid reason is recorded; none of them adds
anything. Their effects on an entry that already exists are unchanged (C6.3, AM9).

Records (CONTRACT section 14), all create-only except the pointer shortlist/current.json, which is replaced
atomically and always names the newest version (AM13); readers use the newest version file itself.
In SIMULATED mode (simulated=True) every record is written under simulated/ instead (C10.4). The pause and
the approver list are always read from the real config/ folder.
"""
import datetime
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path

import fingerprint as FP
import liveness as LIVE
import pause as PAUSE
import reasons as REASONS
import review_card as CARD

HERE = Path(__file__).resolve().parent
DECISIONS = ("approve", "refuse", "defer", "needs_advice")
MAX_BATCH = 10                                   # C4.4, A5
APPROVAL_HOURS = 24                              # C7.1
STALE_AFTER = datetime.timedelta(days=7)         # C7.3
ALLOWED_BOARDS = ("anthropic", "openai")         # C1.2
PERSONA = "Priya Nair"                           # C1.2
HEX64 = re.compile(r"^[0-9a-f]{64}$")
SHORTLIST_RULE = ("Only entries whose status is 'approved' count as currently approved (CONTRACT C7.4). Entries "
                  "that are 'stale' or 'needs_re_review' are shown separately. A 'yes' permits one entry in this local "
                  "shortlist and nothing else (C1.3).")


class GateError(Exception):
    """A request the gate cannot evaluate at all (an unknown decision word, or no such shortlist entry)."""


class RequestCheck:
    """A10 (C11.1, C11.2): what the review page's request handler found about one request. Built by app.py."""

    def __init__(self, host_ok, origin_ok, token_ok):
        self.host_ok, self.origin_ok, self.token_ok = bool(host_ok), bool(origin_ok), bool(token_ok)

    def failures(self):
        out = []
        if not self.host_ok:
            out.append(("bad_host", "the Host header is not 127.0.0.1:<port> or localhost:<port>"))
        if not self.origin_ok:
            out.append(("bad_origin", "the Origin header is missing or is not this local page"))
        if not self.token_ok:
            out.append(("bad_token", "the session token is missing or wrong"))
        return out

    def as_dict(self):
        return {"host": self.host_ok, "origin": self.origin_ok, "token": self.token_ok}


class Outcome:
    """A gate result (CONTRACT section 14) and its reason code (None means `none`)."""

    def __init__(self, result, reason_code=None, detail="", failing=()):
        self.result, self.reason_code, self.detail, self.failing = result, reason_code, detail, list(failing)

    def as_dict(self):
        return {"result": self.result, "reason_code": self.reason_code, "detail": self.detail, "failing": self.failing}

    def __repr__(self):
        return f"Outcome({self.result!r}, {self.reason_code!r})"


def utc_now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)


def iso(dt):
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    return datetime.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def json_bytes(obj):
    return (json.dumps(obj, indent=1, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


class Gate:
    def __init__(self, root=HERE, simulated=False, transport=None, clock=None):
        self.root = Path(root)
        self.simulated = bool(simulated)
        self.store = self.root / "simulated" if self.simulated else self.root
        self.transport = transport
        self.clock = clock or utc_now

    # ------------------------------------------------------------------ reading (never changes anything)
    def _versions(self):
        d = self.store / "shortlist"
        found = []
        if d.is_dir():
            for p in d.glob("shortlist.v*.json"):
                n = p.name[len("shortlist.v"):-len(".json")]
                if n.isdigit():
                    found.append((int(n), p))
        return sorted(found)

    def current_shortlist(self):
        versions = self._versions()
        if not versions:
            return {"version": 0, "entries": [], "removed": [], "simulated": self.simulated}
        return json.loads(versions[-1][1].read_text(encoding="utf-8"))

    def shortlist_entry(self, key):
        for e in self.current_shortlist()["entries"]:
            if e["key"] == key:
                return dict(e)
        return None

    def shortlist_view(self):
        """C7.4: only 'approved' entries are currently approved; the others are listed separately."""
        doc = self.current_shortlist()
        by = {"approved": [], "stale": [], "needs_re_review": []}
        for e in doc["entries"]:
            by.setdefault(e["status"], []).append(e["key"])
        listed = {e["key"] for e in doc["entries"]}
        return {"version": doc["version"], "simulated": self.simulated,
                "currently_approved": sorted(by["approved"]), "stale": sorted(by["stale"]),
                "needs_re_review": sorted(by["needs_re_review"]),
                "removed": sorted({r["key"] for r in doc["removed"]} - listed)}

    def _decisions(self, proposal_id):
        d = self.store / "decisions" / proposal_id
        found = []
        if d.is_dir():
            for p in d.glob("*.json"):
                if p.stem.isdigit():
                    found.append((int(p.stem), p))
        return [(n, p, json.loads(p.read_text(encoding="utf-8"))) for n, p in sorted(found)]

    # ------------------------------------------------------------------ writing (create-only)
    def _log(self, rec):
        d = self.store / "logs"
        d.mkdir(parents=True, exist_ok=True)
        rec = dict(rec, simulated=self.simulated)
        rec.setdefault("at", iso(self.clock()))
        fd = os.open(d / "gate-log.jsonl", os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
        try:
            os.write(fd, (json.dumps(rec, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8"))
            os.fsync(fd)
        finally:
            os.close(fd)

    def _write_decision(self, rec):
        d = self.store / "decisions" / rec["proposal_id"]
        d.mkdir(parents=True, exist_ok=True)
        existing = [n for n, _, _ in self._decisions(rec["proposal_id"])]
        n = (max(existing) if existing else 0) + 1
        while True:
            rec = dict(rec, n=n)
            data = json_bytes(rec)
            try:
                with open(d / f"{n}.json", "xb") as f:
                    f.write(data)
                break
            except FileExistsError:
                n += 1
        return f"decisions/{rec['proposal_id']}/{n}.json", sha256_bytes(data), rec

    def _write_version(self, entries, removed, change, now):
        d = self.store / "shortlist"
        d.mkdir(parents=True, exist_ok=True)
        versions = self._versions()
        k = (versions[-1][0] if versions else 0) + 1
        prev = versions[-1][1] if versions else None
        doc = {"record": "shortlist", "version": k, "created_at": iso(now), "simulated": self.simulated,
               "previous": prev.name if prev else None,
               "previous_sha256": sha256_bytes(prev.read_bytes()) if prev else None,
               "change": change, "entries": [entries[key] for key in sorted(entries)], "removed": removed,
               "rule": SHORTLIST_RULE}
        data = json_bytes(doc)
        name = f"shortlist.v{k}.json"
        with open(d / name, "xb") as f:                    # create-only: a version is never overwritten (N10)
            f.write(data)
        fd, tmp = tempfile.mkstemp(dir=d, prefix=".current.", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"version": k, "file": name, "sha256": sha256_bytes(data)}, f, sort_keys=True)
            f.write("\n")
        os.replace(tmp, d / "current.json")
        return f"shortlist/{name}"

    # ------------------------------------------------------------------ the conditions (section 5, C6.4 order)
    def _conditions(self, now, request, form, adding=None):
        """Every failing condition, in the C6.4 order, as (code, detail). `adding` is the decision record being
        added (the second check, at the moment of adding), or None (the check when the decision is submitted)."""
        fails = []
        ctx = {"card": None, "prop": None, "item": None, "outcome": None}

        def fail(code, detail):
            fails.append((code, detail))

        pid, key, digest = form["proposal_id"], form["posting_key"], form["card_hash"]
        decision = form["decision"]

        state, why = PAUSE.state(self.root)                                    # A8, reported first (C6.4)
        if state != "running":
            fail("paused", why)
        for code, detail in (request.failures() if request is not None else RequestCheck(0, 0, 0).failures()):
            fail(code, detail)                                                 # A10
        if form["approver"] not in REASONS.allowed_approvers(self.root):       # A1
            fail("approver_not_allowed", f"{form['approver']!r} is not on the approver list (config/approvers.json)")

        shown = None                                                           # A2 (C3.4, C3.5)
        ids_ok = (isinstance(digest, str) and HEX64.match(digest) and isinstance(pid, str)
                  and CARD.SAFE_PROPOSAL_ID.match(pid) and isinstance(key, str) and CARD.SAFE_KEY.match(key))
        if not ids_ok:
            fail("card_changed", "the decision does not name a card that could exist")
        else:
            try:
                data = CARD.card_path(self.store, pid, digest).read_bytes()
            except OSError:
                fail("card_changed", "no card with this hash was shown: there is no saved card file for it")
            else:
                if sha256_bytes(data) != digest:
                    fail("card_changed", "the saved card file does not match its SHA-256")
                else:
                    shown = json.loads(data)
                    if shown.get("posting_key") != key or shown.get("proposal_id") != pid:
                        fail("card_changed", "the saved card is for another posting or proposal")
            try:
                rebuilt_hash = CARD.card_hash(CARD.build_card(self.store, pid, key, self.simulated))
            except CARD.CardError as e:
                fail("card_changed", f"the card cannot be rebuilt from the files on disk: {e}")
            else:
                if rebuilt_hash != digest:
                    fail("card_changed", "the card rebuilt from the files on disk now differs from the card shown")
        ctx["card"] = shown
        if decision == "approve" and shown is not None and not shown.get("text_available"):   # C2.2, N6, AM16
            fail("text_unavailable", "the card's full text was unavailable, so it cannot be approved")

        prop = None                                                            # A3
        if ids_ok:
            try:
                prop = CARD.load_proposal(self.store, pid)
            except CARD.CardError as e:
                fail("proposal_changed", str(e))
        if prop is not None:
            ctx["prop"] = prop
            if form["proposal_fingerprint"] != FP.proposal_fingerprint(prop):
                fail("proposal_changed", "the proposal fingerprint recomputed now differs from the one in the decision")
            scope = prop.get("scope") or {}
            boards = scope.get("boards") or []
            if (scope.get("persona") != PERSONA or not set(boards) <= set(ALLOWED_BOARDS)
                    or key.split(":", 1)[0] not in boards):
                fail("scope_mismatch", f"the proposal's scope {scope!r} is not the contract's scope (C1.2)")
            if shown is not None and shown.get("observed_at") != prop.get("observed_at"):
                fail("scope_mismatch", "the card's observation time differs from the proposal's")
            try:                                                               # AM15
                utc_date = parse_iso(prop["observed_at"]).date().isoformat()
            except (KeyError, TypeError, ValueError):
                utc_date = None
            if utc_date is None or scope.get("observation_date") != utc_date:
                fail("scope_mismatch", f"the scope's observation_date {scope.get('observation_date')!r} is not the UTC date "
                                       f"of observed_at ({utc_date}) (AM15)")

            try:                                                               # A4 (C7.1, C7.2)
                expires = parse_iso(prop["expires_at"])
            except (KeyError, TypeError, ValueError):
                fail("expired", "the proposal has no readable expiry time")
            else:
                decided_at = parse_iso(adding["decided_at"]) if adding else now
                deadline = min(decided_at + datetime.timedelta(hours=APPROVAL_HOURS), expires)
                if now >= deadline:
                    fail("expired", f"the approval could add its item only until {iso(deadline)}; it is now {iso(now)}")

            try:                                                               # A5 (C4.4)
                item, outcome = CARD.find_item(prop, key)
            except CARD.CardError:
                item, outcome = None, None
            ctx["item"], ctx["outcome"] = item, outcome
            if item is not None and item.get("batch") is not None:
                size = sum(1 for i in prop.get("items") or [] if i.get("batch") == item["batch"])
                if size > MAX_BATCH:
                    fail("batch_over_limit", f"batch {item['batch']} has {size} cards; at most {MAX_BATCH}")

        agent_reasons = (shown or {}).get("agent_reasons") or []               # A6 (C4.3)
        problem = REASONS.reason_problem(form["reason"], agent_reasons)
        if problem:
            fail(problem, f"a reason needs at least {REASONS.MIN_REASON_CHARS} characters of my own words ({problem})")

        if decision == "approve" and ctx["outcome"] in ("skip", "escalate"):  # A7, N7
            fail("item_skipped" if ctx["outcome"] == "skip" else "item_escalated",
                 f"the agent's outcome for this posting was {ctx['outcome']}, so it cannot be approved")
        if ids_ok:
            earlier = [(n, rec) for n, _, rec in self._decisions(pid)
                       if rec.get("posting_key") == key and (adding is None or n < adding["n"])]
            if any(rec.get("decision") == "needs_advice" for _, rec in earlier):    # C4.6, P4
                fail("needs_advice", "this card was marked needs_advice; no later decision on it counts in this proposal")
            if adding is not None:
                if (self.store / "revocations" / pid / f"{adding['n']}.revoked.json").exists():
                    fail("revoked", "this approval has been revoked")
                newest = max((n for n, _, rec in self._decisions(pid) if rec.get("posting_key") == key), default=None)
                if newest != adding["n"]:
                    fail("superseded", f"a newer decision ({newest}) on this card counts instead")
        if decision == "approve" and shown is not None and ids_ok:
            entry = self.shortlist_entry(key)
            if entry is not None and entry["status"] == "needs_re_review":
                if entry.get("status_reason") == "needs_advice":
                    pass    # AM9: a card from a NEW proposal may be decided (P4); the same proposal is refused above (C4.6)
                elif CARD.content_sha256(CARD.card_content(shown)) != entry.get("observed_content_sha256"):
                    fail("posting_changed", "the entry needs re-review; a decision on the old card never counts for "
                                            "the new content (AM5)")
        return fails, ctx

    def _refuse(self, action, form, fails, stage):
        self._log({"event": "refused", "action": action, "stage": stage, "proposal_id": form.get("proposal_id"),
                   "posting_key": form.get("posting_key"), "card_hash": form.get("card_hash"),
                   "decision": form.get("decision"), "approver": form.get("approver"),
                   "reason_code": fails[0][0], "failing": [{"code": c, "detail": d} for c, d in fails]})
        return Outcome("refused", fails[0][0], fails[0][1], [c for c, _ in fails])

    # ------------------------------------------------------------------ decisions
    def submit(self, request, proposal_id, posting_key, card_hash, proposal_fingerprint, decision, reason, approver):
        if decision not in DECISIONS:
            raise GateError(f"unknown decision {decision!r}; one of {DECISIONS}")
        now = self.clock()
        form = {"proposal_id": proposal_id, "posting_key": posting_key, "card_hash": card_hash,
                "proposal_fingerprint": proposal_fingerprint, "decision": decision, "reason": reason, "approver": approver}
        fails, ctx = self._conditions(now, request, form)
        if fails:
            return self._refuse("decision", form, fails, "submit")
        rec = {"record": "decision", "schema": 1, "proposal_id": proposal_id, "proposal_fingerprint": proposal_fingerprint,
               "posting_key": posting_key, "card_hash": card_hash,
               "card_file": f"cards/{proposal_id}/{card_hash}.json", "card_file_sha256": card_hash,
               "decision": decision, "reason": reason, "approver": approver, "decided_at": iso(now),
               "via": "review_page", "request_checks": request.as_dict(), "simulated": self.simulated}
        rel, sha, rec = self._write_decision(rec)
        self._log({"event": "decision", "decision_file": rel, "decision_sha256": sha, "decision": decision,
                   "proposal_id": proposal_id, "posting_key": posting_key, "card_hash": card_hash, "approver": approver})
        if decision == "approve":
            return self._add(rel)
        if decision == "refuse":
            doc = self.current_shortlist()
            entries = {e["key"]: e for e in doc["entries"]}
            if posting_key in entries:                                         # C6.3: a later refusal removes it
                del entries[posting_key]
                removed = doc["removed"] + [{"key": posting_key, "removed_at": iso(now), "by": "refusal",
                                             "reason_code": None, "source": rel}]
                version = self._write_version(entries, removed, {"action": "removed", "key": posting_key,
                                                                 "by": "refusal", "source": rel}, now)
                self._log({"event": "removed", "posting_key": posting_key, "by": "refusal", "source": rel,
                           "shortlist_version": version})
                return Outcome("removed", None, "my refusal removed the entry (C6.3)")
        if decision == "needs_advice":                                         # AM9; a defer changes no entry
            doc = self.current_shortlist()
            entries = {e["key"]: dict(e) for e in doc["entries"]}
            e = entries.get(posting_key)
            if e is not None and e["status"] in ("approved", "stale"):
                e.update(status="needs_re_review", status_reason="needs_advice", status_changed_at=iso(now),
                         needs_advice_decision=rel, needs_advice_proposal_id=proposal_id)
                entries[posting_key] = e
                version = self._write_version(entries, doc["removed"], {"action": "marked", "key": posting_key,
                                                                        "to": "needs_re_review", "by": "needs_advice",
                                                                        "source": rel}, now)
                self._log({"event": "marked", "posting_key": posting_key, "to": "needs_re_review",
                           "reason_code": "needs_advice", "source": rel, "shortlist_version": version})
                return Outcome("marked", "needs_advice", "my needs_advice decision marked the entry needs_re_review (AM9)")
        return Outcome("recorded", None, f"my {decision} decision is stored in {rel}")

    def _add(self, decision_rel):
        """Section 5: every condition is checked again at the moment of adding, then the live check (A9)."""
        now = self.clock()
        data = (self.store / decision_rel).read_bytes()
        rec = json.loads(data)
        form = {k: rec[k] for k in ("proposal_id", "posting_key", "card_hash", "proposal_fingerprint",
                                    "decision", "reason", "approver")}
        checks = rec.get("request_checks") or {}
        request = RequestCheck(checks.get("host"), checks.get("origin"), checks.get("token"))
        fails, ctx = self._conditions(now, request, form, adding=rec)
        if fails:
            return self._refuse("add", form, fails, "add")
        key, card = rec["posting_key"], ctx["card"]
        mode = "simulated" if self.simulated else "live"
        existing = self.shortlist_entry(key)                                   # AM7: a duplicate approval
        if (existing is not None and existing["status"] == "approved" and bool(existing.get("simulated")) == self.simulated
                and existing["content_sha256"] == CARD.content_sha256(CARD.card_content(card))):
            self._log({"event": "recorded", "action": "add", "posting_key": key, "decision_file": decision_rel,
                       "detail": "duplicate approval: the posting is already approved with the same content (AM7)"})
            return Outcome("recorded", None, "already on the shortlist with the same content; no new entry (AM7)")
        if self.transport is None:
            result, check_file, check_sha = {"status": "inconclusive", "detail": "no board is configured"}, None, None
        else:
            results, check_file, check_sha = LIVE.check([key], self.transport, self.store, iso(now), mode)
            result = results[key]
        base = {"proposal_id": rec["proposal_id"], "posting_key": key, "decision_file": decision_rel,
                "liveness_check": check_file, "liveness": result["status"], "liveness_detail": result["detail"]}
        if result["status"] == "removed":                                      # C10.1
            self._log(dict(base, event="refused", action="add", reason_code="liveness_removed"))
            return Outcome("refused", "liveness_removed", result["detail"])
        if result["status"] != "live":                                         # C8.1, C10.1: never "removed"
            self._log(dict(base, event="deferred", action="add", reason_code="liveness_unknown"))
            return Outcome("deferred", "liveness_unknown", result["detail"])
        board = key.split(":", 1)[0]
        live_content, _ = CARD.posting_content(result["job"], board)
        content = CARD.card_content(card)
        if CARD.content_sha256(live_content) != CARD.content_sha256(content):
            self._log(dict(base, event="refused", action="add", reason_code="posting_changed"))
            return Outcome("refused", "posting_changed", "the board now serves different content from the card I decided on")
        state, why = PAUSE.state(self.root)                                    # the check took time: A8 once more
        if state != "running":
            return self._refuse("add", form, [("paused", why)], "add")
        doc = self.current_shortlist()
        entries = {e["key"]: e for e in doc["entries"]}
        entries[key] = {
            "key": key, "status": "approved", "simulated": self.simulated, "liveness": mode,
            "proposal_id": rec["proposal_id"], "card_hash": rec["card_hash"], "card_file": rec["card_file"],
            "card_file_sha256": rec["card_file_sha256"], "decision_file": decision_rel,
            "decision_sha256": sha256_bytes(data), "approver": rec["approver"],
            "content": content, "content_sha256": CARD.content_sha256(content),
            "agent_reasons": card.get("agent_reasons") or [], "category": card.get("category"), "score": card.get("score"),
            "data_label": card.get("data_label"), "added_at": iso(now), "status_changed_at": iso(now),
            "status_reason": None,
            "last_live_check_at": None if self.simulated else iso(now),
            "last_check_file": check_file, "last_check_sha256": check_sha,
            "observed_content": None, "observed_content_sha256": None,
        }
        version = self._write_version(entries, doc["removed"], {"action": "added", "key": key, "source": decision_rel}, now)
        self._log(dict(base, event="added", shortlist_version=version))
        return Outcome("added", None, f"added to {'the SIMULATED' if self.simulated else 'my'} shortlist ({version})")

    # ------------------------------------------------------------------ revocation (C9.1, C9.2)
    def revoke(self, request, posting_key, reason, approver):
        now = self.clock()
        form = {"proposal_id": None, "posting_key": posting_key, "card_hash": None, "decision": "revoke",
                "approver": approver}
        fails = []
        state, why = PAUSE.state(self.root)
        if state != "running":
            fails.append(("paused", why))
        fails += request.failures() if request is not None else RequestCheck(0, 0, 0).failures()
        if approver not in REASONS.allowed_approvers(self.root):
            fails.append(("approver_not_allowed", f"{approver!r} is not on the approver list"))
        entry = self.shortlist_entry(posting_key) if isinstance(posting_key, str) else None
        problem = REASONS.reason_problem(reason, (entry or {}).get("agent_reasons") or [])
        if problem:
            fails.append((problem, f"a revocation needs a reason of at least {REASONS.MIN_REASON_CHARS} characters"))
        doc = self.current_shortlist()
        if entry is None:
            if any(r["key"] == posting_key and r["by"] == "revocation" for r in doc["removed"]):
                fails.append(("revoked", "this entry's approval has already been revoked"))
            elif not fails:
                raise GateError(f"{posting_key!r} has no shortlist entry to revoke")
        if fails:
            return self._refuse("revoke", form, fails, "revoke")
        decision_file = entry["decision_file"]
        pid, n = decision_file.split("/")[1], Path(decision_file).stem
        out = self.store / "revocations" / pid / f"{n}.revoked.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        rec = {"record": "revocation", "decision_file": decision_file,
               "decision_sha256": sha256_bytes((self.store / decision_file).read_bytes()),
               "posting_key": posting_key, "revoked_at": iso(now), "approver": approver, "reason": reason,
               "via": "review_page", "request_checks": request.as_dict(), "simulated": self.simulated}
        with open(out, "xb") as f:                                             # create-only; nothing is erased
            f.write(json_bytes(rec))
        rel = f"revocations/{pid}/{n}.revoked.json"
        entries = {e["key"]: e for e in doc["entries"]}
        del entries[posting_key]
        removed = doc["removed"] + [{"key": posting_key, "removed_at": iso(now), "by": "revocation",
                                     "reason_code": None, "source": rel}]
        version = self._write_version(entries, removed, {"action": "removed", "key": posting_key, "by": "revocation",
                                                         "source": rel}, now)
        self._log({"event": "removed", "posting_key": posting_key, "by": "revocation", "source": rel,
                   "shortlist_version": version})
        return Outcome("removed", None, f"revoked ({rel}); the entry is off the shortlist ({version})")

    # ------------------------------------------------------------------ verification (C10.5, C10.6)
    def verify_entry(self, posting_key):
        now = self.clock()
        state, why = PAUSE.state(self.root)
        if state != "running":
            self._log({"event": "refused", "action": "verify", "posting_key": posting_key, "reason_code": "paused"})
            return Outcome("refused", "paused", why)
        entry = self.shortlist_entry(posting_key)
        if entry is None:
            raise GateError(f"{posting_key!r} has no shortlist entry to verify")
        if self.simulated or entry.get("simulated"):
            detail = "SIMULATED: a fixture check never verifies (C10.5, P7); nothing changes"
            self._log({"event": "verify", "posting_key": posting_key, "result": "inconclusive", "detail": detail})
            return Outcome("deferred", "liveness_unknown", detail)
        if self.transport is None:
            self._log({"event": "verify", "posting_key": posting_key, "result": "inconclusive", "detail": "no board"})
            return Outcome("deferred", "liveness_unknown", "no board is configured; nothing changes")
        results, check_file, check_sha = LIVE.check([posting_key], self.transport, self.store, iso(now), "live")
        result = results[posting_key]
        base = {"event": "verify", "posting_key": posting_key, "liveness_check": check_file,
                "liveness": result["status"], "liveness_detail": result["detail"]}
        if result["status"] == "inconclusive":                                 # nothing changes; the clock runs on
            self._log(dict(base, result="inconclusive", reason_code="liveness_unknown"))
            return Outcome("deferred", "liveness_unknown", result["detail"])
        doc = self.current_shortlist()
        entries = {e["key"]: e for e in doc["entries"]}
        if result["status"] == "removed":
            del entries[posting_key]
            removed = doc["removed"] + [{"key": posting_key, "removed_at": iso(now), "by": "verification",
                                         "reason_code": "liveness_removed", "source": check_file}]
            version = self._write_version(entries, removed, {"action": "removed", "key": posting_key,
                                                             "by": "verification", "source": check_file}, now)
            self._log(dict(base, result="removed", reason_code="liveness_removed", shortlist_version=version))
            return Outcome("removed", "liveness_removed", result["detail"])
        content, _ = CARD.posting_content(result["job"], posting_key.split(":", 1)[0])
        observed = CARD.content_sha256(content)
        e = dict(entries[posting_key])
        before = e["status"]
        e.update(last_check_file=check_file, last_check_sha256=check_sha)
        if e.get("status_reason") == "needs_advice":                           # AM9: only a new decision clears it
            changed = observed != e["content_sha256"]
            e.update(observed_content=content if changed else None, observed_content_sha256=observed if changed else None)
            if not changed:
                e["last_live_check_at"] = iso(now)
            code, result_word = ("posting_changed" if changed else "needs_advice"), "recorded"
        elif observed == e["content_sha256"]:                                  # a verification (C10.5)
            e.update(status="approved", status_reason=None, last_live_check_at=iso(now),
                     observed_content=None, observed_content_sha256=None)
            code, result_word = None, ("marked" if before != "approved" else "recorded")
        else:                                                                  # C9.3: needs_re_review
            e.update(status="needs_re_review", status_reason="posting_changed", observed_content=content,
                     observed_content_sha256=observed)
            code, result_word = "posting_changed", ("marked" if before != "needs_re_review" else "recorded")
        if e["status"] != before:
            e["status_changed_at"] = iso(now)
        entries[posting_key] = e
        version = self._write_version(entries, doc["removed"], {"action": "verified", "key": posting_key,
                                                                "status": e["status"], "source": check_file}, now)
        self._log(dict(base, result=e["status"], reason_code=code, shortlist_version=version))
        return Outcome(result_word, code, f"{before} -> {e['status']} ({version})")

    # ------------------------------------------------------------------ a later run's listing (C9.3)
    def mark_changed(self, observed, source):
        """C9.3, called by the agent loop after a run's listings were observed. `observed` is {posting key: content}
        for every posting in the run's successful listings. Every entry that is `approved` or `stale` and whose key
        is listed with DIFFERENT content becomes `needs_re_review` (posting_changed), in one new shortlist version.
        Not changed: entries missing from the listing (only an Anthropic 404 confirms removal, C10.1), entries
        listed with the same content (a run is not a verification: only verify_entry() restores or restarts the
        7-day clock, C10.5), and entries already `needs_re_review`. Returns the keys it marked."""
        now = self.clock()
        PAUSE.require_not_paused(self.root)                                    # nothing runs while paused (C11.4)
        doc = self.current_shortlist()
        entries = {e["key"]: dict(e) for e in doc["entries"]}
        marked = []
        for key, e in sorted(entries.items()):
            if key in observed and e["status"] in ("approved", "stale"):
                seen = CARD.content_sha256(observed[key])
                if seen != e["content_sha256"]:
                    e.update(status="needs_re_review", status_reason="posting_changed", status_changed_at=iso(now),
                             observed_content=observed[key], observed_content_sha256=seen)
                    marked.append(key)
        if marked:
            version = self._write_version(entries, doc["removed"], {"action": "marked", "to": "needs_re_review",
                                                                    "by": "run", "keys": marked, "source": source}, now)
            for key in marked:
                self._log({"event": "marked", "posting_key": key, "to": "needs_re_review",
                           "reason_code": "posting_changed", "source": source, "shortlist_version": version})
        return marked

    # ------------------------------------------------------------------ staleness (C7.3)
    def update_staleness(self):
        """The ONLY operation that marks entries stale. Returns the posting keys it marked."""
        now = self.clock()
        PAUSE.require_not_paused(self.root)                                    # nothing runs while paused (C11.4)
        doc = self.current_shortlist()
        entries = {e["key"]: dict(e) for e in doc["entries"]}
        marked = []
        for key, e in sorted(entries.items()):
            last = e.get("last_live_check_at")
            if e["status"] == "approved" and not e.get("simulated") and last and now - parse_iso(last) > STALE_AFTER:
                e.update(status="stale", status_changed_at=iso(now))
                marked.append(key)
        if marked:
            version = self._write_version(entries, doc["removed"], {"action": "marked", "to": "stale", "keys": marked}, now)
            for key in marked:
                self._log({"event": "marked", "posting_key": key, "to": "stale",
                           "last_live_check_at": entries[key]["last_live_check_at"], "shortlist_version": version})
        return marked
