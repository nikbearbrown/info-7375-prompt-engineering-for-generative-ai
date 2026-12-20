"""Static HTML reports generated from ledgers, plus a "Start here" index. No JavaScript.

Per run (`report --run DIR`): a plain-English account of what happened, generated from the
ledger; the labels (LIVE / FIXTURE / SEEDED / INJECTED) and ledger integrity; the clause × item
agreement heatmap per round, linked to the evidence, with a glossary; each gate card written
for a reader who is not an engineer (the question, both readings with their quotes, which
reading the proposal implements as recorded in the ledger, the edit as before/after, the exact
gate command with its hash), followed by the exact display bytes the digest covers; the
decisions; the run summary; how to use Readback; the loop timeline; and the evidence for every
graded pair (verdicts, tests, citations, quote checks, quarantines labelled INJECTED or natural).

Index (`report --index OUT_ROOT`): the runs under OUT_ROOT whose ledgers are committed to git,
each with labels, stop reason and a one-line result, and the planted evaluation's summary.

Everything shown is read from ledgers, card files and result.json; nothing is inferred beyond
what those record.
"""
import datetime as dt
import html
import json
import os
import shlex
import subprocess
import sys
from pathlib import Path

from .canon import canonical
from .gate import card_reading
from .inputs import project_relative
from .ledger import Ledger
from .loop import DISPLAY_KEYS
from .policy import GuardedWriter, PolicyDenied

CSS = """
body{font:15px/1.45 system-ui,-apple-system,Segoe UI,sans-serif;margin:0;color:#1d1d1f;background:#fafaf7}
main{max-width:1100px;margin:0 auto;padding:24px}
h1{font-size:24px;margin:0 0 4px}h2{font-size:18px;margin:32px 0 8px;border-bottom:1px solid #ddd;padding-bottom:4px}
h3{font-size:15px;margin:18px 0 6px}h4{font-size:14px;margin:0 0 6px}
.label{display:inline-block;padding:2px 8px;border-radius:4px;font-weight:600;font-size:13px;background:#333;color:#fff;margin-right:4px}
.label.FIXTURE{background:#6b4fbb}.label.LIVE{background:#0a7d4f}.label.RECORDED{background:#a05a00}.label.SEEDED{background:#b00058}.label.SEEDED-base{background:#7a2a55}
.label.INJECTED{background:#b00020}.label.BASELINE{background:#555}
.bad{color:#b00020;font-weight:600}.ok{color:#0a7d4f;font-weight:600}
table{border-collapse:collapse;margin:8px 0;font-size:14px}th,td{border:1px solid #d6d6d0;padding:4px 8px;text-align:left;vertical-align:top}
th{background:#f0f0ea}
td.cell{text-align:center;min-width:92px}td.cell a{color:inherit;text-decoration:none;display:block}
.agree-pass{background:#d8f0e0}.agree-fail{background:#e4e4e4}.split{background:#ffd98a;font-weight:600}.incomplete{background:#f7c6cc}
pre{white-space:pre-wrap;word-break:break-word;background:#fff;border:1px solid #ccc;padding:10px;font-size:13px}
ol.how li{margin:4px 0}code{background:#eee;padding:1px 4px;border-radius:3px;font-size:13px}
.ev{background:#fff;border:1px solid #e0e0da;padding:8px 12px;margin:8px 0}
.small{font-size:13px;color:#555}
.story{background:#fff;border:2px solid #1d1d1f;border-radius:6px;padding:12px 16px;margin:16px 0}
.story h2{margin:0 0 6px;border:0;padding:0}.story p{margin:4px 0}
.q{font-size:16px;background:#fff;border-left:4px solid #b00058;padding:8px 12px;margin:8px 0}
.cols{display:flex;gap:12px;flex-wrap:wrap;margin:8px 0}.col{flex:1 1 320px;background:#fff;border:1px solid #d6d6d0;padding:8px 12px}
.col ul{margin:4px 0;padding-left:20px}
del{background:#f7c6cc}ins{background:#c9efd5;text-decoration:none;font-weight:600}
dl.gloss{margin:8px 0}dl.gloss dt{font-weight:600;float:left;clear:left;width:150px}dl.gloss dd{margin:0 0 4px 160px}
.card{background:#fdfdfb;border:1px solid #d6d6d0;padding:8px 16px;margin:12px 0}
"""

CLASSES = [
    ("WORDING", "The split survived a regrade, the judges cited overlapping evidence and they stated different "
                "tests: the clause's wording allows two readings. Readback asks one question."),
    ("EVIDENCE", "The judges relied on different evidence, so the disagreement is about the sources, not the "
                 "wording. No question."),
    ("NOISE", "A judge changed its own verdict when the same item was regraded, or both judges stated the same "
              "test. Treated as judge noise. No question."),
    ("POLICY", "A judge asked for a source it may not see for this clause and the access policy refused it. "
               "No question."),
]
STOPS = [
    ("all_clauses_agree", "Every clause cleared the agreement threshold; there was nothing to ask."),
    ("nothing_to_ask", "At least one clause split, but no split was a wording problem; no question was asked."),
    ("awaiting_human", "A card is waiting for the PM's decision at the gate."),
    ("human_refused", "The PM refused the card; no new rubric version was written."),
    ("human_deferred", "The PM deferred the card; no new rubric version was written."),
    ("budget_exhausted", "The run's call budget ran out before it finished."),
    ("round_cap", "The run reached its limit of 3 revision rounds."),
    ("run_error", "The run stopped on an execution or integrity error."),
]
STOP_SENTENCE = {
    "all_clauses_agree": "The run stopped because every clause cleared the agreement threshold.",
    "nothing_to_ask": "The run stopped with nothing to ask the PM.",
    "budget_exhausted": "The run stopped because its call budget ran out.",
    "round_cap": "The run stopped at its limit of 3 revision rounds.",
    "human_refused": "The run stopped there.",
    "human_deferred": "The run stopped there.",
    "run_error": "The run stopped on an error.",
}
PLANTED_RESULT = {
    "hit": "a hit: Readback drafted a wording card on the seeded clause",
    "miss": "a miss: no wording card on the seeded clause",
    "clean": "clean: no new wording card on the control's clause",
    "false_flag": "a false flag: a wording card on the control's clause that the baseline did not produce",
    "incomplete": "incomplete: this case or the baseline did not finish",
}
FINAL_DECISIONS = ("applied", "refused_by_pm", "deferred_by_pm")


