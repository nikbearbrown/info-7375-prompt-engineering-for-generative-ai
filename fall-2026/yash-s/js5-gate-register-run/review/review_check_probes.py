#!/usr/bin/env python3
"""Read-only probes behind review/REVIEW-CHECK.md: checks of the independent review's factual premises.

Nothing in this project is changed: probe 2 works on a SYNTHETIC project in a temporary folder (tests/helpers.py),
the other probes only read files. Run offline, ideally in the network-denying sandbox:
    PYTHONDONTWRITEBYTECODE=1 python3 -B review/review_check_probes.py
Written by Claude Code on 2026-12-13.
"""
import hashlib
import json
import re
import sys
from pathlib import Path

JS5 = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(JS5), str(JS5 / "tests")]
import helpers as H          # noqa: E402  (loads the test network guard)
import approve as AP         # noqa: E402
import fingerprint as FP     # noqa: E402
import gate as G             # noqa: E402
import proposal as PR        # noqa: E402

PROP = JS5 / "proposals" / "prop-js5-live-2026-12-12.json"


def probe1_authorization_paraphrases():
    print("PROBE 1 (F2): proposal.py's authorization patterns on paraphrases (in memory)")
    cases = [("expected skip", "must be a U.S. citizen or permanent resident"), ("expected skip", "This position is open to U.S. citizens only"),
             ("expected skip", "Must be a US Citizen"), ("expected escalate", "we do not sponsor H-1B"),
             ("expected escalate", "Applicants must be authorized to work in the United States without sponsorship"),
             ("expected escalate", "We are not able to sponsor work visas for this position"),
             ("expected escalate", "Sponsorship is not available for this role"),
             ("expected skip or escalate", "Candidates must be eligible for a security clearance"),
             ("expected skip or escalate", "requires the ability to obtain a U.S. government security clearance"),
             ("expected no match (negation)", "citizenship is not required")]
    for want, text in cases:
        e, u = PR.AUTH_EXPLICIT.search(text), PR.AUTH_UNCERTAIN.search(text)
        got = "skip" if e else "escalate" if u else "no match"
        print(f"  {want:<28} {got:<9} {text!r}")
    p = json.loads(PROP.read_text(encoding="utf-8"))
    print(f"  live proposal: explicit-authorization skips {sum(x['reason'].startswith('explicit authorization') for x in p['pre_review'])}, "
          f"escalations {sum(x['outcome'] == 'escalate' for x in p['pre_review'])}")
    docs = {b: json.loads((JS5 / s["raw_file"]).read_text(encoding="utf-8")) for b, s in p["sources"].items()}
    pat = re.compile(r"[^.\n]{0,90}\b(sponsor\w*|clearance|citizen\w*|U\.S\. person|export control|work authori[sz]ation|authorized to work)\b[^.\n]{0,90}", re.I)
    standard = ("We do sponsor visas", "aren't able to successfully sponsor visas for every role", "make every reasonable effort to get you a visa")
    n = 0
    for it in p["items"]:
        b, pid = it["key"].split(":", 1)
        j = next(x for x in docs[b]["jobs"] if str(x["id"]) == pid)
        t = PR.plain(j.get("content") or j.get("descriptionHtml") or j.get("descriptionPlain"))
        n += any(not any(s in m.group(0) for s in standard) for m in pat.finditer(t))
    print(f"  the 44 proposed postings: {n} carry authorization wording beyond Anthropic's standard Logistics text")


