"""The human gate (CONTRACT.md §10).

The gate owns card and decision state. A decision names a card and the SHA-256 the
approver saw. Checks, in order: the card exists; it is the active card (not rewritten,
not decided) and was made against the current rubric base -> else refused_stale_card; the
stored display bytes still hash to the stored digest and the given digest matches ->
else refused_hash_mismatch; the edit stays inside the disputed phrase. Only then does an
approval write rubric-vN.md (through GuardedWriter, version=True) and record `applied`.
"""
import re
from pathlib import Path

from .attribution import check_edit
from .canon import canonical, sha256_hex
from .inputs import load_dataset, resolve_recorded
from .ledger import Ledger, LedgerError
from .loop import DISPLAY_KEYS, latest_rubric, run_base_rubric, write_card
from .policy import GuardedWriter

SHA = re.compile(r"^[0-9a-f]{64}$")


class GateRefused(Exception):
    def __init__(self, result, message):
        Exception.__init__(self, message)
        self.result = result


class Gate(object):
    def __init__(self, run_dir):
        self.run_dir = Path(run_dir).resolve()
        self.ledger_path = self.run_dir / "ledger.jsonl"
        if not Ledger.verify(self.ledger_path):
            raise LedgerError("%s is missing or fails verification" % self.ledger_path)
        entries = Ledger.read(self.ledger_path)
        self.run_id = entries[0]["run_id"]
        start = next(e["payload"] for e in entries if e["type"] == "run.start")
        self.ds = load_dataset(resolve_recorded(start["data_root"]))
        self.base = run_base_rubric(self.ds, self.run_dir, start)
        self.seeded = bool(start.get("seeded"))
        self.ledger = Ledger(self.ledger_path, self.run_id)
        self.writer = GuardedWriter(self.run_dir.parent, record=self.ledger.record)

    def _entries(self):
        return Ledger.read(self.ledger_path)

    def active_card_id(self):
        active = None
        for e in self._entries():
            p = e["payload"]
            if e["type"] == "card.created":
                active = p["card_id"]
            elif e["type"] == "gate.decision" and p.get("card_id") == active and p["result"] in (
                    "applied", "refused_by_pm", "deferred_by_pm"):
                active = None
        return active

    def load_card(self, card_id):
        if not re.match(r"^[A-Za-z0-9._-]+$", card_id or ""):
            return None
        path = self.run_dir / "cards" / ("%s.json" % card_id)
        if not path.is_file():
            return None
        import json
        return json.loads(path.read_text(encoding="utf-8"))

    def active_card(self):
        cid = self.active_card_id()
        return self.load_card(cid) if cid else None

    def _record(self, card_id, decision, result, **extra):
        payload = dict(extra, card_id=card_id, decision=decision, result=result)
        return self.ledger.append("gate.decision", payload)

    def _round(self):
        stops = [e["payload"] for e in self._entries() if e["type"] == "stop"]
        return stops[-1]["round"] if stops else 0

    def decide(self, card_id, sha, action, answer=None, text=None):
        """action: approve | refuse | defer | rewrite. Returns (result, info dict).
        Raises GateRefused (exit 2) with the result recorded in the ledger."""
        given = {"given_sha256": sha}
        card = self.load_card(card_id)
        if card is None:
            self._record(card_id, action, "refused_unknown_card", **given)
            raise GateRefused("refused_unknown_card", "no card %r in this run" % card_id)
        rubric, nv = latest_rubric(self.ds, self.run_dir, self.base)
        if card_id != self.active_card_id() or card["rubric_sha256"] != rubric.sha256:
            self._record(card_id, action, "refused_stale_card", **given)
            raise GateRefused("refused_stale_card", "card %s is not the active card for the current rubric" % card_id)
        display = {k: card[k] for k in DISPLAY_KEYS}
        digest = sha256_hex(canonical(display))
        if not SHA.match(sha or "") or sha != digest or card.get("card_sha256") != digest:
            self._record(card_id, action, "refused_hash_mismatch", card_sha256=digest, **given)
            raise GateRefused("refused_hash_mismatch", "the digest does not match the card's display bytes")
        old, phrase = card["old_text"], card["phrase"]

        if action == "rewrite":
            if not check_edit(old, phrase, text or "") or "|" in text or "\n" in text:
                self._record(card_id, action, "refused_edit_boundary", card_sha256=digest, **given)
                raise GateRefused("refused_edit_boundary", "the rewrite must change only the phrase %r" % phrase)
            n = sum(1 for e in self._entries() if e["type"] == "card.created") + 1
            new_display = dict(display, card_id="r%d-%s-%d" % (self._round(), card["clause_id"], n),
                               proposed_text=text)
            new_card, new_digest = write_card(self.writer, self.ledger, self.run_dir, new_display, seeded=self.seeded)
            self._record(card_id, action, "rewritten", card_sha256=digest, new_card_id=new_display["card_id"],
                         new_card_sha256=new_digest)
            self.ledger.append("card.created", {"card_id": new_display["card_id"], "card_sha256": new_digest,
                                                "clause": card["clause_id"], "round": self._round(),
                                                "item_ids": card["item_ids"], "supersedes": card_id,
                                                **({"label": "SEEDED"} if self.seeded else {})})
            return "rewritten", new_card

        if action == "approve":
            if answer not in ("A", "B"):
                self._record(card_id, action, "refused_invalid_answer", card_sha256=digest, **given)
                raise GateRefused("refused_invalid_answer", "--approve needs --answer A or B")
            proposed = card["proposed_text"]
            if not check_edit(old, phrase, proposed) or rubric.clause(card["clause_id"]).text != old:
                self._record(card_id, action, "refused_edit_boundary", card_sha256=digest, **given)
                raise GateRefused("refused_edit_boundary", "the proposed text no longer fits the current clause")
            data = rubric.with_clause_text(card["clause_id"], proposed)
            name = "rubric-v%d.md" % (nv + 1)
            self.writer.write(self.run_dir / name, data, version=True)
            self._record(card_id, action, "applied", card_sha256=digest, answer=answer, rubric_version=name,
                         rubric_sha256=sha256_hex(data), base_rubric_sha256=rubric.sha256)
            return "applied", {"rubric_version": name, "rubric_sha256": sha256_hex(data)}

        if action in ("refuse", "defer"):
            result = "refused_by_pm" if action == "refuse" else "deferred_by_pm"
            self._record(card_id, action, result, card_sha256=digest)
            self.ledger.append("stop", {"reason": "human_refused" if action == "refuse" else "human_deferred",
                                        "round": self._round(), "card_id": card_id})
            return result, {}
        raise ValueError("unknown action %r" % action)
