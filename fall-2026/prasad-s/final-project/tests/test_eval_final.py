"""Tests for the sealed-set evaluation (tools/eval_final.py, and --set final in tools/prep_chat.py and
tools/save_reply.py): one test per case in tests/expected/eval_final_cases.md, E1 to E11, each with a
case that works and a case that must refuse or catch a problem (the 2026-12-14 amendment).

Constructed data only. Each test builds a project folder in a temporary directory: the three sealed
sets and a constructed corpus from tests/test_label_view.py's Fixture, a corpus manifest, the
persona, the committed judge prompt v2 (a copy), the sealed set's hash, and a constructed labels
file kept outside the project folder with its hash in vault/final_labels.sha256. Replies are
constructed text, never Claude output. No test reads the real vault, corpus, labels or replies,
uses the clipboard, or opens a socket.

The committed checks (E4, E9) run git in a temporary repository the test makes; without git they
skip and say why. Every other test runs outside any git repository.
"""

import contextlib
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
if str(PROJECT / "tools") not in sys.path:
    sys.path.insert(0, str(PROJECT / "tools"))

from agent import replies  # noqa: E402
from tools import eval_final, label_view  # noqa: E402
import prep_chat  # noqa: E402
import save_reply  # noqa: E402
import test_label_view as V  # noqa: E402  (a module, so its TestCases are not collected twice)

GIT = shutil.which("git")
NO_GIT = "git is not installed: the committed checks (E4, E9) need a temporary git repository"
FINAL_ORDER = V.by_rank(V.FINAL)  # positions 1-20
GH_KEYS = [k for k in FINAL_ORDER if k[0] == V.GH]
AB_KEYS = [k for k in FINAL_ORDER if k[0] == V.AB]
SECRET = "SECRET-TEXT"
MODEL, CHAT, COLLECTED = "Constructed model", "constructed by a test: no chat was run", "2026-12-14T12:00:00+00:00"

# What each kind of posting is made of, so the rules' verdicts are known before they run.
KINDS = {
    "kept": ("Product Manager", "New York, NY", f"Python and SQL. {SECRET}"),
    "cannot": ("Product Manager", "New York", None),  # no text: C3 and C4 cannot be checked
    "risky_c2": ("Product Manager", "Austin, TX", f"Roadmapping. {SECRET}"),  # C2 fails, nothing else
    "risky_c4": ("Senior Product Manager", "Remote", f"User research. {SECRET}"),  # C4 fails, nothing else
}
EXPECTED_ROW = {  # (verdict, mapped, failed, missing) in eval/final/rules.tsv
    "kept": ("relevant", "worth", "-", "-"),
    "cannot": ("cannot_tell", "unclear", "-", "C3; C4"),
    "risky_c2": ("not_relevant", "not_worth", "C2", "-"),
    "risky_c4": ("not_relevant", "not_worth", "C4", "-"),
    "other": ("not_relevant", "not_worth", "C1; C2", "-"),
}
CITE = {"kept": "Product Manager", "cannot": "Product Manager", "risky_c2": "Product Manager",
        "risky_c4": "Senior", "other": "Constructed"}
# The standard pool: one of each kind, the other 16 constructed non-PM postings (two failed conditions).
STANDARD = {AB_KEYS[0]: "kept", GH_KEYS[0]: "cannot", GH_KEYS[1]: "risky_c2", AB_KEYS[1]: "risky_c4"}


def seeded(key):
    """E3's rank, computed here independently of tools/eval_final.py."""
    return hashlib.sha256(f"35c8b2b0:{key[0]}:{key[1]}".encode("utf-8")).hexdigest()


def position(key):
    return FINAL_ORDER.index(key) + 1


def overrides(kinds):
    gh, ab = {}, {}
    for (board, posting_id), kind in kinds.items():
        title, location, text = KINDS[kind]
        if board == V.GH:
            gh[posting_id] = {"title": title, "location": {"name": location},
                              "content": None if text is None else f"&lt;p&gt;{text}&lt;/p&gt;"}
        else:  # isListed false: FILTER v2 has no liveness check, so it changes nothing (E2)
            ab[posting_id] = {"title": title, "location": location, "descriptionPlain": text, "isListed": False}
    return gh, ab


def kind_of(kinds, p):
    return kinds.get(FINAL_ORDER[p - 1], "other")


def reply(verdict, cite):
    """A constructed judge-v2 reply (not Claude output)."""
    return (f"VERDICT: {verdict}\nRESUME_FIELD: target_titles=Product Manager\nRESUME_FIELD: max_years_required=3\n"
            f"POSTING_FIELD: title={cite}\nREASON: Constructed reply, not Claude output.\n").encode("utf-8")


INVALID_REPLY = b"```\nVERDICT: relevant\n```\n"


def labels_text(verdicts):
    """A labels file for the final's set: {position: verdict}, worth for any position not named."""
    rows = []
    for p, (board, posting_id) in enumerate(FINAL_ORDER, start=1):
        verdict = verdicts.get(p, "not_worth")
        rows.append("\t".join([str(p), board, posting_id, verdict, "-" if verdict == "worth" else "role",
                               f"constructed evidence {p}"]))
    return "\n".join(["\t".join(label_view.LABEL_HEADER)] + rows) + "\n"


class World:
    """A constructed project folder (tmp/project) and a labels file outside it (tmp/elsewhere)."""

    def __init__(self, tmp, kinds=STANDARD, labels=None):
        self.kinds = kinds
        gh, ab = overrides(kinds)
        fx = V.Fixture(str(Path(tmp) / "project"), gh_overrides=gh, ab_overrides=ab)
        self.root, self.corpus = fx.root, fx.corpus
        manifest = ["path\tboard_key\tutc_time\tsha256\tjobs\tunique_ids\tsha256sums_check\tsidecar_check"]
        for board, rel, utc in self.corpus:
            manifest.append(f"{rel}\t{board}\t{utc}\t{self.sha(rel)}\t0\t0\tnot listed\tno sidecar")
        self.write("vault/corpus_manifest.tsv", "\n".join(manifest) + "\n")
        self.write("vault/final_heldout_ids.sha256", f"{self.sha('vault/final_heldout_ids.tsv')}  "
                                                     f"vault/final_heldout_ids.tsv\n")
        shutil.copy(PROJECT / "resume_persona.json", self.root / "resume_persona.json")
        self.write(eval_final.PROMPT_FILE, (PROJECT / eval_final.PROMPT_FILE).read_text(encoding="utf-8"))
        self.labels = Path(tmp) / "elsewhere" / "labels.tsv"
        self.labels.parent.mkdir()
        self.labels.write_text(labels or labels_text({}), encoding="utf-8")
        digest = hashlib.sha256(self.labels.read_bytes()).hexdigest()
        self.write(eval_final.LABELS_HASH_FILE, f"{digest}  final_labels.tsv\n")

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def sha(self, rel):
        return hashlib.sha256((self.root / rel).read_bytes()).hexdigest()

    def read(self, rel):
        return (self.root / rel).read_text(encoding="utf-8")

    def run(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        code = eval_final.main(list(argv), root=self.root, corpus=self.corpus, out=out, err=err)
        return code, out.getvalue(), err.getvalue()

    def prep(self, *argv):
        copied = []
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = prep_chat.main(list(argv), root=self.root, copy=copied.append, corpus=self.corpus)
        return code, out.getvalue(), err.getvalue(), copied

    def save_cli(self, *argv, data=None):
        path = self.root.parent / "reply.txt"
        path.write_bytes(data if data is not None else b"")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                mock.patch.object(save_reply, "collected_now", lambda: COLLECTED):
            code = save_reply.main(list(argv) + ["--from-file", str(path)], root=self.root, corpus=self.corpus)
        return code, out.getvalue(), err.getvalue()

    def save(self, p, data, retry=False):
        return eval_final.save(self.root, self.corpus, str(p), MODEL, CHAT, retry, data, COLLECTED)

    def judge_set(self):
        return eval_final.read_judge_set(self.root)

    def answer_all(self, special=None):
        """A reply for every judge-set position: special {p: [bytes, ...]}, else a valid reply matching the rules."""
        special = special or {}
        for p in self.judge_set():
            kind = kind_of(self.kinds, p)
            for attempt, data in enumerate(special.get(p, [reply(EXPECTED_ROW[kind][0], CITE[kind])])):
                self.save(p, data, retry=attempt == 1)

    def tree(self):
        return {str(p.relative_to(self.root)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(self.root.rglob("*")) if p.is_file() and ".git" not in p.parts}


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), "-c", "user.name=Constructed", "-c", "user.email=t@example.invalid",
                           "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
                          check=True, capture_output=True, text=True)