def e(x):
    return html.escape("" if x is None else str(x), quote=True)


def _cell_class(a, b):
    if a is None or b is None:
        return "incomplete", "incomplete"
    if a != b:
        return "split", "A %s · B %s" % (a, b)
    return ("agree-pass" if a == "pass" else "agree-fail"), "both %s" % a


# -- reading the ledger ------------------------------------------------------------------

def _start(entries):
    return next((x["payload"] for x in entries if x["type"] == "run.start"), {})


def _of(entries, kind):
    return [x for x in entries if x["type"] == kind]


def _verdicts(entries):
    out = {}
    for x in _of(entries, "judge.verdict"):
        p = x["payload"]
        out[(p.get("round"), p.get("clause"), p.get("item"), p.get("judge"), p.get("purpose"))] = p
    return out


def _models(entries):
    m = {}
    for x in entries:
        p = x["payload"]
        if x["type"] in ("judge.call", "judge.verdict") and p.get("judge") in ("A", "B") and p.get("model"):
            m.setdefault(p["judge"], p["model"])
    return m


def labels(entries):
    start = _start(entries)
    out = [start.get("label", "UNKNOWN")]
    if start.get("seeded"):
        out.append("SEEDED")
    elif "planted_case" in start:
        out.append("BASELINE")
    if start.get("split") == "heldout" and start.get("rubric_v0"):
        out.append("SEEDED-base")  # v0 is a planted variant, not the dataset's rubric-v0.md
    if start.get("inject") or any(x["payload"].get("label") == "INJECTED" for x in _of(entries, "verdict.quarantine")):
        out.append("INJECTED")
    return out


def _badges(names):
    return "".join("<span class='label %s'>%s</span>" % (e(n), e(n)) for n in names)


def _join(parts):
    parts = [p for p in parts if p]
    if len(parts) <= 1:
        return "".join(parts)
    return ", ".join(parts[:-1]) + " and " + parts[-1]


def _cap(s):
    return s[:1].upper() + s[1:] if s else s


def _rounds(entries):
    out = []
    for x in _of(entries, "agreement"):
        if x["payload"].get("round") not in out:
            out.append(x["payload"].get("round"))
    return out


def _agreements(entries, rnd):
    return [x["payload"] for x in _of(entries, "agreement") if x["payload"].get("round") == rnd]


def _flips(vmap, rnd, clause, item):
    out = []
    for j in ("A", "B"):
        g, r = vmap.get((rnd, clause, item, j, "grade")), vmap.get((rnd, clause, item, j, "regrade"))
        if g and r and g.get("verdict") != r.get("verdict"):
            out.append("judge %s changed its own verdict from %s to %s" % (j, g.get("verdict"), r.get("verdict")))
    return out


def _flip_short(vmap, rnd, clause, item):
    out = []
    for j in ("A", "B"):
        g, r = vmap.get((rnd, clause, item, j, "grade")), vmap.get((rnd, clause, item, j, "regrade"))
        if g and r and g.get("verdict") != r.get("verdict"):
            out.append("judge %s flipped %s → %s on regrade" % (j, g.get("verdict"), r.get("verdict")))
    return out


def _regrade_cached(vmap, rnd, clause, item):
    rs = [vmap.get((rnd, clause, item, j, "regrade")) for j in ("A", "B")]
    return all(r and r.get("cached") for r in rs)


def _analyst_cards(entries):
    """(round, clause) -> (card_id, item_ids) for cards Readback drafted (not human rewrites)."""
    out = {}
    for x in _of(entries, "card.created"):
        p = x["payload"]
        if p.get("supersedes") or p.get("provenance") == "human_rewrite":
            continue
        out.setdefault((p.get("round"), p.get("clause")), (p.get("card_id"), p.get("item_ids") or []))
    return out


def _attribution(a, vmap, cards, probes, stop):
    """One clause of a sentence describing one classified split."""
    c, i, rnd, cls = a.get("clause"), a.get("item"), a.get("round"), a.get("class")
    where = "%s on %s" % (c, i)
    if cls == "NOISE" and a.get("self_flip"):
        who = _flips(vmap, rnd, c, i)
        reused = " (verdicts reused from the cache)" if _regrade_cached(vmap, rnd, c, i) else ""
        return ("on a regrade of %s%s, %s, so Readback treated the split as judge noise and asked nothing"
                % (where, reused, _join(who) or "a judge changed its own verdict"))
    if cls == "NOISE":
        return "on %s both judges stated the same test, so Readback treated the split as noise and asked nothing" % where
    if cls == "EVIDENCE":
        return ("on %s the judges relied on different evidence, so Readback treated it as an evidence disagreement "
                "and asked nothing" % where)
    if cls == "POLICY":
        return "on %s a judge was refused a source it may not see, so Readback asked nothing" % where
    if cls == "WORDING":
        card = cards.get((rnd, c))
        if card and i in card[1]:
            return ("on %s both judges kept their verdicts on a regrade, cited overlapping evidence and stated "
                    "different tests, so Readback treated it as a wording problem and drafted card %s"
                    % (where, card[0]))
        if card:
            return "on %s the judges also split on wording; the card asks about %s" % (where, _join(card[1]))
        outcomes = [p.get("outcome") for p in probes if p.get("clause") == c and p.get("round") == rnd]
        if "edit_rejected" in outcomes or "analyst_malformed" in outcomes:
            how = "rejected" if "edit_rejected" in outcomes else "malformed"
            return ("on %s Readback found a wording problem, but the analyst's proposal was %s on both attempts, "
                    "so no card was drafted" % (where, how))
        if stop == "round_cap":
            return "on %s Readback found a wording problem, but the run had reached its round limit" % where
        return "on %s Readback found a wording problem" % where
    return "on %s the split was classified %s" % (where, cls)


