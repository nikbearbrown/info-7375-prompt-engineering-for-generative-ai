from harness import *
import unicodedata
def use_with(**changes):
    f = Flow(); f.review(); f.decide()
    d = gate.read_json(f.folder / "decision.json")
    for k, v in changes.items():
        if k == "outcome0":
            d["outcomes"][0]["outcome"] = v
        else:
            d[k] = v
    f.write_decision(d)
    try:
        r = f.use(); out = r["status"]
    except Exception as e:
        out = f"RAISES {type(e).__name__}"
    q = f.queue_files(); f.close(); return out, q
code = None
results = {}
for v in ["aravind ", " aravind", "aravind\n", "Aravind", "аravind", "aravind​", "ａravind", "aravind́", True, ["aravind"], None]:
    results[f"approver={v!r}"] = use_with(approver=v)
for v in ["approve ", "Approve", "аpprove", "approve​", "ａpprove", True, ["approve"], {"approve": 1}, None, "approve\x00"]:
    results[f"outcome={v!r}"] = use_with(outcome0=v)
f = Flow(); good = f.code(); f.close()
for v in [good.upper(), good + " ", " " + good, good[:7], good + "0", "".join(chr(ord(c) + 0xFEE0) for c in good), [good]]:
    results[f"confirmation={v!r}"] = use_with(confirmation=v)
bad = [k for k, v in results.items() if v[0] != "refused"]
print(f"{len(results)} unicode/whitespace/type variants of approver, outcome, confirmation; not refused: {bad}")

# zero-width reason and escalation target are accepted as non-blank
f = Flow(); f.review()
r = f.decide([outcome(f.postings[0], reason="​"), outcome(f.postings[1], kind="escalate", reason="​", escalated_to="​⁠"),
              outcome(f.postings[2])])
show("zero-width reason and escalated_to recorded", [ (o["outcome"], repr(o["reason"]), repr(o.get("escalated_to"))) for o in r["decision"]["outcomes"]])
show("revoke with a zero-width reason", gate.revoke(f.folder, reason="​", approver="aravind", now=DECIDED + timedelta(minutes=1))["reason"].encode("unicode_escape"))
f.close()

# NFD vs NFC id: same canonical form (Section 2), but the gate looks postings up by the raw key
nfd = posting(1, id=unicodedata.normalize("NFD", "café-1")); nfc = dict(nfd, id=unicodedata.normalize("NFC", nfd["id"]))
show("NFC id fingerprint equals NFD id fingerprint", gate.posting_hash(nfd) == gate.posting_hash(nfc))
f = Flow(postings=[nfd]); f.review(); f.decide([outcome(nfd)])
r = f.use(items=[nfc]); show("use when the board now writes the same id in NFC", (r["status"], r["changes"]))
f.close()

# ':' inside fields: outcome names a different (board, id) split but the same key, and it validates
p = posting(1, board="openai", id="team:42")
f = Flow(postings=[p]); f.review()
r = f.decide([{"system": "ashby", "board": "openai:team", "id": "42", "outcome": "approve", "reason": "x"}])
show("outcome for board 'openai:team' id '42' accepted for posting board 'openai' id 'team:42'", r["decision"]["outcomes"][0]["board"])
u = f.use(); show("and used", (u["status"], f.queue_files())); f.close()