def probe2_shortlist_after_approval():
    print("PROBE 2 (F4): the real gate.py and approve.py on a SYNTHETIC project in a temporary folder")
    key = "anthropic:101"

    def fp(root):
        return FP.proposal_fingerprint(json.loads((root / "proposals" / "prop-r.json").read_text()))

    def approve(root, d, h):
        return AP.record_decisions("prop-r", H.APPROVER, fp(root)[:12], d, root, now=H.at(h))

    def net(skip=()):
        return H.FakeNet(anthropic_ids=[100 + i for i in range(8) if f"anthropic:{100 + i}" not in skip],
                         openai_ids=[f"o{i}" for i in range(4)], lookups={"101": 404})

    def apply(root, h, n):
        return G.apply("prop-r", n.get, root, now=H.at(h), sleep=n.sleep)

    def view(root):
        return {e["key"] for e in json.loads((root / "shortlist" / "approved.json").read_text())["entries"]}

    tmp, root, _ = H.make_root()
    approve(root, {key: "approve"}, 1); apply(root, 2, net()); approve(root, {key: "refuse"}, 3); s = apply(root, 3.5, net())
    print(f"  A. later 'refuse': state {s['states'][key]}; still on the shortlist: {key in view(root)}"); tmp.cleanup()
    tmp, root, _ = H.make_root()
    approve(root, {key: "approve"}, 1); apply(root, 2, net()); n = net(skip=(key,)); s = apply(root, 3, n)
    print(f"  B. posting gone (404) after adding: state {s['states'][key]}; requests {len(n.calls)}; still on the shortlist: {key in view(root)}"); tmp.cleanup()
    tmp, root, _ = H.make_root()
    approve(root, {key: "approve"}, 1); apply(root, 2, net()); AP.revoke("prop-r", 1, H.APPROVER, "SYNTHETIC", root, now=H.at(3))
    before = key in view(root); n = net(); s = apply(root, 3.5, n)
    print(f"  C. revocation: on the shortlist right after revoke(): {before}; after the next apply(): {key in view(root)} "
          f"(version {s['shortlist_version']}, requests {len(n.calls)})"); tmp.cleanup()
    hits = [p.name for p in JS5.glob("*.py") if "supersed" in p.read_text(encoding="utf-8").lower()]
    print(f"  D. 'supersede' in any top-level .py file: {hits or 'none'}")


def probe3_independent_serializer():
    print("PROBE 3 (F7): the fingerprints recomputed with a hand-written canonical serializer (no json.dumps)")
    esc = {'"': '\\"', "\\": "\\\\", "\n": "\\n", "\r": "\\r", "\t": "\\t", "\b": "\\b", "\f": "\\f"}

    def s(x):
        return '"' + "".join(esc.get(c, f"\\u{ord(c):04x}" if ord(c) < 0x20 else c) for c in x) + '"'

    def ser(v):
        if v is None:
            return "null"
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, int):
            return str(v)
        if isinstance(v, str):
            return s(v)
        if isinstance(v, list):
            return "[" + ",".join(ser(x) for x in v) + "]"
        if isinstance(v, dict):
            return "{" + ",".join(s(k) + ":" + ser(v[k]) for k in sorted(v)) + "}"
        raise TypeError(f"not handled: {type(v)}")
    for f, want in ((PROP, "f39a3a95d419c9ec9d6bc44db3f1275242d6cd8640e738c1faf7f48af6650736"),
                    (JS5 / "demo/controlled-failure/mutated/proposals/prop-js5-live-2026-12-12.json",
                     "7028a424a17f695a15cd0a3d8386acf8d2177e8d38d88365146785bc884bcbb2")):
        got = hashlib.sha256(ser(json.loads(f.read_text(encoding="utf-8"))).encode("utf-8")).hexdigest()
        print(f"  {f.relative_to(JS5)}: {got[:16]}…  equals the recorded fingerprint: {got == want}")


def probe4_personal_data():
    print("PROBE 4 (F14): email addresses and phone-like numbers in the JS5 live listings")
    email = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
    phone = re.compile(r"(?<!\d)(?:\+?1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)")
    p = json.loads(PROP.read_text(encoding="utf-8"))
    for b, src in p["sources"].items():
        t = (JS5 / src["raw_file"]).read_text(encoding="utf-8")
        print(f"  {b}: {len(json.loads(t)['jobs'])} postings; distinct email addresses {len(set(email.findall(t)))}; "
              f"phone-like numbers {len(set(phone.findall(t)))}")
    print("  not checked: personal names inside free text")


if __name__ == "__main__":
    for probe in (probe1_authorization_paraphrases, probe2_shortlist_after_approval, probe3_independent_serializer, probe4_personal_data):
        probe()
        print()