def _active_card(entries):
    active = None
    for x in entries:
        p = x["payload"]
        if x["type"] == "card.created":
            active = p.get("card_id")
        elif x["type"] == "gate.decision" and p.get("card_id") == active and p.get("result") in FINAL_DECISIONS:
            active = None
    return active


def _calls(entries):
    live = len(_of(entries, "judge.call")) + len(_of(entries, "analyst.call"))
    cached = sum(1 for x in _of(entries, "judge.verdict") if x["payload"].get("cached"))
    return live, cached


def _calls_text(entries, label):
    live, cached = _calls(entries)
    kind = "model" if label == "LIVE" else "fixture"
    text = "%d new %s call%s" % (live, kind, "" if live == 1 else "s")
    if cached:
        text += ", %d verdict%s reused from the cache" % (cached, "" if cached == 1 else "s")
    return text


def _round_sentences(entries, rnd, vmap, cards, stop, first):
    ags = _agreements(entries, rnd)
    below = [a for a in ags if not a.get("clears")]
    prefix = "" if first else "In round %s, " % rnd
    if not below:
        return [_cap(prefix + "both judges agreed on every clause for every recap.")]
    parts = []
    for a in below:
        sp = a.get("splits") or []
        if sp and len(below) == 1:
            parts.append("%s on %s" % (a.get("clause"), _join(sp)))
        elif sp:
            parts.append("%s (on %s)" % (a.get("clause"), ", ".join(sp)))
        if a.get("coverage") is not None and a.get("coverage") < 1:
            parts.append("%s, where a judge gave no valid verdict on %d of %d recaps" % (
                a.get("clause"), a.get("scheduled", 0) - a.get("valid_pairs", 0), a.get("scheduled", 0)))
    out = [_cap(prefix + "both judges agreed on every clause except %s." % _join(parts))]
    attrs = [x["payload"] for x in _of(entries, "attribution") if x["payload"].get("round") == rnd]
    probes = [x["payload"] for x in _of(entries, "probe") if x["payload"].get("round") == rnd]
    texts = [_attribution(a, vmap, cards, probes, stop) for a in attrs]
    texts += ["%s could not be probed because no pair of valid verdicts split" % p.get("clause")
              for p in probes if p.get("outcome") == "no_valid_split"]
    if texts:
        out.append(_cap("; ".join(texts)) + ".")
    return out


def _decision_sentences(entries):
    out, refused = [], []
    for x in _of(entries, "gate.decision"):
        p = x["payload"]
        r, cid = p.get("result"), p.get("card_id")
        if r == "applied":
            how = " (the author's declared reading)" if p.get("declared_implements") else ""
            out.append("The PM approved card %s with answer %s%s, and Readback wrote %s." % (
                cid, p.get("answer"), how, p.get("rubric_version")))
        elif r == "rewritten":
            decl = " declaring reading %s" % p["implements"] if p.get("implements") else ""
            out.append("The PM rewrote card %s in their own words%s, as card %s." % (cid, decl, p.get("new_card_id")))
        elif r == "refused_by_pm":
            out.append("The PM refused card %s." % cid)
        elif r == "deferred_by_pm":
            out.append("The PM deferred card %s." % cid)
        else:
            refused.append(r)
    if refused:
        out.append("%d gate request%s %s refused (%s) and wrote nothing." % (
            len(refused), "" if len(refused) == 1 else "s", "was" if len(refused) == 1 else "were",
            ", ".join(sorted(set(refused)))))
    return out


def story(entries):
    """The 'What happened in this run' sentences, from the ledger only."""
    start = _start(entries)
    label = start.get("label")
    vmap = _verdicts(entries)
    models = _models(entries)
    items = start.get("items") or []
    stops = [x["payload"] for x in _of(entries, "stop")]
    stop = stops[-1].get("reason") if stops else None
    if label == "FIXTURE":
        judges = "two fixture judges, A and B (deterministic offline stand-ins, not models),"
    else:
        judges = "two judges, A (%s) and B (%s)," % (models.get("A", "?"), models.get("B", "?"))
    calls = _calls_text(entries, label)
    out = []
    if start.get("split") == "heldout":
        cl = start.get("clauses") or []
        out.append(_cap("%s scored clause %s on %d held-out meeting recaps under v0 and under v1, once (%s)." % (
            judges, _join(cl), len(items), calls)))
        for c in cl:
            v = {r: a for r in ("heldout-v0", "heldout-v1") for a in _agreements(entries, r) if a.get("clause") == c}
            out.append("On %s, agreement went from %s under v0 to %s under v1." % (
                c, _fmt_agreement(v.get("heldout-v0")), _fmt_agreement(v.get("heldout-v1"))))
        out.append(STOP_SENTENCE.get(stop, "The run stopped with reason %s." % stop)
                   if stop != "all_clauses_agree" else "The held-out set cannot be scored again.")
        return out
    clauses = []
    for x in _of(entries, "agreement"):
        if x["payload"].get("clause") not in clauses:
            clauses.append(x["payload"].get("clause"))
    graded = "graded %d %s meeting recap%s on %d rubric clause%s (%s)" % (
        len(items), start.get("split", "?"), "" if len(items) == 1 else "s", len(clauses),
        "" if len(clauses) == 1 else "s", calls)
    case = start.get("planted_case")
    if case:
        what = ("to be vague on purpose" if case.get("kind") == "vague"
                else "in different words with the same meaning (a control)")
        out.append("This SEEDED planted case rewrote clause %s %s; %s %s." % (case.get("clause"), what, judges, graded))
    elif "planted_case" in start:
        out.append("This planted baseline used the unchanged rubric; %s %s." % (judges, graded))
    else:
        out.append(_cap("%s %s." % (judges, graded)))
    cards = _analyst_cards(entries)
    for n, rnd in enumerate(_rounds(entries)):
        out += _round_sentences(entries, rnd, vmap, cards, stop, n == 0)
    out += _decision_sentences(entries)
    active = _active_card(entries)
    if stop == "awaiting_human" and active:
        if start.get("seeded"):
            out.append("SEEDED card %s is waiting at the gate; nothing has been gated." % active)
        else:
            out.append("The run is waiting for the PM's decision on card %s; nothing has been gated." % active)
    elif stop in STOP_SENTENCE:
        out.append(STOP_SENTENCE[stop])
    elif stop:
        out.append("The run stopped with reason %s." % stop)
    return out


