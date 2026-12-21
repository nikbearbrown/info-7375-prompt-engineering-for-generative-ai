"""Deliberate breaks ("mutations"): copy the code, break one rule, run the tests, expect failures.
A mutation that leaves every test passing means a rule is untested. Run: python3 -I scripts/mutations.py"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MUTATIONS = [
    ("M1 release skips fingerprint compare", "source_check/gate.py",
     'if fingerprint(review_view(store, tid, now)) != ev.get("fingerprint"):', "if False:"),
    ("M2 machine ids may decide", "source_check/gate.py", "if reviewer.strip().lower() in MACHINE_IDS:", "if False:"),
    ("M3 approvals never expire", "source_check/gate.py",
     'expired = now >= parse_utc(ev.get("decided_at")) + APPROVAL_TTL', "expired = False"),
    ("M4 no retry on broken output", "source_check/loop.py", "for attempt in (1, 2):", "for attempt in (1,):"),
    ("M5 consume is not atomic", "source_check/store.py",
     "fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)", "fd = os.open(p, os.O_CREAT | os.O_WRONLY)"),
    ("M6 source_quote not checked (coverage step 1)", "source_check/coverage.py",
     "        if i < 0:\n            r.problems.append", "        if False:\n            r.problems.append"),
    ("M7 HOLD-rate fires at exactly half", "source_check/loop.py",
     'window.count(checker.HOLD) > cfg["rate_max_fraction"] * len(window)',
     'window.count(checker.HOLD) >= cfg["rate_max_fraction"] * len(window)'),
    ("M8 customer name shown to reviewer", "source_check/gate.py",
     'VISIBLE_TICKET_FIELDS = ("booking_date", "travel_date", "fare_type", "booking_changed")',
     'VISIBLE_TICKET_FIELDS = ("booking_date", "travel_date", "fare_type", "booking_changed", "customer_name")'),
    ("M9 send() skips authority", "source_check/store.py",
     "        if not ok:\n            raise PermissionError", "        if False:\n            raise PermissionError"),
    ("M10 booking date ignored (today picks version)", "source_check/checker.py",
     "ok, reason, policy = check_claim(claim, policies, booked)", "ok, reason, policy = check_claim(claim, policies, today)"),
    ("M11 no policy-changed-since-booking check", "source_check/checker.py",
     "elif now is not None and now is not policy", "elif False and now is not None and now is not policy"),
    ("M12 coverage step 2 off (uncovered words ignored)", "source_check/coverage.py",
     "            if not any(a <= m.start() and m.end() <= b for a, b in r.spans):",
     "            if False:"),
    ("M13 coverage step 3 timing word not compared", "source_check/coverage.py",
     "    if said and claim[\"relation\"] not in said:", "    if False:"),
    ("M14 freeze ignored at release", "source_check/gate.py",
     "    f = store.frozen()\n    if f:\n        return", "    f = None\n    if f:\n        return"),
    ("M15 first-6 streak rule off", "source_check/loop.py",
     "elif processed == n and all(", "elif False and all("),
    ("M16 restart without the note", "source_check/loop.py",
     "    if missing:\n        raise ValueError", "    if False:\n        raise ValueError"),
    ("M17 negated claim may PASS", "source_check/loop.py",
     "reasons += [f\"negated promise", "reasons += [] and [f\"negated promise"),
    ("M18 dollar cap ignored", "source_check/loop.py",
     "        if cfg[\"max_usd\"] is not None and stats[\"usd\"] >= cfg[\"max_usd\"]:\n            stop = \"dollar cap\"; break",
     "        if False:\n            stop = \"dollar cap\"; break"),
    # --- D14 review fixes (FP-CP32). Where a rule has two layers, the mutation breaks both and says so. ---
    ("M19 claim may carry extra fields (#14 booking-date test)", "source_check/checker.py",
     "extra = set(claim) - CLAIM_FIELDS", "extra = set()"),
    ("M20 decide skips the confirm-code compare (#14 edit test)", "source_check/gate.py",
     "if code != fp[:12]:", "if False:"),
    ("M21 release trusts the decision file: no file-vs-log or fingerprint compare (#14 ticket test)",
     [("source_check/gate.py", "        if changed:\n", "        if False:\n"),
      ("source_check/gate.py", 'if fingerprint(review_view(store, tid, now)) != ev.get("fingerprint"):', "if False:")]),
    ("M22 ticket ids not validated (#1)", "source_check/store.py",
     "return isinstance(x, str) and TICKET_ID_RE.fullmatch(x) is not None", "return isinstance(x, str)"),
    ("M23 decision ids not validated (#1)", "source_check/store.py",
     "return isinstance(x, str) and ID_RE.fullmatch(x) is not None", "return isinstance(x, str)"),
    ("M24 bad-id inbox items not quarantined (#1)", "source_check/loop.py",
     'if not isinstance(item, dict) or not valid_ticket_id(item.get("ticket_id")):', "if not isinstance(item, dict):"),
    ("M25 unit ignored again: 24 days passes as 24 hours (#2)", "source_check/coverage.py",
     "if unit is None or amount * unit not in q_hours:",
     "if unit is None or (amount * unit not in q_hours and amount not in q_nums):"),
    ("M26 anchor not compared (#2)", "source_check/coverage.py", "    elif found and want not in found:", "    elif False:"),
    ("M27 topic not compared (#2)", "source_check/coverage.py", '    elif claim["topic"] not in topics:', "    elif False:"),
    ("M28 several promises in one quote allowed (#2)", "source_check/coverage.py",
     "if len(promise_words) > 1 or len(commitments) > 1:", "if False:"),
    ("M29 extra condition words allowed (#2)", "source_check/coverage.py",
     "    if extra:\n        probs.append", "    if False:\n        probs.append"),
    ("M30 money in a quote allowed (#2)", "source_check/coverage.py",
     "    if money:\n        probs.append", "    if False:\n        probs.append"),
    ("M31 more numbers than one claim allowed (#2)", "source_check/coverage.py",
     "if len(q_nums) > 1 or len(q_hours) > 1:", "if False:"),
    ("M32 curly apostrophes not straightened (#5)", "source_check/coverage.py",
     r"""APOSTROPHES = str.maketrans({"\u2019": "'", "\u2018": "'", "\u02bc": "'"})""",
     "APOSTROPHES = str.maketrans({})"),
    ("M33 un- negation words removed (#5)",
     [("source_check/coverage.py", r"|\bunavailable\b|\bunable\b|", "|"),
      ("source_check/coverage.py", r'r"\bineligible\b",', r'r"\bnot\b",')]),
    ("M34 control characters not held (#6)", "source_check/loop.py",
     "            if hidden:\n", "            if False:\n"),
    ("M35 screen not escaped (#6)", "source_check/gate.py",
     r'    return coverage.shown("\n".join(out))', r'    return "\n".join(out)'),
    ("M36 format characters (Cf) ignored (#6 EXTENSION)",
     [("source_check/coverage.py", 'in ("Cc", "Cf")', 'in ("Cc",)'),
      ("source_check/coverage.py", 'in ("Cc", "Cf")', 'in ("Cc",)')]),
    ("M37 an older decision can still be released (#3)", "source_check/gate.py",
     '    if on_ticket and on_ticket[-1].get("decision_id") != decision_id:', "    if False:"),
    ("M38 a refused release is not void (#3)", "source_check/gate.py",
     '    if any(e.get("event") == "release_refused" and e.get("decision_id") == decision_id for e in log):',
     "    if False:"),
    ("M39 observed policy changes ignored (#3)", "source_check/gate.py",
     '    if ev.get("policies_sha256") is None or seen != {ev.get("policies_sha256")}:', "    if False:"),
    ("M40 release without a decision log event; send() also skips the log (#7)",
     [("source_check/gate.py",
       '        reasons.append("no decision event in the log for this decision, so it was never recorded (D5.5 rule 4)")',
       "        pass"),
      ("source_check/store.py", "ok = (self.is_consumed(did) and dp.exists() and bool(logged)",
       "logged = logged or [json.loads(dp.read_text())] if dp.exists() else logged\n            ok = (self.is_consumed(did) and dp.exists() and bool(logged)")]),
    ("M41 expiry counted from the file, and file-vs-log not compared (#7)",
     [("source_check/gate.py", 'expired = now >= parse_utc(ev.get("decided_at")) + APPROVAL_TTL',
       'expired = now >= parse_utc(d.get("decided_at")) + APPROVAL_TTL'),
      ("source_check/gate.py", "        if changed:\n", "        if False:\n")]),
    ("M42 relation type unchecked, and the catch-all off (#8)",
     [("source_check/loop.py", 'if not isinstance(c["relation"], str) or c["relation"] not in checker.RELATIONS',
       'if c["relation"] not in checker.RELATIONS'),
      ("source_check/loop.py", "    except Exception as e:                                            # D14 #8",
       "    except ZeroDivisionError as e:                                    # D14 #8")]),
    ("M43 unexpected errors not caught (#8)", "source_check/loop.py",
     "    except Exception as e:                                            # D14 #8",
     "    except ZeroDivisionError as e:                                    # D14 #8"),
    ("M44 draftless item goes to Claude, and the catch-all off (#8)",
     [("source_check/loop.py", "        if not draft.strip():", "        if False:"),
      ("source_check/loop.py", "    except Exception as e:                                            # D14 #8",
       "    except ZeroDivisionError as e:                                    # D14 #8")]),
    ("M45 ticket record type unchecked at every layer, and the catch-all off (#8)",
     [("source_check/store.py", "        return t if isinstance(t, dict) else None", "        return t"),
      ("source_check/checker.py", "    ticket = ticket if isinstance(ticket, dict) else None", "    pass"),
      ("source_check/checker.py", 'raw = ticket.get("booking_date") if isinstance(ticket, dict) else None',
       'raw = (ticket or {}).get("booking_date")'),
      ("source_check/loop.py", "    except Exception as e:                                            # D14 #8",
       "    except ZeroDivisionError as e:                                    # D14 #8")]),
    ("M46 policy dates not validated (#9)", "source_check/checker.py",
     '        if not valid_day(p.get("effective")):', "        if False:"),
    ("M47 run ignores policy validation, at start and between answers (#8, #9)",
     [("source_check/loop.py", "    if bad:                                                                  # D14 #9",
       "    if False:"),
      ("source_check/loop.py", "        bad = _policy_problems(store)\n        if bad:",
       "        bad = _policy_problems(store)\n        if False:")]),
    ("M48 edited draft gets a fresh hold time (#10)", "source_check/loop.py",
     '"held_at": _held_since(item, now)', '"held_at": utc(now)'),
    ("M49 sweep ignores the inbox (#10)", "source_check/gate.py",
     '    for path in sorted(store.inbox.glob("*.json")):', "    for path in []:"),
    ("M50 caps write STOPPED again (#12)", "source_check/loop.py",
     "    if stop not in NORMAL_ENDS:", '    if stop not in ("budget", "inbox empty"):'),
    ("M51 unset dollar cap accepted (#12)", "source_check/loop.py",
     '    for k in ("max_usd", "max_minutes"):', '    for k in ("max_minutes",):'),
    ("M52 allowlist may be a string (#13)", "source_check/store.py",
     "if not isinstance(ids, list) or not all(", "if not isinstance(ids, (list, str)) or not all("),
    ("M53 same-second decisions share an id (EXTENSION)", "source_check/gate.py",
     "    while store.decision_path(did).exists() or did in logged_ids:", "    while False:"),
]

COPY = ("source_check", "tests", "data", "fixtures", "config")
FILES = ("sourcecheck.py",)


def run_copy(mutation=None):
    with tempfile.TemporaryDirectory() as tmp:
        for d in COPY:
            shutil.copytree(ROOT / d, Path(tmp) / d)
        for f in FILES:
            shutil.copy(ROOT / f, Path(tmp) / f)
        if mutation:
            edits = mutation[1] if isinstance(mutation[1], list) else [tuple(mutation[1:])]
            for rel, old, new in edits:
                f = Path(tmp) / rel
                src = f.read_text()
                assert old in src, (mutation[0], rel, "pattern not found")
                f.write_text(src.replace(old, new, 1))
        r = subprocess.run([sys.executable, "-I", "-m", "unittest", "discover", "-s", "tests", "-t", "."],
                           cwd=tmp, capture_output=True, text=True)
        return r.returncode, (r.stderr.strip().splitlines() or ["?"])[-1]


code, last = run_copy()
print(f"BASELINE (no mutation): {last}")
if code != 0:
    sys.exit("baseline copy fails, so mutation results would mean nothing")
survivors = 0
for m in MUTATIONS:
    code, last = run_copy(m)
    caught = code != 0
    survivors += not caught
    print(f"{'CAUGHT  ' if caught else 'SURVIVED'} {m[0]}: {last}")
print(f"\n{len(MUTATIONS) - survivors}/{len(MUTATIONS)} mutations caught")
sys.exit(1 if survivors else 0)
