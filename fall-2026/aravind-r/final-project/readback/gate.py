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
from .inputs import load_dataset, project_relative, resolve_recorded
from .ledger import Ledger, LedgerError
from .loop import DISPLAY_KEYS, latest_rubric, run_base_rubric, write_card
from .policy import GuardedWriter
from .prompts import parse_analyst

SHA = re.compile(r"^[0-9a-f]{64}$")


class GateRefused(Exception):
    def __init__(self, result, message):
        Exception.__init__(self, message)
        self.result = result


def card_reading(entries, card):
    """Who wrote a card's proposed text and which reading it implements, read from the ledger only.

    Returns {"provenance", "author", "implements", "source_seq", "card_sha256"}:
    - provenance "analyst": implements comes from the analyst.reply that card.created points to,
      and only if that reply's phrase, question and proposed_text equal the card's;
    - provenance "human_rewrite": implements is the --answer given at rewrite time, or None;
    - a card whose card.created records no provenance (drafted before this was logged, such as
      r0-C2-1) has provenance None and no recorded reading.
    card_sha256 is the digest card.created recorded for this card id.
    """
    info = {"provenance": None, "author": None, "implements": None, "source_seq": None, "card_sha256": None}
    created = [e for e in entries if e["type"] == "card.created" and e["payload"].get("card_id") == card.get("card_id")]
    if not created:
        return info
    p = created[-1]["payload"]
    info.update(card_sha256=p.get("card_sha256"), provenance=p.get("provenance"), author=p.get("author"))
    if info["provenance"] == "human_rewrite":
        info["implements"] = p.get("implements") if p.get("implements") in ("A", "B") else None
        info["source_seq"] = p.get("rewrite_seq")
    elif info["provenance"] == "analyst":
        seq = p.get("analyst_reply_seq")
        reply = next((e for e in entries if e["seq"] == seq and e["type"] == "analyst.reply"), None)
        if reply is not None:
            obj, _ = parse_analyst(reply["payload"].get("reply"))
            if obj is not None and all(obj[k] == card.get(k) for k in ("phrase", "question", "proposed_text")):
                info["implements"], info["source_seq"] = obj["implements"], seq
    return info


class Gate(object):
    def __init__(self, run_dir):
        self.run_dir = Path(run_dir).resolve()
        self.ledger_path = self.run_dir / "ledger.jsonl"
        if not Ledger.verify(self.ledger_path):
            raise LedgerError("%s is missing or fails verification" % project_relative(self.ledger_path))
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
        info = card_reading(self._entries(), card)
        if (not SHA.match(sha or "") or sha != digest or card.get("card_sha256") != digest
                or info["card_sha256"] != digest):
            self._record(card_id, action, "refused_hash_mismatch", card_sha256=digest, **given)
            raise GateRefused("refused_hash_mismatch", "the digest does not match the card's display bytes")
        old, phrase = card["old_text"], card["phrase"]

        if action == "rewrite":
            if answer not in (None, "A", "B"):
                self._record(card_id, action, "refused_invalid_answer", card_sha256=digest, **given)
                raise GateRefused("refused_invalid_answer", "--answer must be A or B")
            if not check_edit(old, phrase, text or "") or "|" in text or "\n" in text:
                self._record(card_id, action, "refused_edit_boundary", card_sha256=digest, **given)
                raise GateRefused("refused_edit_boundary", "the rewrite must change only the phrase %r" % phrase)
            n = sum(1 for e in self._entries() if e["type"] == "card.created") + 1
            new_display = dict(display, card_id="r%d-%s-%d" % (self._round(), card["clause_id"], n),
                               proposed_text=text)
            new_card, new_digest = write_card(self.writer, self.ledger, self.run_dir, new_display, seeded=self.seeded)
            dec = self._record(card_id, action, "rewritten", card_sha256=digest, new_card_id=new_display["card_id"],
                               new_card_sha256=new_digest, author="human", implements=answer)
            self.ledger.append("card.created", {"card_id": new_display["card_id"], "card_sha256": new_digest,
                                                "clause": card["clause_id"], "round": self._round(),
                                                "item_ids": card["item_ids"], "supersedes": card_id,
                                                "provenance": "human_rewrite", "author": "human",
                                                "implements": answer, "rewrite_seq": dec["seq"],
                                                **({"label": "SEEDED"} if self.seeded else {})})
            return "rewritten", new_card

        if action == "approve":
            if answer not in ("A", "B"):
                self._record(card_id, action, "refused_invalid_answer", card_sha256=digest, **given)
                raise GateRefused("refused_invalid_answer", "--approve needs --answer A or B")
            impl, declared = info["implements"], None
            if info["provenance"] == "human_rewrite" and impl is None:
                declared = answer  # the human author's declaration, recorded with the approval
            elif impl is None:
                self._record(card_id, action, "refused_reading_unrecorded", card_sha256=digest, answer=answer,
                             provenance=info["provenance"])
                raise GateRefused("refused_reading_unrecorded",
                                  "the ledger records no reading for this card's proposed text, so --answer %s "
                                  "cannot be checked against it; nothing was written. Use --rewrite TEXT "
                                  "[--answer A|B] to write the wording you mean" % answer)
            elif impl != answer:
                self._record(card_id, action, "refused_answer_mismatch", card_sha256=digest, answer=answer,
                             implements=impl, provenance=info["provenance"], source_seq=info["source_seq"])
                raise GateRefused("refused_answer_mismatch",
                                  "the proposed text implements reading %s (ledger seq %s), not %s; nothing was "
                                  "written. To adopt reading %s, use --rewrite TEXT --answer %s with your own "
                                  "wording" % (impl, info["source_seq"], answer, answer, answer))
            proposed = card["proposed_text"]
            if not check_edit(old, phrase, proposed) or rubric.clause(card["clause_id"]).text != old:
                self._record(card_id, action, "refused_edit_boundary", card_sha256=digest, **given)
                raise GateRefused("refused_edit_boundary", "the proposed text no longer fits the current clause")
            data = rubric.with_clause_text(card["clause_id"], proposed)
            name = "rubric-v%d.md" % (nv + 1)
            self.writer.write(self.run_dir / name, data, version=True)
            self._record(card_id, action, "applied", card_sha256=digest, answer=answer, rubric_version=name,
                         rubric_sha256=sha256_hex(data), base_rubric_sha256=rubric.sha256,
                         provenance=info["provenance"], author=info["author"], implements=impl,
                         declared_implements=declared, source_seq=info["source_seq"])
            return "applied", {"rubric_version": name, "rubric_sha256": sha256_hex(data)}

        if action in ("refuse", "defer"):
            result = "refused_by_pm" if action == "refuse" else "deferred_by_pm"
            self._record(card_id, action, result, card_sha256=digest)
            self.ledger.append("stop", {"reason": "human_refused" if action == "refuse" else "human_deferred",
                                        "round": self._round(), "card_id": card_id})
            return result, {}
        raise ValueError("unknown action %r" % action)