def _fmt_agreement(a):
    return "N/A" if a is None or a.get("agreement") is None else "%.2f" % a["agreement"]


def stage(entries, clause):
    """Where the loop stopped for one clause: no split, NOISE, EVIDENCE, card, edit rejected..."""
    ags = [a for a in _agreements(entries, 0) if a.get("clause") == clause]
    if not ags:
        return "%s not graded" % clause
    if ags[0].get("clears"):
        return "no split on %s" % clause
    vmap = _verdicts(entries)
    card = _analyst_cards(entries).get((0, clause))
    probes = [x["payload"].get("outcome") for x in _of(entries, "probe") if x["payload"].get("clause") == clause]
    parts = []
    for x in _of(entries, "attribution"):
        a = x["payload"]
        if a.get("clause") != clause or a.get("round") != 0:
            continue
        cls = a.get("class")
        if cls == "NOISE" and a.get("self_flip"):
            who = _flip_short(vmap, 0, clause, a.get("item"))
            cls = "NOISE (%s)" % _join(who) if who else "NOISE (a judge flipped on regrade)"
        elif cls == "WORDING" and card and a.get("item") in card[1]:
            cls = "WORDING, card %s" % card[0]
        elif cls == "WORDING" and "edit_rejected" in probes:
            cls = "WORDING, edit rejected"
        elif cls == "WORDING" and "analyst_malformed" in probes:
            cls = "WORDING, analyst reply malformed"
        parts.append("%s split on %s → %s" % (clause, a.get("item"), cls))
    if not parts:
        return "%s split on %s, not probed" % (clause, _join(ags[0].get("splits") or []) or "no valid pair")
    return "; ".join(parts)


def one_line(entries, planted_row=None):
    start = _start(entries)
    if start.get("split") == "heldout":
        out = []
        for c in start.get("clauses") or []:
            v = {r: a for r in ("heldout-v0", "heldout-v1") for a in _agreements(entries, r) if a.get("clause") == c}
            out.append("%s agreement %s under v0 → %s under v1" % (
                c, _fmt_agreement(v.get("heldout-v0")), _fmt_agreement(v.get("heldout-v1"))))
        return "; ".join(out) or "no clause scored"
    case = start.get("planted_case")
    if case and planted_row:
        return "%s · %s" % (planted_row.get("result", "?"), stage(entries, case.get("clause")))
    below = [a.get("clause") for a in _agreements(entries, 0) if not a.get("clears")]
    cards = [x["payload"].get("card_id") for x in _of(entries, "card.created")]
    head = "card %s" % ", ".join(cards) if cards else "no card"
    if not below:
        return "%s · every clause agreed" % head if _agreements(entries, 0) else head
    return "%s · %s" % (head, "; ".join(stage(entries, c) for c in below))


# -- the card ---------------------------------------------------------------------------

def _before_after(old, phrase, new):
    pos = old.find(phrase) if phrase else -1
    if pos >= 0:
        pre, post = old[:pos], old[pos + len(phrase):]
        if new.startswith(pre) and new.endswith(post) and len(new) >= len(pre) + len(post):
            rep = new[len(pre):len(new) - len(post)]
            return (e(pre) + "<del>%s</del>" % e(phrase) + e(post), e(pre) + "<ins>%s</ins>" % e(rep) + e(post))
    return e(old), e(new)


def _reading_col(name, r):
    quotes = "".join("<li>[%s] “%s”</li>" % (e(c.get("source")), e(c.get("quote"))) for c in r.get("cites", []))
    return ("<div class='col'><h4>Reading %s · judge %s (%s)</h4><p><b>Verdict:</b> %s</p>"
            "<p><b>The test it applied:</b> %s</p><p><b>Quotes it relied on:</b></p><ul>%s</ul></div>" % (
                e(name), e(r.get("judge", name)), e(r.get("model")), e(r.get("verdict")), e(r.get("test")),
                quotes or "<li>none</li>"))


def _card_status(entries, cid, active):
    if cid == active:
        return None
    later = [x["payload"] for x in _of(entries, "card.created") if x["payload"].get("supersedes") == cid]
    if later:
        return "This card is no longer active: it was rewritten as card %s." % later[-1].get("card_id")
    done = [x["payload"] for x in _of(entries, "gate.decision")
            if x["payload"].get("card_id") == cid and x["payload"].get("result") in FINAL_DECISIONS]
    if done:
        return "This card is decided: %s." % done[-1].get("result")
    return "This card is not the active card."