def commit_all(root):
    if not (Path(root) / ".git").exists():
        git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "--allow-empty", "-m", "constructed")


_OPENED = None


def _audit(event, args):
    if event == "open" and _OPENED is not None and args and isinstance(args[0], (str, bytes, os.PathLike)):
        _OPENED.append(os.fsdecode(args[0]))


sys.addaudithook(_audit)


@contextlib.contextmanager
def opened_files():
    """Every file path opened inside the block (the interpreter's audit event "open")."""
    global _OPENED
    _OPENED = []
    try:
        yield _OPENED
    finally:
        _OPENED = None


def leaked(text):
    return [s for s in [k[1] for k in FINAL_ORDER] + [SECRET, "Product Manager", "Constructed Analyst",
                                                     "Constructed Designer"] if s in text]


class EvalFinalCases(unittest.TestCase):
    def test_E1_seal_checks_first(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = World(tmp)
            code, out, err = w.run("rules")  # works: both checks pass
            self.assertEqual((code, err), (0, ""))
            before = w.tree()
            sealed = w.root / "vault/final_heldout_ids.tsv"
            original = sealed.read_bytes()
            cases = {
                "a changed sealed set": (lambda: sealed.write_bytes(original + b"\n"), f"{label_view.SEAL_MISMATCH}\n"),
                "no labels hash": (lambda: (w.root / eval_final.LABELS_HASH_FILE).unlink(),
                                   "refused: vault/final_labels.sha256 does not exist; the labels' hash comes first "
                                   "(FINAL_CONTRACT.md §6)\n"),
            }
            for name, (change, refusal) in cases.items():
                with self.subTest(change=name):
                    change()
                    for argv in (("rules",), ("draw",), ("reveal", str(w.labels)), ("rebuild",)):
                        code, out, err = w.run(*argv)
                        self.assertEqual((code, out if argv[0] != "rebuild" else "", err), (1, "", refusal), argv)
                    self.assertEqual(w.prep("1", "--set", "final")[:3], (1, "", refusal))
                    self.assertEqual(w.save_cli("1", "--set", "final", "--model", MODEL, "--chat", CHAT,
                                                data=reply("relevant", "Product Manager")), (1, "", refusal))
                    self.assertEqual({k: v for k, v in w.tree().items() if k != "vault/final_heldout_ids.tsv"},
                                     {k: v for k, v in before.items() if k not in
                                      ("vault/final_heldout_ids.tsv", eval_final.LABELS_HASH_FILE)}
                                     | ({eval_final.LABELS_HASH_FILE: before[eval_final.LABELS_HASH_FILE]}
                                        if name == "a changed sealed set" else {}))
                    sealed.write_bytes(original)
            # A hash line that names another file is refused too.
            w.write(eval_final.LABELS_HASH_FILE, f"{'0' * 64}  labels.tsv\n")
            self.assertIn("is not one line", w.run("draw")[2])

    def test_E2_the_rules_arm(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = World(tmp)
            with opened_files() as opened:
                code, out, err = w.run("rules")
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(out, "rules arm (FILTER v2: C1-C4, no liveness check): 20 postings; worth 1, "
                                  "not_worth 18, unclear 1\nwritten: eval/final/rules.tsv\n")
            expected = ["position\tverdict\tmapped\tfailed\tmissing"]
            expected += ["\t".join((str(p),) + EXPECTED_ROW[kind_of(w.kinds, p)]) for p in range(1, 21)]
            self.assertEqual(w.read(eval_final.RULES_FILE), "\n".join(expected) + "\n")
            # The kept Ashby posting is marked isListed false: no liveness check, so it is still worth.
            self.assertEqual(eval_final.read_rules(w.root)[position(AB_KEYS[0])]["mapped"], "worth")
            self.assertEqual(leaked(w.read(eval_final.RULES_FILE) + out), [])
            never = {str(w.labels), str(w.root / eval_final.REVEALED_FILE)}
            self.assertEqual([path for path in opened if path in never or "elsewhere" in path], [])  # no labels read
            # Refusals: a second run never overwrites; a corpus file that differs from the manifest stops the run;
            # two cleanups that disagree stop the run, naming only the position.
            written = w.read(eval_final.RULES_FILE)
            code, out, err = w.run("rules")
            self.assertEqual((code, err), (1, "refused: eval/final/rules.tsv already exists; nothing overwritten\n"))
            self.assertEqual(w.read(eval_final.RULES_FILE), written)
            (w.root / eval_final.RULES_FILE).unlink()
            with mock.patch.object(label_view, "clean_text", lambda board, job: "something else"):
                code, out, err = w.run("rules")
            self.assertEqual((code, err), (1, "refused: at position 1, the rules' cleaned text differs from "
                                              "label_view's; nothing written\n"))
            corpus_file = w.root / "corpus/gh.json"
            corpus_file.write_bytes(corpus_file.read_bytes() + b" ")
            code, out, err = w.run("rules")
            self.assertEqual(code, 1)
            self.assertIn("corpus check failed, nothing judged", err)
            self.assertFalse((w.root / eval_final.RULES_FILE).exists())

    def test_E3_the_judge_set(self):
        many_risky = {GH_KEYS[0]: "kept", **{k: "risky_c2" for k in GH_KEYS[1:5]}, **{k: "risky_c4" for k in AB_KEYS[:3]}}
        pools = {"standard": STANDARD, "seven risky": many_risky, "all rejected": {}}
        for name, kinds in pools.items():
            with self.subTest(pool=name), tempfile.TemporaryDirectory() as tmp:
                w = World(tmp, kinds=kinds)
                self.assertEqual(w.run("rules")[0], 0)
                code, out, err = w.run("draw")
                self.assertEqual((code, err), (0, ""))
                # The expected set, computed here: kept and cannot_tell all; risky first, 5 at most; then 15 at most.
                kind = {p: kind_of(kinds, p) for p in range(1, 21)}
                groups = {p: "kept" for p in kind if kind[p] == "kept"}
                groups.update({p: "cannot_tell" for p in kind if kind[p] == "cannot"})
                risky = sorted((p for p in kind if kind[p].startswith("risky")), key=lambda p: seeded(FINAL_ORDER[p - 1]))
                groups.update({p: "risky" for p in risky[:5]})
                rest = sorted((p for p in kind if kind[p] != "kept" and kind[p] != "cannot" and p not in groups),
                              key=lambda p: seeded(FINAL_ORDER[p - 1]))
                groups.update({p: "random" for p in rest[:15]})
                self.assertEqual(w.judge_set(), dict(sorted(groups.items())))
                self.assertEqual(w.read(eval_final.JUDGE_SET_FILE),
                                 "position\tgroup\n" + "".join(f"{p}\t{g}\n" for p, g in sorted(groups.items())))
                self.assertEqual(len(set(groups)), len(groups))  # nothing counted twice
                if name == "seven risky":
                    self.assertEqual(sum(g == "risky" for g in groups.values()), 5)
                    self.assertEqual(sum(g == "random" for g in groups.values()), 14)  # 2 risky left + 12 others
                if name == "all rejected":
                    self.assertEqual(len(groups), 15)
                self.assertEqual(leaked(out + w.read(eval_final.JUDGE_SET_FILE)), [])
                # Refusals: a second draw; and, after any chat, a new draw.
                self.assertEqual(w.run("draw")[2], "refused: eval/final/judge_set.tsv already exists; nothing "
                                                   "overwritten\n")
                first = min(groups)
                w.save(first, reply(EXPECTED_ROW[kind[first]][0], CITE[kind[first]]))
                (w.root / eval_final.JUDGE_SET_FILE).unlink()
                self.assertEqual(w.run("draw"), (1, "", "refused: eval/judge_replies/ already holds a reply; the "
                                                        "judge set is drawn before any chat\n"))
                self.assertFalse((w.root / eval_final.JUDGE_SET_FILE).exists())

    @unittest.skipUnless(GIT, NO_GIT)
    def test_E4_preparing_judge_chats(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = World(tmp)
            w.run("rules")
            w.run("draw")
            # Refusal before the commit: nothing is committed yet.
            p = position(STANDARD and GH_KEYS[0])  # the cannot_tell posting: always judged, its text missing
            code, out, err, copied = w.prep(str(p), "--set", "final")
            self.assertEqual((code, out, copied), (1, "", []))
            self.assertIn("is not committed, or differs from its commit (git)", err)
            commit_all(w.root)
            # Works: the prompt with label_view's block, (missing) where label_view shows it.
            code, out, err, copied = w.prep(str(p), "--set", "final")
            self.assertEqual((code, err), (0, ""))
            prompt = w.read(eval_final.PROMPT_FILE)
            expected_block = "TITLE: Product Manager\nLOCATION: New York\nCONTENT: (missing)"
            self.assertEqual(copied, [prompt.replace(eval_final.PLACEHOLDER, expected_block)])
            self.assertEqual(out, f"position: {p}\nset: final\nprompt_version: judge-v2\n"
                                  f"characters copied: {len(copied[0])}\n")
            fx_show = io.StringIO()
            label_view.main(["--set", "final", "show", str(p)], root=w.root, corpus=w.corpus, out=fx_show,
                            err=io.StringIO())
            self.assertIn("title: Product Manager\nlocation: New York\ntext: (missing)", fx_show.getvalue())
            kept = position(AB_KEYS[0])
            self.assertIn(f"CONTENT: Python and SQL. {SECRET}", w.prep(str(kept), "--set", "final")[3][0])
            # Refusals, each with nothing copied and nothing named.
            outside = next(q for q in range(1, 21) if q not in w.judge_set())
            refusals = {
                (str(outside), "--set", "final"): f"refused: position {outside} is not in the judge set; no chat for it\n",
                (FINAL_ORDER[0][1], "--set", "final"): "refused: --set final takes a position 1-20, not an id or "
                                                       "anything else\n",
                (str(p), "--set", "final", "--prompt", str(w.root / eval_final.PROMPT_FILE)):
                    "refused: --set final always uses eval/judge_prompt_v2.txt; --prompt is not taken\n",
            }
            for argv, refusal in refusals.items():
                with self.subTest(argv=argv[0]):
                    self.assertEqual(w.prep(*argv), (1, "", refusal, []))
            for rel in (eval_final.JUDGE_SET_FILE, eval_final.PROMPT_FILE, eval_final.LABELS_HASH_FILE,
                        eval_final.RULES_FILE):
                with self.subTest(changed=rel):
                    original = (w.root / rel).read_bytes()
                    # Still well formed, so only git can tell: the labels' hash gets another digest, the rest a line.
                    changed = (b"0" * 64 + original[64:]) if rel == eval_final.LABELS_HASH_FILE else original + b"\n"
                    (w.root / rel).write_bytes(changed)
                    try:
                        code, out, err, copied = w.prep(str(p), "--set", "final")
                    finally:
                        (w.root / rel).write_bytes(original)
                    self.assertEqual((code, copied), (1, []))
                    self.assertIn(f"refused: {rel} is not committed, or differs from its commit (git)", err)
            # After a valid reply, no further chat for that position.
            w.save(p, reply("cannot_tell", "Product Manager"))
            self.assertEqual(w.prep(str(p), "--set", "final"),
                             (1, "", f"refused: position {p} already has a valid reply; no further chat\n", []))

    def test_E5_saving_replies(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = World(tmp)
            w.run("rules")
            w.run("draw")
            p = position(AB_KEYS[0])
            data = reply("relevant", "Product Manager") + b"\n  trailing bytes kept as they are \r\n"
            code, out, err = w.save_cli(str(p), "--set", "final", "--model", MODEL, "--chat", CHAT, data=data)
            self.assertEqual((code, err), (0, ""))
            stem = f"eval/judge_replies/position_{p:02d}"
            record = json.loads(w.read(f"{stem}.json"))
            self.assertEqual(out, f"saved: {stem}.txt\nsaved: {stem}.json\nbytes: {len(data)}\n"
                                  f"checker: invalid ({len(record['problems'])} problems)\nnext: one retry, in a new "
                                  f"chat: prep_chat.py with the same position, then save_reply.py --retry\n")
            self.assertTrue(record["problems"])  # the trailing lines break the format; nothing is trimmed away
            self.assertEqual((w.root / f"{stem}.txt").read_bytes(), data)  # byte for byte, never repaired
            self.assertEqual({k: record[k] for k in ("position", "attempt", "file", "model", "prompt_version", "chat",
                                                     "collected", "checker", "verdict")},
                             {"position": p, "attempt": 1, "file": f"position_{p:02d}.txt", "model": MODEL,
                              "prompt_version": "judge-v2", "chat": CHAT, "collected": COLLECTED,
                              "checker": "invalid", "verdict": None})
            self.assertEqual(record["prompt_sha256"], w.sha(eval_final.PROMPT_FILE))
            self.assertEqual(record["reply_sha256"], hashlib.sha256(data).hexdigest())
            self.assertNotIn("Incognito", w.read(f"{stem}.json"))  # the chat statement is Prasad's, not the tool's
            # Refusals: a second save never overwrites; no --chat; an empty --chat; the prompt instead of a reply.
            before = w.tree()
            refusals = {
                ("--chat", CHAT): f"refused: position {p} already has a reply; nothing overwritten (a failed reply's "
                                  f"second chat is saved with --retry)\n",
                (): 'refused: --set final needs --chat "how the chat was run, in your words"\n',
                ("--chat", "  "): "refused: --chat must say how the chat was run, in your words\n",
            }
            for extra, refusal in refusals.items():
                with self.subTest(extra=extra):
                    self.assertEqual(w.save_cli(str(p), "--set", "final", "--model", MODEL, *extra, data=data),
                                     (1, "", refusal))
            other = next(q for q in w.judge_set() if q != p)
            self.assertEqual(w.save_cli(str(other), "--set", "final", "--model", MODEL, "--chat", CHAT,
                                        data=w.read(eval_final.PROMPT_FILE).encode("utf-8")),
                             (1, "", "refused: this is the prompt (it starts with PROMPT_VERSION:), not the judge's "
                                     "reply\n"))
            # The write itself is create-only too, not only the checks before it.
            with self.assertRaises(eval_final.EvalError) as caught:
                eval_final.write_new(w.root, f"{stem}.txt", b"overwritten")
            self.assertEqual(str(caught.exception), f"refused: {stem}.txt already exists; nothing overwritten")
            self.assertEqual(w.tree(), before)

    def test_E6_checking_replies(self):
        people = json.loads((PROJECT / "resume_persona.json").read_text(encoding="utf-8"))
        posting = {"title": "Product Manager", "location": {"name": "New York"}, "content": "Python"}
        v2_reply = reply("cannot_tell", "Product Manager").decode("utf-8")
        accepted = replies.validate_reply(v2_reply, people, posting, version="judge-v2")
        self.assertTrue(accepted.ok, accepted.reasons)
        self.assertEqual(accepted.parsed["verdict"], "cannot_tell")
        self.assertIn({"field": "max_years_required", "value": "3"}, accepted.parsed["resume_fields"])
        # judge-v2 still checks: a wrong number is not the persona's.
        wrong = replies.validate_reply(v2_reply.replace("max_years_required=3", "max_years_required=4"), people,
                                       posting, version="judge-v2")
        self.assertEqual(wrong.reasons, ["RESUME_FIELD max_years_required='4' is not a résumé max_years_required value"])
        # v1, unchanged: neither cannot_tell nor max_years_required.
        v1 = replies.validate_reply(v2_reply, people, posting)
        self.assertEqual(v1.reasons, [
            "line 1: VERDICT 'cannot_tell' is not relevant or not_relevant",
            "line 3: RESUME_FIELD name 'max_years_required' is not one of target_titles, locations, skills",
            "citations not checked: format failed"])
        self.assertEqual(replies.VERDICTS, ("relevant", "not_relevant"))
        self.assertEqual(replies.RESUME_FIELDS, ("target_titles", "locations", "skills"))
        with self.assertRaises(ValueError):
            replies.validate_reply(v2_reply, people, posting, version="judge-v3")

    def test_E7_an_invalid_reply(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = World(tmp)
            w.run("rules")
            w.run("draw")
            p, q = position(GH_KEYS[1]), position(AB_KEYS[1])  # the two risky postings: always judged
            stem = f"eval/judge_replies/position_{p:02d}"
            problems = len(replies.validate_reply(INVALID_REPLY.decode("utf-8"), {}, {}, version="judge-v2").reasons)
            self.assertEqual(w.save(p, INVALID_REPLY)[1:], ("invalid", problems, False))
            # One retry, recorded as a retry; it fails too, so the judge abstains.
            code, out, err = w.save_cli(str(p), "--set", "final", "--model", MODEL, "--chat", CHAT, "--retry",
                                        data=INVALID_REPLY)
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(out, f"saved: {stem}_retry.txt\nsaved: {stem}_retry.json\n"
                                  f"saved: {stem}_abstained.json\nbytes: {len(INVALID_REPLY)}\n"
                                  f"checker: invalid ({problems} problems)\nabstained: both attempts failed the checker; the "
                                  f"full verdict falls back to the rules' (E7)\n")
            self.assertEqual(json.loads(w.read(f"{stem}_retry.json"))["attempt"], 2)
            self.assertEqual(json.loads(w.read(f"{stem}_abstained.json"))["attempts"],
                             [f"position_{p:02d}.txt", f"position_{p:02d}_retry.txt"])
            self.assertEqual(eval_final.judge_result(w.root, p), ("invalid", None, 2))
            # A retry that passes is used.
            w.save(q, INVALID_REPLY)
            w.save(q, reply("not_relevant", "Senior"), retry=True)
            self.assertEqual(eval_final.judge_result(w.root, q), ("valid", "not_relevant", 2))
            # Refusals: a third attempt; a retry after a valid reply; a retry with no first reply.
            before = w.tree()
            kept = position(AB_KEYS[0])
            w.save(kept, reply("relevant", "Product Manager"))
            before = w.tree()
            fresh = position(GH_KEYS[0])
            for target, refusal in ((p, f"refused: position {p} already has its retry; no third attempt (E7)"),
                                    (kept, f"refused: position {kept}'s first reply is valid; there is no retry"),
                                    (fresh, f"refused: position {fresh} has no first reply; --retry follows a failed "
                                            f"one")):
                with self.subTest(position=target):
                    with self.assertRaises(eval_final.EvalError) as caught:
                        w.save(target, reply("relevant", "Product Manager"), retry=True)
                    self.assertEqual(str(caught.exception), refusal)
            self.assertEqual(w.tree(), before)

    def full_run(self, w, special=None, labels=None):
        w.run("rules")
        w.run("draw")
        w.answer_all(special)
        if labels is not None:
            w.write(eval_final.REVEALED_FILE, labels)

    def test_E8_the_full_verdict(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = World(tmp)
            w.run("rules")
            w.run("draw")
            groups = w.judge_set()
            kept, cannot, c2, c4 = (position(k) for k in STANDARD)
            others = [p for p in groups if kind_of(w.kinds, p) == "other"]
            abstain, retried = others[0], others[1]
            special = {kept: [reply("not_relevant", "Product Manager")], cannot: [reply("relevant", "Product Manager")],
                       c2: [reply("cannot_tell", "Product Manager")], abstain: [INVALID_REPLY, INVALID_REPLY],
                       retried: [INVALID_REPLY, reply("relevant", "Constructed")]}
            w.answer_all(special)
            w.write(eval_final.REVEALED_FILE, labels_text({}))
            rows = {int(line.split(" | ")[0][2:]): line.split(" | ")[5:]
                    for line in eval_final.report_text(w.root).split("\n") if line.startswith("| ") and
                    line[2].isdigit()}
            not_judged = next(p for p in range(1, 21) if p not in groups)
            self.assertEqual(rows[kept], ["not_worth", "not_worth |"])  # the judge's valid reply governs
            self.assertEqual(rows[cannot], ["worth", "worth |"])
            self.assertEqual(rows[c2], ["unclear", "unclear |"])  # cannot_tell maps to unclear
            self.assertEqual(rows[c4], ["not_worth", "not_worth |"])
            self.assertEqual(rows[abstain], ["invalid", "not_worth |"])  # invalid after the retry: the rules' verdict
            self.assertEqual(rows[retried], ["worth (retry)", "worth |"])
            self.assertEqual(rows[not_judged], ["not judged", "not_worth |"])  # not judged: the rules' verdict
            # A judged posting with an invalid reply and no retry yet has no full verdict: refused.
            (w.root / f"eval/judge_replies/position_{abstain:02d}_retry.txt").unlink()
            with self.assertRaises(eval_final.EvalError):
                eval_final.report_text(w.root)

    @unittest.skipUnless(GIT, NO_GIT)
    def test_E9_the_reveal(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = World(tmp)
            w.run("rules")
            w.run("draw")
            commit_all(w.root)
            groups = sorted(w.judge_set())
            # Refusals, each leaving no labels and no report in the repo.
            self.assertEqual(w.run("reveal", "/nonexistent/labels.tsv"),
                             (1, "", "refused: cannot read the labels file (FileNotFoundError); nothing revealed\n"))
            changed = Path(tmp) / "elsewhere" / "changed.tsv"
            changed.write_bytes(w.labels.read_bytes().replace(b"not_worth", b"worth", 1))
            self.assertEqual(w.run("reveal", str(changed)),
                             (1, "", "refused: the labels file does not match vault/final_labels.sha256; nothing "
                                     "revealed\n"))
            w.answer_all({groups[-1]: []})  # every judged posting but one has a reply
            self.assertEqual(w.run("reveal", str(w.labels)),
                             (1, "", f"refused: position {groups[-1]} is in the judge set but has no reply yet; "
                                     f"nothing revealed\n"))
            kind = kind_of(w.kinds, groups[-1])
            w.save(groups[-1], reply(EXPECTED_ROW[kind][0], CITE[kind]))
            code, out, err = w.run("reveal", str(w.labels))  # every reply exists, but none is committed
            self.assertEqual(code, 1)
            self.assertIn("eval/judge_replies/position_", err)
            self.assertIn("is not committed, or differs from its commit (git); everything the labels are compared "
                          "against is committed before the reveal (E9)", err)
            for rel in (eval_final.REVEALED_FILE, eval_final.REPORT_FILE):
                self.assertFalse((w.root / rel).exists())
            # Works: everything committed; the labels are copied byte for byte, then the report is written.
            commit_all(w.root)
            code, out, err = w.run("reveal", str(w.labels))
            self.assertEqual((code, err), (0, ""))
            self.assertEqual(out, "revealed: vault/final_labels.tsv (matches vault/final_labels.sha256)\n"
                                  "written: eval/final/report.md\n")
            self.assertEqual((w.root / eval_final.REVEALED_FILE).read_bytes(), w.labels.read_bytes())
            self.assertTrue((w.root / eval_final.REPORT_FILE).is_file())
            # shasum -c inside vault/ verifies the copy: the hash file names final_labels.tsv.
            line = w.read(eval_final.LABELS_HASH_FILE).split()
            self.assertEqual((line[1], w.sha(eval_final.REVEALED_FILE)), ("final_labels.tsv", line[0]))
            # A second reveal never overwrites.
            self.assertEqual(w.run("reveal", str(w.labels))[2],
                             "refused: vault/final_labels.tsv already exists; nothing overwritten\n")

    def test_E10_the_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = World(tmp)
            w.run("rules")
            w.run("draw")
            groups = w.judge_set()
            kept, cannot, c2, c4 = (position(k) for k in STANDARD)
            others = [p for p in groups if kind_of(w.kinds, p) == "other"]
            unclear_label, abstain = others[0], others[1]
            special = {cannot: [reply("cannot_tell", "Product Manager")], c2: [reply("relevant", "Product Manager")],
                       c4: [reply("relevant", "Senior")], abstain: [INVALID_REPLY, INVALID_REPLY]}
            w.answer_all(special)
            w.write(eval_final.REVEALED_FILE, labels_text({kept: "worth", cannot: "worth", c4: "worth",
                                                           unclear_label: "unclear"}))
            report = eval_final.report_text(w.root)
            # Rules: fits are kept, cannot and c4; it keeps only `kept`. Full: the judge catches c4, leaves cannot
            # unclear, and keeps c2, a non-fit.
            for expected in (
                    "### Rules arm (FILTER v2, C1-C4, no liveness check)\n\n- fits missed: 2 of 3 fits\n"
                    "- fits marked unclear: 1\n- non-fits kept: 0 of 16 non-fits\n"
                    "- postings: 20 of 20; labels unclear: 1 (in the 20, never a fit or a miss)\n",
                    "### Full system (the judge where it gave a valid reply, else the rules)\n\n"
                    "- fits missed: 1 of 3 fits\n- fits marked unclear: 1\n- non-fits kept: 1 of 16 non-fits\n",
                    f"- judge set: {len(groups)} of 20 (kept 1, cannot_tell 1, risky 2, random 15); seed 35c8b2b0\n"
                    f"- valid replies: {len(groups) - 1}; invalid after a retry (abstained): 1; retries: 1\n",
                    f"| {abstain} | {FINAL_ORDER[abstain - 1][1]} | not_worth | not_worth | C1; C2 | invalid | "
                    f"not_worth |",
                    f"| {c4} | {FINAL_ORDER[c4 - 1][1]} | worth | not_worth | C4 | worth | worth |"):
                self.assertIn(expected, report)
            for key in FINAL_ORDER:  # ids, every one; titles and text, none
                self.assertIn(f" | {key[1]} | ", report)
            for text in (SECRET, "Product Manager", "Constructed Analyst", "Constructed Designer", "Austin", "Senior"):
                self.assertNotIn(text, report)
            self.assertNotIn("2026-", report)  # no time inside the report
            # No fits in the pool: the report says the pool shows none.
            (w.root / eval_final.REVEALED_FILE).unlink()
            w.write(eval_final.REVEALED_FILE, labels_text({kept: "unclear"}))
            none = eval_final.report_text(w.root)
            self.assertEqual(none.count("- fits missed: the pool shows none (0 fits)\n"), 2)
            self.assertIn("- non-fits kept: 0 of 19 non-fits\n", none)  # rules: the kept posting is labeled unclear
            self.assertIn("- non-fits kept: 2 of 19 non-fits\n", none)  # full: c2 and c4
            # A labels file that fails label_view's check is refused.
            (w.root / eval_final.REVEALED_FILE).unlink()
            w.write(eval_final.REVEALED_FILE, labels_text({}).replace("not_worth", "maybe", 1))
            with self.assertRaises(eval_final.EvalError) as caught:
                eval_final.report_text(w.root)
            self.assertEqual(str(caught.exception),
                             "refused: vault/final_labels.tsv fails label_view's final check (1 problems)")

    def test_E11_recomputing(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = World(tmp)
            self.full_run(w, labels=w.labels.read_text(encoding="utf-8"))
            w.write(eval_final.REPORT_FILE, eval_final.report_text(w.root))
            identical = "identical: eval/final/report.md, eval/final/judge_set.tsv\n"
            plain = ("rebuild mode: plain (committed files in this folder only; trusts the checker results saved with "
                     "each reply)\n")
            self.assertEqual(w.run("rebuild"), (0, plain + identical, ""))
            self.assertEqual(w.run("rebuild", "--from-corpus"),
                             (0, "rebuild mode: from corpus (recomputes the rules from the corpus and re-checks every "
                                 "reply against its posting, then the report)\nidentical: eval/final/report.md, "
                                 "eval/final/rules.tsv, every reply's checker result, eval/final/judge_set.tsv\n", ""))
            # Plain mode needs nothing outside this folder: with the corpus gone, it still recomputes the report.
            shutil.move(str(w.root / "corpus"), str(Path(tmp) / "corpus-away"))
            with opened_files() as opened:
                self.assertEqual(w.run("rebuild"), (0, plain + identical, ""))
            self.assertEqual([path for path in opened if not Path(path).resolve().is_relative_to(w.root.resolve())
                              and "site-packages" not in path and not path.startswith(sys.prefix)], [])
            self.assertEqual(w.run("rebuild", "--from-corpus")[0], 1)  # from corpus needs the corpus
            shutil.move(str(Path(tmp) / "corpus-away"), str(w.root / "corpus"))
            # Catching a problem: an edited report, then a saved checker result the reply does not support.
            report = w.root / eval_final.REPORT_FILE
            report.write_text(w.read(eval_final.REPORT_FILE).replace("fits missed", "fits  missed", 1), encoding="utf-8")
            self.assertEqual(w.run("rebuild"), (1, plain + "differs: eval/final/report.md\n", ""))
            w.write(eval_final.REPORT_FILE, eval_final.report_text(w.root))
            p = min(w.judge_set())
            sidecar = w.root / f"eval/judge_replies/position_{p:02d}.json"
            record = json.loads(sidecar.read_text(encoding="utf-8"))
            record["verdict"] = "relevant" if record["verdict"] != "relevant" else "not_relevant"
            sidecar.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            code, out, err = w.run("rebuild", "--from-corpus")
            self.assertEqual(code, 1)
            self.assertIn(f"differs: eval/judge_replies/position_{p:02d}.json\n", out)
            self.assertIn("differs: eval/final/report.md\n", out)
            self.assertEqual(w.run("rebuild")[1], plain + "differs: eval/final/report.md\n")



# ---------------------------------------------------------------- Build 3b: D6's checker fix and the re-check

PERSONA = json.loads((PROJECT / "resume_persona.json").read_text(encoding="utf-8"))


def list_reply(verdict, cite):
    """A constructed judge-v2 reply citing each résumé list whole, as CANDIDATE shows it (not Claude output)."""
    lines = [f"VERDICT: {verdict}"]
    lines += [f"RESUME_FIELD: {name}=" + " | ".join(PERSONA[name]) for name in ("target_titles", "locations", "skills")]
    lines += ["RESUME_FIELD: max_years_required=3", f"POSTING_FIELD: title={cite}",
              "REASON: Constructed reply, not Claude output."]
    return ("\n".join(lines) + "\n").encode("utf-8")


def old_save(root, corpus, p, data):
    """A first reply saved as Build 3 saved it, before D6: the single-entry rule, and no checker_rule in the record."""
    with mock.patch.dict(replies.VERSIONS[replies.JUDGE_V2], {"joined_lists": False}):
        eval_final.save(root, corpus, str(p), MODEL, CHAT, False, data, COLLECTED)
    path = Path(root) / f"eval/judge_replies/position_{p:02d}.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    del record["checker_rule"]
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return record


def with_code(root):
    """The checker and evaluation code, copied in, so the re-check's committed-code check has files to check."""
    for folder in ("agent", "tools"):
        shutil.copytree(PROJECT / folder, Path(root) / folder, ignore=shutil.ignore_patterns("__pycache__"))


BAD = position(GH_KEYS[1])  # the risky C2 posting, always judged: its reply cites a title the posting lacks
MISSING_CITE = "Nowhere-in-this-posting"


def prechecked(tmp, bad=True, kinds=STANDARD):
    """rules, draw, and every judged position's first reply saved before the fix, all whole-list citations."""
    w = World(tmp, kinds=kinds)
    with_code(w.root)
    w.run("rules")
    w.run("draw")
    groups = sorted(w.judge_set())
    for p in groups:
        kind = kind_of(w.kinds, p)
        old_save(w.root, w.corpus, p, list_reply(EXPECTED_ROW[kind][0], MISSING_CITE if bad and p == BAD else CITE[kind]))
    return w, groups


def recheck_files(root):
    return sorted(q.name for q in (Path(root) / eval_final.REPLIES_DIR).glob("*_recheck.json"))


class RecheckCases(unittest.TestCase):
    def test_D6_checker_accepts_entries_joined_by_bar(self):
        posting = {"title": "Product Manager", "location": {"name": "New York"}, "content": "Python"}

        def problems(field, value, version="judge-v2"):
            text = f"VERDICT: relevant\nRESUME_FIELD: {field}={value}\nPOSTING_FIELD: title=Product Manager\nREASON: x\n"
            return replies.validate_reply(text, PERSONA, posting, version=version).reasons

        joined = {name: " | ".join(PERSONA[name]) for name in ("target_titles", "locations", "skills")}
        for field, value in [("target_titles", "Product Manager"), *joined.items(), ("skills", "SQL | Python"),
                             ("locations", "Remote | NYC"), ("skills", "Python | Python"), ("max_years_required", "3")]:
            with self.subTest(passes=value):
                self.assertEqual(problems(field, value), [])
        refused = {
            ("skills", "Python, SQL"): "RESUME_FIELD skills='Python, SQL' is not a résumé skills value",
            ("skills", "Python  |  SQL"): "RESUME_FIELD skills='Python  |  SQL': 'Python ', ' SQL' are not a résumé "
                                          "skills entry",
            ("skills", "Python|SQL"): "RESUME_FIELD skills='Python|SQL' is not a résumé skills value",
            ("skills", "Python | "): "RESUME_FIELD skills='Python | ': '' is not a résumé skills entry",
            ("skills", "Python | | SQL"): "RESUME_FIELD skills='Python | | SQL': '| SQL' is not a résumé skills entry",
            ("skills", "Python | Go"): "RESUME_FIELD skills='Python | Go': 'Go' is not a résumé skills entry",
            ("target_titles", "Product Manager | New York"): "RESUME_FIELD target_titles='Product Manager | New "
                                                             "York': 'New York' is not a résumé target_titles entry",
            ("max_years_required", "3 | 3"): "RESUME_FIELD max_years_required='3 | 3' is not a résumé "
                                             "max_years_required value",
        }
        for (field, value), reason in refused.items():
            with self.subTest(refused=value):
                self.assertEqual(problems(field, value), [reason])
        # v1 is unchanged: a joined list is still not one entry.
        self.assertEqual(problems("skills", joined["skills"], version=None),
                         [f"RESUME_FIELD skills={joined['skills']!r} is not a résumé skills value"])
        self.assertEqual(problems("skills", "Python", version=None), [])
        # POSTING_FIELD citations are still matched exactly, under judge-v2 too.
        text = "VERDICT: relevant\nRESUME_FIELD: skills=Python\nPOSTING_FIELD: title=Product | Manager\nREASON: x\n"
        self.assertEqual(replies.validate_reply(text, PERSONA, posting, version="judge-v2").reasons,
                         ["POSTING_FIELD title='Product | Manager' is not in the posting's title after §4 cleanup"])

    @unittest.skipUnless(GIT, NO_GIT)
    def test_D6_recheck_writes_new_records_once(self):
        with tempfile.TemporaryDirectory() as tmp:
            w, groups = prechecked(tmp)
            originals = {k: v for k, v in w.tree().items() if k.startswith(eval_final.REPLIES_DIR)}
            self.assertTrue(all(json.loads(w.read(f"eval/judge_replies/position_{p:02d}.json"))["checker"] == "invalid"
                                for p in groups))  # the old rule failed every whole-list citation
            # Refusals before the commit, and once the reveal has happened.
            code, out, err = w.run("recheck")
            self.assertEqual((code, out), (1, ""))
            self.assertIn("is not committed, or differs from its commit (git); the re-check runs once, on committed "
                          "code and committed replies (D6)", err)
            w.write(eval_final.REVEALED_FILE, "x\n")
            self.assertEqual(w.run("recheck"), (1, "", "refused: the reveal has already happened (vault/final_labels.tsv "
                                                      "exists); the re-check comes before it\n"))
            (w.root / eval_final.REVEALED_FILE).unlink()
            commit_all(w.root)
            # Works: one record per judged position, counts only, the switch line, the originals untouched.
            fixed = eval_final.datetime(2026, 12, 15, 18, 0, tzinfo=eval_final.timezone.utc)
            with mock.patch.object(eval_final, "datetime") as clock:
                clock.now.return_value = fixed
                code, out, err = w.run("recheck")
            self.assertEqual((code, err), (0, ""))
            n = len(groups)
            self.assertEqual(out, f"re-checked {n} first replies (judge-v2, D6 (2026-12-15)): valid {n - 1}, invalid 1\n"
                                  f"still invalid, by problem kind (a reply can count in more than one): format 0, "
                                  f"RESUME_FIELD 0, POSTING_FIELD 1\n"
                                  f"written: {n} records, eval/judge_replies/position_NN_recheck.json\n"
                                  f"{eval_final.SWITCH_LINE}\n")
            self.assertEqual(leaked(out), [])
            self.assertIn("relevant", "".join(json.loads(w.read(f"eval/judge_replies/{name}"))["verdict"] or ""
                                              for name in recheck_files(w.root)))
            for verdict in ("relevant", "not_relevant", "cannot_tell", "worth", "unclear"):
                self.assertNotIn(verdict, out)  # counts only, never a verdict
            self.assertEqual({k: v for k, v in w.tree().items() if k in originals}, originals)
            self.assertEqual(recheck_files(w.root), [f"position_{p:02d}_recheck.json" for p in groups])
            record = json.loads(w.read(f"eval/judge_replies/position_{BAD:02d}_recheck.json"))
            head = git(w.root, "rev-parse", "HEAD").stdout.strip()
            self.assertEqual({k: record[k] for k in ("position", "attempt", "rechecks", "checker", "checker_rule",
                                                     "verdict", "commit", "rechecked")},
                             {"position": BAD, "attempt": 1, "rechecks": f"position_{BAD:02d}.txt", "checker": "invalid",
                              "checker_rule": "judge-v2, D6 (2026-12-15)", "verdict": None, "commit": head,
                              "rechecked": "2026-12-15T18:00:00Z"})
            self.assertEqual(record["original_record_sha256"], w.sha(f"eval/judge_replies/position_{BAD:02d}.json"))
            self.assertEqual(set(record["code_sha256"]), set(eval_final.CHECKER_CODE + eval_final.EVAL_CODE))
            # It runs once.
            commit_all(w.root)
            self.assertEqual(w.run("recheck"), (1, "", f"refused: eval/judge_replies/position_{groups[0]:02d}_recheck.json "
                                                      f"already exists; the re-check runs once\n"))
        # With nothing left invalid, no switch line: the next step is the reveal.
        with tempfile.TemporaryDirectory() as tmp:
            w, groups = prechecked(tmp, bad=False)
            commit_all(w.root)
            code, out, err = w.run("recheck")
            self.assertEqual((code, err), (0, ""))
            self.assertNotIn("stop:", out)
            self.assertTrue(out.endswith("next: commit eval/judge_replies/; every judged position has a valid reply, so "
                                         "no retry; then the reveal\n"))
        # The later refusals, each writing nothing.
        def retry_file(w, groups):
            (w.root / f"eval/judge_replies/position_{groups[0]:02d}_retry.txt").write_bytes(b"x")

        def first_missing(w, groups):
            for suffix in ("txt", "json"):
                (w.root / f"eval/judge_replies/position_{groups[-1]:02d}.{suffix}").unlink()

        def other_prompt(w, groups):
            path = w.root / f"eval/judge_replies/position_{groups[0]:02d}.json"
            record = json.loads(path.read_text(encoding="utf-8"))
            record["prompt_sha256"] = "0" * 64
            path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

        def saved_after_fix(w, groups):
            for suffix in ("txt", "json"):
                (w.root / f"eval/judge_replies/position_{groups[0]:02d}.{suffix}").unlink()
            kind = kind_of(w.kinds, groups[0])
            w.save(groups[0], list_reply(EXPECTED_ROW[kind][0], CITE[kind]))

        cases = {
            "a retry": (retry_file, "refused: eval/judge_replies/position_{first:02d}_retry.txt exists; the re-check "
                                    "comes before any retry or abstention\n"),
            "no first reply": (first_missing, "refused: position {last} is in the judge set but has no first reply; "
                                              "nothing re-checked\n"),
            "another prompt": (other_prompt, "refused: position {first}'s first reply was not saved with the committed "
                                             "judge-v2 prompt; nothing re-checked\n"),
            "saved after the fix": (saved_after_fix, "refused: position {first}'s first reply was saved under the "
                                                     "current checker rule; the re-check is only for replies saved "
                                                     "before D6's fix\n"),
        }
        for name, (change, refusal) in cases.items():
            with self.subTest(refusal=name), tempfile.TemporaryDirectory() as tmp:
                w, groups = prechecked(tmp)
                change(w, groups)
                commit_all(w.root)
                self.assertEqual(w.run("recheck"), (1, "", refusal.format(first=groups[0], last=groups[-1])))
                self.assertEqual(recheck_files(w.root), [])

    @unittest.skipUnless(GIT, NO_GIT)
    def test_D6_recheck_counts_as_attempt_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            w, groups = prechecked(tmp)
            commit_all(w.root)
            good = position(AB_KEYS[0])  # the kept posting
            # Before the re-check: a first reply saved before the fix gets no retry chat and no retry.
            self.assertEqual(w.prep(str(BAD), "--set", "final"),
                             (1, "", f"refused: position {BAD}'s first reply was saved before D6's checker fix; run "
                                     f"tools/eval_final.py recheck before any retry chat\n", []))
            with self.assertRaises(eval_final.EvalError) as caught:
                w.save(BAD, reply("not_relevant", "Product Manager"), retry=True)
            self.assertEqual(str(caught.exception), f"refused: position {BAD}'s first reply was saved before D6's "
                                                    f"checker fix; run tools/eval_final.py recheck before any retry")
            self.assertEqual(eval_final.judge_result(w.root, good), ("pending", None, 1))
            self.assertEqual(w.run("recheck")[0], 0)
            commit_all(w.root)
            # Valid on re-check counts as attempt 1 valid: no further chat, no retry.
            self.assertEqual(eval_final.judge_result(w.root, good), ("valid", "relevant", 1))
            self.assertEqual(eval_final.first_record(w.root, good)[1], True)
            self.assertEqual(w.prep(str(good), "--set", "final"),
                             (1, "", f"refused: position {good} already has a valid reply; no further chat\n", []))
            with self.assertRaises(eval_final.EvalError) as caught:
                w.save(good, reply("relevant", "Product Manager"), retry=True)
            self.assertEqual(str(caught.exception), f"refused: position {good}'s first reply is valid; there is no retry")
            # Still invalid on re-check: its one normal retry (E7), then no third attempt.
            self.assertEqual(eval_final.judge_result(w.root, BAD), ("pending", None, 1))
            code, out, err, copied = w.prep(str(BAD), "--set", "final")
            self.assertEqual((code, err, len(copied)), (0, "", 1))
            w.save(BAD, reply("not_relevant", "Product Manager"), retry=True)
            self.assertEqual(eval_final.judge_result(w.root, BAD), ("valid", "not_relevant", 2))
            with self.assertRaises(eval_final.EvalError):
                w.save(BAD, reply("not_relevant", "Product Manager"), retry=True)
            # The draw still refuses: replies exist.
            (w.root / eval_final.JUDGE_SET_FILE).unlink()
            self.assertEqual(w.run("draw")[2], "refused: eval/judge_replies/ already holds a reply; the judge set is "
                                               "drawn before any chat\n")

    @unittest.skipUnless(GIT, NO_GIT)
    def test_D6_recheck_in_reveal_report_and_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            w, groups = prechecked(tmp)
            commit_all(w.root)
            w.run("recheck")
            w.save(BAD, reply("not_relevant", "Product Manager"), retry=True)
            # The reveal's committed-file check includes the re-check records.
            commit_all(w.root)
            (w.root / f"eval/judge_replies/position_{groups[0]:02d}_recheck.json").write_text("{}\n", encoding="utf-8")
            code, out, err = w.run("reveal", str(w.labels))
            self.assertEqual(code, 1)
            git(w.root, "checkout", "--", f"eval/judge_replies/position_{groups[0]:02d}_recheck.json")
            git(w.root, "rm", "-q", "--cached", f"eval/judge_replies/position_{groups[1]:02d}_recheck.json")
            git(w.root, "commit", "-q", "-m", "one record untracked")
            code, out, err = w.run("reveal", str(w.labels))
            self.assertEqual((code, out), (1, ""))
            self.assertEqual(err, f"refused: eval/judge_replies/position_{groups[1]:02d}_recheck.json is not committed, "
                                  f"or differs from its commit (git); everything the labels are compared against is "
                                  f"committed before the reveal (E9)\n")
            commit_all(w.root)
            self.assertEqual(w.run("reveal", str(w.labels))[0], 0)
            report = w.read(eval_final.REPORT_FILE)
            n = len(groups)
            self.assertIn(f"- valid on re-check: {n - 1} of {n} re-checked (D6)\n", report)
            good = position(AB_KEYS[0])
            self.assertIn(f"| {good} | {FINAL_ORDER[good - 1][1]} | not_worth | worth | - | worth (re-check) | worth |",
                          report)
            self.assertIn(f"| {BAD} | {FINAL_ORDER[BAD - 1][1]} | not_worth | not_worth | C2 | not_worth (retry) | "
                          f"not_worth |", report)
            for p in groups:
                self.assertIn(f"- `eval/judge_replies/position_{p:02d}_recheck.json` ", report)
            # Rebuilds: from corpus compares the current checker with the re-check record, not the original.
            self.assertEqual(json.loads(w.read(f"eval/judge_replies/position_{good:02d}.json"))["checker"], "invalid")
            self.assertEqual(w.run("rebuild")[0], 0)
            code, out, err = w.run("rebuild", "--from-corpus")
            self.assertEqual((code, err), (0, ""))
            self.assertIn("identical:", out)
            path = w.root / f"eval/judge_replies/position_{good:02d}_recheck.json"
            record = json.loads(path.read_text(encoding="utf-8"))
            record["verdict"] = "not_relevant"
            path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
            code, out, err = w.run("rebuild", "--from-corpus")
            self.assertEqual(code, 1)
            self.assertIn(f"differs: eval/judge_replies/position_{good:02d}_recheck.json\n", out)
            self.assertIn("differs: eval/final/report.md\n", out)
            self.assertIn("differs: eval/final/report.md\n", w.run("rebuild")[1])
            # A changed original record no longer matches its re-check record: refused.
            original = w.root / f"eval/judge_replies/position_{good:02d}.json"
            original.write_text(original.read_text(encoding="utf-8") + " ", encoding="utf-8")
            code, out, err = w.run("rebuild")
            self.assertEqual(code, 1)
            self.assertIn(f"position_{good:02d}_recheck.json does not describe position_{good:02d}.txt and "
                          f"position_{good:02d}.json as they are", err)


# ---------------------------------------------------------------- Build 3b: the commands as typed, as processes

TYPED_FINAL = ([("greenhouse:stripe", str(9100000 + i)) for i in range(10)]
               + [("greenhouse:duolingo", str(9200000 + i)) for i in range(5)]
               + [("ashby:notion", f"c-typed-{i:02d}") for i in range(5)])
TYPED_ORDER = V.by_rank(TYPED_FINAL)
TYPED_KINDS = {TYPED_FINAL[15]: "kept", TYPED_FINAL[0]: "cannot", TYPED_FINAL[1]: "risky_c2", TYPED_FINAL[10]: "risky_c4"}
TYPED_BAD = TYPED_ORDER.index(TYPED_FINAL[1]) + 1


def typed_job(key, kind):
    board, posting_id = key
    if kind == "other":
        return V.gh_job(posting_id) if board.startswith("greenhouse:") else V.ab_job(posting_id)
    title, location, text = KINDS[kind]
    if board.startswith("greenhouse:"):
        return V.gh_job(posting_id, title=title, location={"name": location},
                        content=None if text is None else f"&lt;p&gt;{text}&lt;/p&gt;")
    return V.ab_job(posting_id, title=title, location=location, descriptionPlain=text)


class TypedWorld:
    """A project folder with its own copy of tools/ and agent/, its corpus at seal_draw.CORPUS's paths (the
    20 real file names, constructed contents), and fake pbcopy and pbpaste at the front of PATH. Every command
    runs as a separate process, as typed, from the project folder, with no PYTHONPATH."""

    def __init__(self, tmp):
        from tools import seal_draw
        self.tmp = Path(tmp)
        self.root = self.tmp / "project"
        with_code(self.root)
        V.write(self.root, "resume_persona.json", (PROJECT / "resume_persona.json").read_text(encoding="utf-8"))
        V.write(self.root, eval_final.PROMPT_FILE, (PROJECT / eval_final.PROMPT_FILE).read_text(encoding="utf-8"))
        V.write(self.root, "vault/final_heldout_ids.tsv", V.seal_tsv([("product", TYPED_FINAL[:15]),
                                                                     ("other", TYPED_FINAL[15:])]))
        for name, start in (("vault/js3_heldout_ids_v2.tsv", 9300000), ("vault/js3_heldout_ids.tsv", 9400000)):
            keys = [("greenhouse:robinhood", str(start + i)) for i in range(30)]
            V.write(self.root, name, V.seal_tsv([("product", keys[:22]), ("other", keys[22:])]))
        manifest = ["path\tboard_key\tutc_time\tsha256\tjobs\tunique_ids\tsha256sums_check\tsidecar_check"]
        for board, rel, utc in seal_draw.CORPUS:
            jobs = [typed_job(key, TYPED_KINDS.get(key, "other")) for key in TYPED_FINAL if key[0] == board]
            V.write(self.root, rel, {"jobs": jobs})
            digest = hashlib.sha256((self.root / rel).read_bytes()).hexdigest()
            manifest.append(f"{rel}\t{board}\t{utc}\t{digest}\t0\t0\tnot listed\tno sidecar")
        V.write(self.root, "vault/corpus_manifest.tsv", "\n".join(manifest) + "\n")
        sealed = hashlib.sha256((self.root / "vault/final_heldout_ids.tsv").read_bytes()).hexdigest()
        V.write(self.root, "vault/final_heldout_ids.sha256", f"{sealed}  vault/final_heldout_ids.tsv\n")
        self.labels = self.tmp / "elsewhere" / "labels.tsv"
        rows = ["\t".join([str(p), b, i, "not_worth", "role", f"constructed evidence {p}"])
                for p, (b, i) in enumerate(TYPED_ORDER, start=1)]
        V.write(self.tmp, "elsewhere/labels.tsv", "\n".join(["\t".join(label_view.LABEL_HEADER)] + rows) + "\n")
        digest = hashlib.sha256(self.labels.read_bytes()).hexdigest()
        V.write(self.root, eval_final.LABELS_HASH_FILE, f"{digest}  final_labels.tsv\n")
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        for name, body in (("pbcopy", 'cat > "$FAKE_CLIPBOARD"'), ("pbpaste", 'cat "$FAKE_REPLY"')):
            (bin_dir / name).write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
            (bin_dir / name).chmod(0o755)
        self.clipboard, self.reply = self.tmp / "clipboard.txt", self.tmp / "reply.txt"
        self.env = {k: v for k, v in os.environ.items() if k not in ("PYTHONPATH", "PYTHONHOME", "PYTHONSTARTUP")}
        self.env.update(PATH=str(bin_dir) + os.pathsep + os.environ.get("PATH", ""), FAKE_CLIPBOARD=str(self.clipboard),
                        FAKE_REPLY=str(self.reply))

    def typed(self, *argv):
        """python3.13 -B <argv>, run from the project folder as its own process."""
        done = subprocess.run([sys.executable, "-B", *argv], cwd=self.root, env=self.env, capture_output=True,
                              text=True)
        return done.returncode, done.stdout, done.stderr

    def judge_set(self):
        return sorted(eval_final.read_judge_set(self.root))

    def kind(self, p):
        return TYPED_KINDS.get(TYPED_ORDER[p - 1], "other")


class TypedCommands(unittest.TestCase):
    def assert_one_line_refusal(self, result, text=None, out_before=""):
        code, out, err = result
        self.assertEqual((code, out), (1, out_before), err)
        self.assertNotIn("Traceback", err)
        self.assertEqual(err.count("\n"), 1, err)
        self.assertTrue(err.startswith("refused: "), err)
        if text is not None:
            self.assertEqual(err, text)

    def test_commands_run_as_typed_without_pythonpath(self):
        """The import bug: every command runs as a plain process, with no PYTHONPATH and outside any git repository."""
        with tempfile.TemporaryDirectory() as tmp:
            t = TypedWorld(tmp)
            for tool in ("tools/eval_final.py", "tools/prep_chat.py", "tools/save_reply.py"):
                with self.subTest(help=tool):
                    code, out, err = t.typed(tool, "--help")
                    self.assertEqual((code, err), (0, ""))
            # Step 3's two commands: one-line refusals, no traceback.
            self.assert_one_line_refusal(t.typed("tools/prep_chat.py", "21", "--set", "final"),
                                         "refused: --set final takes a position 1-20, not an id or anything else\n")
            self.assert_one_line_refusal(t.typed("tools/save_reply.py", "21", "--set", "final", "--model", "x", "--chat",
                                                 "y", "--from-file", "/nonexistent"),
                                         "refused: cannot read --from-file (FileNotFoundError)\n")
            # Works with no git: the rules arm, the draw, and a reply saved from the (fake) clipboard.
            self.assertEqual(t.typed("tools/eval_final.py", "rules")[0], 0)
            code, out, err = t.typed("tools/eval_final.py", "draw")
            self.assertEqual((code, err), (0, ""))
            p = TYPED_BAD
            t.reply.write_bytes(list_reply("not_relevant", "Product Manager"))
            code, out, err = t.typed("tools/save_reply.py", str(p), "--set", "final", "--model", MODEL, "--chat", CHAT)
            self.assertEqual((code, err), (0, ""))
            self.assertIn("checker: valid\n", out)  # whole-list citations pass under D6
            # The commands that need git, or later steps, refuse in one line.
            for argv in (("tools/prep_chat.py", str(p), "--set", "final"), ("tools/eval_final.py", "recheck"),
                         ("tools/eval_final.py", "reveal", str(t.labels))):
                with self.subTest(refuses=argv):
                    self.assert_one_line_refusal(t.typed(*argv))
            # rebuild names its mode first, then refuses: no labels have been revealed.
            self.assert_one_line_refusal(t.typed("tools/eval_final.py", "rebuild"),
                                         "refused: vault/final_labels.tsv is missing or does not match "
                                         "vault/final_labels.sha256\n",
                                         out_before="rebuild mode: plain (committed files in this folder only; trusts "
                                                    "the checker results saved with each reply)\n")

    @unittest.skipUnless(GIT, NO_GIT)
    def test_run_order_as_typed_fresh(self):
        """Build 3's run order, every command as typed, a commit after each step."""
        with tempfile.TemporaryDirectory() as tmp:
            t = TypedWorld(tmp)
            for step in ("rules", "draw"):
                code, out, err = t.typed("tools/eval_final.py", step)
                self.assertEqual((code, err), (0, ""), step)
                commit_all(t.root)
            for p in t.judge_set():
                code, out, err = t.typed("tools/prep_chat.py", str(p), "--set", "final")
                self.assertEqual((code, err), (0, ""))
                self.assertTrue(t.clipboard.read_text(encoding="utf-8").startswith("PROMPT_VERSION: judge-v2\n"))
                self.assertIn("\nTITLE: ", t.clipboard.read_text(encoding="utf-8"))
                t.reply.write_bytes(list_reply(EXPECTED_ROW[t.kind(p)][0], CITE[t.kind(p)]))
                code, out, err = t.typed("tools/save_reply.py", str(p), "--set", "final", "--model", MODEL, "--chat", CHAT)
                self.assertEqual((code, err), (0, ""))
                self.assertIn("checker: valid\n", out)
                commit_all(t.root)
            # A second save for a position refuses in one line.
            self.assert_one_line_refusal(t.typed("tools/save_reply.py", str(t.judge_set()[0]), "--set", "final",
                                                 "--model", MODEL, "--chat", CHAT))
            code, out, err = t.typed("tools/eval_final.py", "reveal", str(t.labels))
            self.assertEqual((code, err), (0, ""))
            line = (t.root / eval_final.LABELS_HASH_FILE).read_text(encoding="utf-8").split()
            self.assertEqual(hashlib.sha256((t.root / eval_final.REVEALED_FILE).read_bytes()).hexdigest(), line[0])
            for argv in (("rebuild",), ("rebuild", "--from-corpus")):
                code, out, err = t.typed("tools/eval_final.py", *argv)
                self.assertEqual((code, err), (0, ""))
                self.assertIn("identical: eval/final/report.md", out)
            commit_all(t.root)

    @unittest.skipUnless(GIT, NO_GIT)
    def test_run_order_as_typed_recheck(self):
        """Build 3b's run order from where the real evaluation stands: first replies saved before the fix, then
        the re-check, the stop, one retry, the reveal and the rebuilds, every command as typed."""
        with tempfile.TemporaryDirectory() as tmp:
            t = TypedWorld(tmp)
            for step in ("rules", "draw"):
                self.assertEqual(t.typed("tools/eval_final.py", step)[0], 0)
                commit_all(t.root)
            from tools import seal_draw
            for p in t.judge_set():  # as Build 3 saved them: written in-process, in Build 3's record format
                cite = MISSING_CITE if p == TYPED_BAD else CITE[t.kind(p)]
                old_save(t.root, seal_draw.CORPUS, p, list_reply(EXPECTED_ROW[t.kind(p)][0], cite))
            commit_all(t.root)
            # A retry before the re-check refuses.
            t.reply.write_bytes(list_reply("not_relevant", "Product Manager"))
            self.assert_one_line_refusal(t.typed("tools/save_reply.py", str(TYPED_BAD), "--set", "final", "--model",
                                                 MODEL, "--chat", CHAT, "--retry"))
            code, out, err = t.typed("tools/eval_final.py", "recheck")
            self.assertEqual((code, err), (0, ""))
            n = len(t.judge_set())
            self.assertTrue(out.startswith(f"re-checked {n} first replies (judge-v2, D6 (2026-12-15)): valid {n - 1}, "
                                           f"invalid 1\n"))
            self.assertTrue(out.endswith(eval_final.SWITCH_LINE + "\n"))  # the stop is visible in the output
            commit_all(t.root)
            # (Prasad decides here.) Then the one retry, the reveal and the rebuilds.
            self.assertEqual(t.typed("tools/prep_chat.py", str(TYPED_BAD), "--set", "final")[0], 0)
            code, out, err = t.typed("tools/save_reply.py", str(TYPED_BAD), "--set", "final", "--model", MODEL, "--chat",
                                     CHAT, "--retry")
            self.assertEqual((code, err), (0, ""))
            self.assertIn("checker: valid\n", out)
            commit_all(t.root)
            self.assertEqual(t.typed("tools/eval_final.py", "reveal", str(t.labels))[:2],
                             (0, "revealed: vault/final_labels.tsv (matches vault/final_labels.sha256)\n"
                                 "written: eval/final/report.md\n"))
            report = (t.root / eval_final.REPORT_FILE).read_text(encoding="utf-8")
            self.assertIn("(re-check)", report)
            self.assertIn("(retry)", report)
            for argv in (("rebuild",), ("rebuild", "--from-corpus")):
                code, out, err = t.typed("tools/eval_final.py", *argv)
                self.assertEqual((code, err), (0, ""))
                self.assertIn("identical: eval/final/report.md", out)


if __name__ == "__main__":
    unittest.main()