def _card(w, run_dir, entries, created, active):
    p = created["payload"]
    cid = p.get("card_id")
    seeded = p.get("label") == "SEEDED"
    w("<div class='card' id='card-%s'><h3>%sCard <code>%s</code> · clause %s%s</h3>" % (
        e(cid), _badges(["SEEDED"]) if seeded else "", e(cid), e(p.get("clause")),
        " · rewrites %s" % e(p["supersedes"]) if p.get("supersedes") else ""))
    f = run_dir / "cards" / ("%s.json" % cid)
    if not f.is_file():
        w("<p class='bad'>card file missing</p></div>")
        return
    card = json.loads(f.read_text(encoding="utf-8"))
    info = card_reading(entries, card)
    if seeded:
        w("<p class='small'>SEEDED: drafted on a planted variant whose clause was rewritten on purpose; "
          "it is not a finding about the real rubric.</p>")
    w("<p class='q'><b>Readback's question.</b> %s</p>" % e(card.get("question")))
    w("<div class='cols'>%s%s</div>" % (_reading_col("A", card.get("reading_a", {})),
                                        _reading_col("B", card.get("reading_b", {}))))
    impl, prov = info["implements"], info["provenance"]
    if prov == "analyst" and impl:
        reading = ("<b>Reading %s.</b> The analyst's reply recorded in the ledger (seq %s) says its proposed text "
                   "implements reading %s." % (e(impl), e(info["source_seq"]), e(impl)))
    elif prov == "human_rewrite" and impl:
        reading = ("<b>Reading %s</b>, as declared by the human author when rewriting (ledger seq %s)."
                   % (e(impl), e(info["source_seq"])))
    elif prov == "human_rewrite":
        reading = ("<b>Not declared.</b> A human wrote this text without naming a reading; the approver's "
                   "--answer will be recorded as the author's declaration.")
    else:
        reading = ("<b>Not recorded.</b> The ledger holds no reading for this proposal, so the gate refuses "
                   "--approve for it (refused_reading_unrecorded). Decide it with --rewrite, --refuse or --defer.")
    w("<p><b>Which reading the proposal implements:</b> %s</p>" % reading)
    old, phrase = card.get("old_text", ""), card.get("phrase", "")
    before, after = _before_after(old, phrase, card.get("proposed_text", ""))
    w("<p><b>The proposed edit</b> (only the phrase “%s” changes):</p><table><tr><th>Before</th><td>%s</td></tr>"
      "<tr><th>After</th><td>%s</td></tr></table>" % (e(phrase), before, after))
    status = _card_status(entries, cid, active)
    if status:
        w("<p><b>%s</b></p>" % e(status))
    else:
        base = "python3 -m readback gate --run %s --card %s --sha %s" % (
            shlex.quote(project_relative(run_dir)), cid, card.get("card_sha256"))
        pos = old.find(phrase) if phrase else -1
        template = (old[:pos] + "<your wording for: %s>" % phrase + old[pos + len(phrase):]) if pos >= 0 else old
        rewrite = base + " --rewrite " + shlex.quote(template)
        rows = []
        if prov == "analyst" and impl:
            other = "B" if impl == "A" else "A"
            rows.append(("Accept the proposed edit (it implements reading %s)" % impl,
                         base + " --approve --answer %s" % impl))
            rows.append(("Choose reading %s instead, in your own words" % other, rewrite + " --answer %s" % other))
        elif prov == "human_rewrite" and impl:
            rows.append(("Approve this rewrite (declared reading %s)" % impl, base + " --approve --answer %s" % impl))
        elif prov == "human_rewrite":
            rows.append(("Approve this rewrite; your answer is recorded as the author's declaration",
                         base + " --approve --answer A|B"))
        else:
            rows.append(("Decide it in your own words, naming the reading you mean", rewrite + " --answer A|B"))
        rows.append(("Refuse it", base + " --refuse"))
        rows.append(("Defer it", base + " --defer"))
        w("<p><b>Decide at the gate</b> (run from the project folder; the --sha must match the card you read):</p>"
          "<table>%s</table>" % "".join("<tr><th>%s</th><td><code>%s</code></td></tr>" % (e(a), e(b)) for a, b in rows))
    disp = {k: card[k] for k in DISPLAY_KEYS if k in card}
    w("<p class='small'>Exact display payload; the digest covers these bytes:</p><pre>%s</pre>"
      "<p>card_sha256 <code>%s</code></p></div>" % (e(canonical(disp).decode("utf-8")), e(card.get("card_sha256"))))


# -- the run page -----------------------------------------------------------------------

def _planted_row(run_dir, run_id):
    path = run_dir.parent / "result.json"
    if not path.is_file():
        return None
    try:
        res = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None
    if run_id == "v0":
        return {"result": "baseline"}
    return next((r for r in res.get("cases", []) if r.get("id") == run_id), None)


def _index_link(run_dir):
    for up in (run_dir.parent, run_dir.parent.parent, run_dir.parent.parent.parent):
        if (up / "index.html").is_file():
            return os.path.relpath(str(up / "index.html"), str(run_dir))
    return None


def _glossary():
    return ("<dl class='gloss'>%s</dl><p class='small'>Stop reasons:</p><dl class='gloss'>%s</dl>" % (
        "".join("<dt>%s</dt><dd>%s</dd>" % (e(k), e(v)) for k, v in CLASSES),
        "".join("<dt>%s</dt><dd>%s</dd>" % (e(k), e(v)) for k, v in STOPS)))


def build(run_dir):
    run_dir = Path(run_dir).resolve()
    path = run_dir / "ledger.jsonl"
    ok = Ledger.verify(path)
    entries = Ledger.read(path)
    start = _start(entries)
    label = start.get("label", "UNKNOWN")
    run_id = entries[0]["run_id"] if entries else run_dir.name
    stops = [x for x in entries if x["type"] == "stop"]
    verdicts = {}   # (round, clause, item, judge, purpose) -> latest payload incl. incomplete
    evidence = {}   # (round, clause, item) -> [entries]
    for x in entries:
        p = x["payload"]
        if "clause" in p and "item" in p and "round" in p:
            evidence.setdefault((p["round"], p["clause"], p["item"]), []).append(x)
        if x["type"] in ("judge.verdict", "judge.incomplete"):
            verdicts[(p["round"], p["clause"], p["item"], p["judge"], p["purpose"])] = (x["type"], p)
    rounds = _rounds(entries)
    items = start.get("items", [])
    clauses = []
    for x in entries:
        if x["type"] == "agreement" and x["payload"]["clause"] not in clauses:
            clauses.append(x["payload"]["clause"])
    planted_row = _planted_row(run_dir, run_id) if "planted_case" in start else None

    h = []
    w = h.append
    w("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>Readback report · %s</title>"
      "<style>%s</style></head><body><main>" % (e(run_id), CSS))
    link = _index_link(run_dir)
    if link:
        w("<p class='small'><a href='%s'>← Start here: all committed runs</a></p>" % e(link))
    w("<h1>Readback report · run <code>%s</code></h1>" % e(run_id))
    w("<p>%s &nbsp;generated %s UTC from <code>%s</code> &nbsp;·&nbsp; ledger %s, %d events, head <code>%s</code></p>" % (
        _badges(labels(entries)), e(dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")), e(path.name),
        "<span class='ok'>verifies</span>" if ok else "<span class='bad'>FAILS VERIFICATION</span>",
        len(entries), e(entries[-1]["sha256"][:16] if entries else "-")))

    w("<div class='story'><h2>What happened in this run</h2>")
    try:
        sentences = story(entries)
    except (KeyError, TypeError, ValueError, AttributeError):
        sentences = ["This ledger could not be summarized; read the timeline and evidence below."]
    w("<p>%s</p>" % e(" ".join(sentences)))
    if planted_row:
        res = planted_row.get("result")
        if res == "baseline":
            w("<p><b>Planted result:</b> this is the baseline the cases are compared with.</p>")
        else:
            w("<p><b>Planted result:</b> %s.</p>" % e(PLANTED_RESULT.get(res, res)))
    if not ok:
        w("<p class='bad'>The ledger fails verification, so this account may not describe what ran.</p>")
    w("</div>")
    if start.get("seeded"):
        case = start.get("planted_case") or {}
        w("<p><span class='label SEEDED'>SEEDED</span> &nbsp;planted case <code>%s</code> (%s, clause %s): "
          "the rubric was made vague on purpose, so any card here is SEEDED, not a finding about the real "
          "rubric.</p>" % (e(case.get("id", "?")), e(case.get("kind", "?")), e(case.get("clause", "?"))))
    if label == "FIXTURE":
        w("<p class='small'>FIXTURE: every verdict below came from the deterministic offline fixture, not from a model. "
          "It shows how Readback behaves, not how real judges read the rubric.</p>")

    for r in rounds:
        w("<h2>Agreement heatmap · round %s</h2>" % e(r))
        w("<table><tr><th>clause</th>%s<th>agreement</th><th>coverage</th></tr>" % "".join(
            "<th>%s</th>" % e(i) for i in items))
        for c in clauses:
            ag = next((x["payload"] for x in entries if x["type"] == "agreement"
                       and x["payload"]["round"] == r and x["payload"]["clause"] == c), None)
            if ag is None:
                continue
            row = ["<tr><th>%s</th>" % e(c)]
            for i in items:
                va = verdicts.get((r, c, i, "A", "grade"))
                vb = verdicts.get((r, c, i, "B", "grade"))
                a = va[1].get("verdict") if va and va[0] == "judge.verdict" else None
                b = vb[1].get("verdict") if vb and vb[0] == "judge.verdict" else None
                if va is None and vb is None:
                    row.append("<td class='cell'>-</td>")
                    continue
                cls, text = _cell_class(a, b)
                row.append("<td class='cell %s'><a href='#ev-%s-%s-%s'>%s</a></td>" % (cls, e(r), e(c), e(i), e(text)))
            a = "N/A" if ag["agreement"] is None else "%.2f" % ag["agreement"]
            row.append("<td>%s%s</td><td>%.2f</td></tr>" % (a, " ✗" if ag.get("clears") is False else "",
                                                           ag["coverage"] or 0))
            w("".join(row))
        w("</table><p class='small'>Green: both pass · grey: both fail · amber: judges split · red: no valid verdict "
          "from at least one judge. Click a cell for its evidence. ✗ marks a clause below the threshold.</p>")
    w("<h3>Glossary</h3><p class='small'>When the judges split on an item, Readback regrades it and classifies the "
      "split, checking in this order: POLICY, NOISE (a judge changed its own verdict), EVIDENCE, WORDING; anything "
      "left is NOISE.</p>%s" % _glossary())

    cards = [x for x in entries if x["type"] == "card.created"]
    w("<h2>Gate</h2>")
    if not cards:
        w("<p>No card was created in this run.</p>")
    active = _active_card(entries)
    for x in cards:
        _card(w, run_dir, entries, x, active)
    decisions = [x for x in entries if x["type"] == "gate.decision"]
    if decisions:
        w("<h3>Decisions</h3><table><tr><th>seq</th><th>card</th><th>decision</th><th>result</th><th>detail</th></tr>")
        for x in decisions:
            p = x["payload"]
            detail = {k: v for k, v in p.items() if k not in ("card_id", "decision", "result")}
            w("<tr><td>%d</td><td>%s</td><td>%s</td><td><b>%s</b></td><td><code>%s</code></td></tr>" % (
                x["seq"], e(p.get("card_id")), e(p["decision"]), e(p["result"]), e(json.dumps(detail, ensure_ascii=False))))
        w("</table>")

    w("<h2>Run summary</h2><table>")
    for k in ("split", "provider", "fixture_scenario", "threshold", "rubric_v0_sha256", "split_sha256"):
        if k in start:
            w("<tr><th>%s</th><td><code>%s</code></td></tr>" % (e(k), e(start[k])))
    if start.get("inject"):
        w("<tr><th>inject</th><td><b>INJECTED</b> controlled failure: <code>%s</code></td></tr>" % e(json.dumps(start["inject"])))
    for s in stops:
        p = s["payload"]
        w("<tr><th>stop (seq %d)</th><td><b>%s</b> · round %s · calls used %s of %s</td></tr>" % (
            s["seq"], e(p["reason"]), e(p.get("round")), e(p.get("calls_used")), e(p.get("budget"))))
    w("</table>")

    w("<h2>How to use Readback</h2><ol class='how'>"
      "<li><b>Load a rubric</b>: a <code>rubric-v0.md</code> table (ID, Clause, Kind) in a dataset folder with "
      "<code>items.jsonl</code>, <code>policy.json</code> and <code>split.json</code>. For the AMI demo: "
      "<code>python3 -m readback convert-ami --source _source --out data/ami</code>.</li>"
      "<li><b>Load outputs</b>: one line per output in <code>items.jsonl</code>, or use the AMI demo data.</li>"
      "<li><b>Run</b>: <code>python3 -m readback run --data data/ami --split dev --provider fixture "
      "--out-root out --run-id demo</code>. Two judges grade every output on every clause; where they split, "
      "Readback works out whether the wording caused it.</li>"
      "<li><b>Answer Readback's question at the gate</b>: the card shows the question, both readings and a "
      "proposed edit. Approve with <code>python3 -m readback gate --run out/demo --card ID --sha DIGEST --approve "
      "--answer A</code> when the proposal implements reading A, or write your own wording with "
      "<code>--rewrite TEXT [--answer A|B]</code> (or <code>--refuse</code>, <code>--defer</code>). Nothing "
      "becomes a new rubric version unless the digest you send matches the card you saw.</li></ol>")

    w("<h2>Loop timeline</h2><table><tr><th>seq</th><th>type</th><th>summary</th></tr>")
    for x in entries:
        p = x["payload"]
        keys = ("judge", "clause", "item", "purpose", "round", "attempt", "verdict", "ok", "class", "reason",
                "result", "outcome", "action", "agreement", "card_id", "label", "provenance", "implements", "error")
        summary = " · ".join("%s=%s" % (k, p[k]) for k in keys if k in p and not isinstance(p[k], (dict, list)))
        style = " class='bad'" if x["type"] in ("verdict.quarantine", "policy.deny", "judge.malformed",
                                                "analyst.error") else ""
        w("<tr%s><td>%d</td><td>%s</td><td>%s</td></tr>" % (style, x["seq"], e(x["type"]), e(summary)))
    w("</table>")

    w("<h2>Evidence</h2>")
    for (r, c, i), xs in sorted(evidence.items(), key=lambda kv: (str(kv[0][0]), kv[0][1], kv[0][2])):
        w("<div class='ev' id='ev-%s-%s-%s'><h3>round %s · %s · %s</h3>" % (e(r), e(c), e(i), e(r), e(c), e(i)))
        for x in xs:
            p = x["payload"]
            if x["type"] == "judge.verdict":
                cites = "<br>".join("[%s] “%s”" % (e(ct["source"]), e(ct["quote"])) for ct in p.get("cites", []))
                w("<p><b>#%d judge %s (%s)</b> %s: <b>%s</b>%s<br>test: %s<br>reason: %s<br>cites: %s</p>" % (
                    x["seq"], e(p["judge"]), e(p.get("model")), e(p["purpose"]), e(p["verdict"]),
                    " (cached)" if p.get("cached") else "", e(p.get("test")), e(p.get("reason")), cites))
            elif x["type"] in ("quote.check", "verdict.quarantine", "judge.malformed", "judge.incomplete",
                               "verdict.rerun", "attribution"):
                tag = ""
                if x["type"] == "verdict.quarantine":
                    tag = " <span class='bad'>%s</span>" % e(p.get("label"))
                body = {k: v for k, v in p.items() if k not in ("clause", "item", "round")}
                w("<p class='small'>#%d <b>%s</b>%s <code>%s</code></p>" % (
                    x["seq"], e(x["type"]), tag, e(json.dumps(body, ensure_ascii=False))))
        w("</div>")
    w("<p class='small'>Generated by <code>python3 -m readback report</code> from the ledger only. "
      "No JavaScript; every link is an in-page anchor or a relative link.</p></main></body></html>")
    return "\n".join(h)


def write_report(run, out=None, stream=None):
    stream = stream or sys.stdout
    run_dir = Path(run).resolve()
    if not (run_dir / "ledger.jsonl").is_file():
        stream.write("refused: no ledger at %s\n" % (run_dir / "ledger.jsonl"))
        return 2
    page = build(run_dir)
    writer = GuardedWriter(run_dir.parent)
    try:
        target = writer.write(Path(out).resolve() if out else run_dir / "report.html", page)
    except PolicyDenied as err:
        stream.write("refused: %s\n" % err)
        return 2
    os.chmod(str(target), 0o644)
    stream.write("wrote %s\n" % project_relative(target))
    return 0


# -- the index --------------------------------------------------------------------------

def _tracked(root):
    """Paths under root that git tracks, relative to root; None when git cannot say."""
    try:
        p = subprocess.run(["git", "ls-files", "-z"], cwd=str(root), capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode != 0:
        return None
    return {x.decode("utf-8") for x in p.stdout.split(b"\0") if x}


def build_index(out_root):
    root = Path(out_root).resolve()
    tracked = _tracked(root)
    groups = {"loop": [], "planted": [], "heldout": []}
    skipped = 0
    for led in sorted(root.rglob("ledger.jsonl")):
        rel = led.relative_to(root).as_posix()
        if tracked is not None and rel not in tracked:
            skipped += 1
            continue
        run_dir = led.parent
        try:
            entries = Ledger.read(led)
            ok = Ledger.verify(led)
        except (OSError, ValueError, KeyError):
            continue
        start = _start(entries)
        run_id = entries[0]["run_id"] if entries else run_dir.name
        kind = "heldout" if start.get("split") == "heldout" else ("planted" if "planted_case" in start else "loop")
        row = _planted_row(run_dir, run_id) if kind == "planted" else None
        stops = [x["payload"].get("reason") for x in _of(entries, "stop")]
        try:
            line = one_line(entries, row)
        except (KeyError, TypeError, ValueError, AttributeError):
            line = "could not be summarized; open the report"
        groups[kind].append({"run_id": run_id, "dir": run_dir.relative_to(root).as_posix(), "ok": ok,
                             "labels": labels(entries), "stop": stops[-1] if stops else None, "line": line,
                             "calls": _calls(entries)[0], "report": (run_dir / "report.html").is_file(),
                             "order": None})

    h = []
    w = h.append
    w("<!DOCTYPE html><html lang='en'><head><meta charset='utf-8'><title>Readback · start here</title>"
      "<style>%s</style></head><body><main>" % CSS)
    w("<h1>Readback · start here</h1>")
    w("<p>Readback stress-tests a pass/fail rubric before anyone trusts an LLM judge with it. Two judges grade every "
      "output on every clause; where they split, Readback works out whether the clause's wording caused it, asks one "
      "question with a proposed edit, and writes a new rubric version only after the PM approves the exact card they "
      "saw. The evidence covers AMI meeting recaps only.</p>")
    w("<p class='small'>Labels: <b>LIVE</b> real model calls · <b>FIXTURE</b> deterministic offline stand-in · "
      "<b>SEEDED</b> a planted case whose clause was rewritten on purpose · <b>BASELINE</b> the planted evaluation's "
      "unchanged rubric · <b>SEEDED-base</b> a held-out comparison whose v0 is a planted (SEEDED) variant, not the original rubric · <b>INJECTED</b> a deliberately fabricated quote. Generated %s UTC from the ledgers.</p>"
      % e(dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%M")))

    for res_path in sorted(root.glob("planted-*/result.json")):
        if tracked is not None and res_path.relative_to(root).as_posix() not in tracked:
            continue
        try:
            res = json.loads(res_path.read_text(encoding="utf-8"))
        except ValueError:
            continue
        bar = res.get("pass_bar", {})
        w("<div class='story'><h2>Planted evaluation on %s %s</h2><p><b>hits %s/%s · false flags %s/%s · pass bar: "
          "%s/%s hits and %s/%s false flags · complete set: %s · %s</b></p><p class='small'>Cases file sha256 "
          "<code>%s</code> (%s). %s calls used of %s. Every card on a variant is SEEDED; nothing here was gated.</p>"
          "</div>" % (
              e(res.get("split")), _badges([res.get("label", "?")]), e(res.get("hits")), e(bar.get("of")),
              e(res.get("false_flags")), e(bar.get("of")), e(bar.get("hits")), e(bar.get("of")),
              e(bar.get("false_flags")), e(bar.get("of")), "yes" if res.get("complete_set") else "no",
              "PASSED" if res.get("pass") else "FAILED", e(res.get("cases_sha256")), e(res.get("cases_status")),
              e(res.get("calls_used")), e(res.get("budget"))))
        order = ["v0"] + [c.get("id") for c in res.get("cases", [])]
        prefix = res_path.parent.relative_to(root).as_posix() + "/"
        for r in groups["planted"]:
            if r["dir"].startswith(prefix) and r["run_id"] in order:
                r["order"] = (prefix, order.index(r["run_id"]))
    groups["planted"].sort(key=lambda r: r["order"] or (r["dir"], 0))

    titles = (("loop", "Runs of the loop"), ("planted", "Planted evaluation cases"), ("heldout", "Held-out evaluation"))
    for kind, title in titles:
        rows = groups[kind]
        w("<h2>%s</h2>" % e(title))
        if not rows:
            w("<p class='small'>%s</p>" % ("Not run yet." if kind == "heldout" else "None committed."))
            continue
        w("<table><tr><th>run</th><th>labels</th><th>stop</th><th>result</th><th>new calls</th></tr>")
        for r in rows:
            name = ("<a href='%s/report.html'>%s</a>" % (e(r["dir"]), e(r["dir"])) if r["report"]
                    else "%s <span class='small'>(no report yet)</span>" % e(r["dir"]))
            if not r["ok"]:
                name += " <span class='bad'>ledger fails verification</span>"
            stop = "<code>%s</code>" % e(r["stop"])
            if kind == "heldout" and r["stop"] == "all_clauses_agree":
                stop += (" <span class='small'>(held-out records this whenever scoring completes; it is not a "
                         "threshold result, see the agreement figures)</span>")
            w("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>" % (
                name, _badges(r["labels"]), stop, e(r["line"]), e(r["calls"])))
        w("</table>")
    w("<h3>Glossary</h3>%s" % _glossary())
    if tracked is None:
        w("<p class='small'>git was not available, so every run folder found is listed, committed or not.</p>")
    elif skipped:
        w("<p class='small'>Not listed: %d run folder%s on disk that %s not committed.</p>" % (
            skipped, "" if skipped == 1 else "s", "is" if skipped == 1 else "are"))
    w("<p class='small'>Generated by <code>python3 -m readback report --index</code>. No JavaScript.</p>"
      "</main></body></html>")
    return "\n".join(h), skipped


def write_index(out_root, out=None, stream=None):
    stream = stream or sys.stdout
    root = Path(out_root).resolve()
    if not root.is_dir():
        stream.write("refused: %s is not a folder\n" % root)
        return 2
    page, skipped = build_index(root)
    writer = GuardedWriter(root)
    try:
        target = writer.write(Path(out).resolve() if out else root / "index.html", page)
    except PolicyDenied as err:
        stream.write("refused: %s\n" % err)
        return 2
    os.chmod(str(target), 0o644)
    stream.write("wrote %s (%d uncommitted run folder%s not listed)\n" % (project_relative(target), skipped, "" if skipped == 1 else "s"))
    return 0
