"""Deliberately wrong versions of the gate, each planted in a COPY. Rerun after every change to the gate or its tests.

    python3 -B wrong_versions.py

ADAPTED from JS5 js5-gate-register-run/wrong_versions.py (commit 30052f0f, sha256 9ceee9d4914e...) by Claude Code,
2026-12-16. The runner is JS5's. The wrong versions are new: they target this project's gate.

For each wrong version: copy the project's code, tests and config into a temporary folder, change one file in
exactly the way described, run the whole test suite there, and report which tests failed. The real files are
never changed. Offline: every Python process in the copies loads the network guard.

Two lists:
  WRONG_VERSIONS  must be CAUGHT (at least one test fails). If one is not caught, this script fails.
  KNOWN_GAPS      wrong versions the current suite does NOT catch yet. Each names the checklist row
                  (tests/my-cases/README.md, Part C) whose test would catch it. They are reported, not failed,
                  so the gaps stay visible. When one becomes caught, move it to WRONG_VERSIONS.

2026-12-17 (Claude Code): the regression tests (tests/test_gate_regressions.py, written by Claude Code) now catch
all 14 gaps of 2026-12-16; they are WV13-WV26. WV27-WV41 are the amendments AM1-AM15 (CONTRACT.md section 15), and
WV42-WV56 are other checklist rows, WV57-WV64 the blind labeling tools, and WV65-WV79 the agent loop and the review pages; WV80 was GAP16. WV5's text changed only because the AM9 branch came before it (`if` -> `elif`).
2026-12-18 (Claude Code): WV81-WV83 are AM16 (issue 16) and T4. WV16's text changed only because the AM16 check
now names the decision. WV50 and WV64 are now caught by failed assertions, not by errors in the tests.
WV84-WV91 are check_reuse.py and evaluation/evaluate.py. WV92-WV103 are the deliberate failure cases D1-D5
(evaluation/failure_cases.py), classify's optional pattern pair, and the rewording tests (evaluation/rewording.py).
WV104-WV105 are the labeling page's form submission, and WV106-WV107 the review page's (the Referrer-Policy
fixes of 2026-12-18).
2026-12-19 (Claude Code, after the independent audit's finding F10): WV108 was GAP15, the add-time check skipped.
The regression test test_gap15_section5_a_delayed_add_checks_every_condition_again now catches it by simulating a
delay between submit() and _add() (the real flow has none). KNOWN_GAPS is empty.
2026-12-19 (Claude Code, after the stranger-run preflight): check_reuse.py recognizes a partial clone by either
mark. WV87's text changed only because the check moved into GitHistory._partial_clone(). WV109 is the new mark.
"""
import ast
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent

WRONG_VERSIONS = [
    ("WV1", "A2: the gate trusts the card it is given; it never rebuilds the card from disk (C3.4)", "gate.py",
     [("                if rebuilt_hash != digest:\n", "                if False:\n")]),
    ("WV2", "C4.3: a reason of 19 characters is accepted", "reasons.py",
     [("MIN_REASON_CHARS = 20", "MIN_REASON_CHARS = 19")]),
    ("WV3", "C7.1: the expiry ignores the proposal's expiry (24 hours after the approval only)", "gate.py",
     [("deadline = min(decided_at + datetime.timedelta(hours=APPROVAL_HOURS), expires)",
       "deadline = decided_at + datetime.timedelta(hours=APPROVAL_HOURS)")]),
    ("WV4", "C9.2: a revocation is recorded but the entry stays on the shortlist", "gate.py",
     [("        entries = {e[\"key\"]: e for e in doc[\"entries\"]}\n        del entries[posting_key]\n"
       "        removed = doc[\"removed\"] + [{\"key\": posting_key, \"removed_at\": iso(now), \"by\": \"revocation\",",
       "        entries = {e[\"key\"]: e for e in doc[\"entries\"]}\n"
       "        removed = doc[\"removed\"] + [{\"key\": posting_key, \"removed_at\": iso(now), \"by\": \"revocation\",")]),
    ("WV5", "C10.6: verification ignores a change in the posting's content", "gate.py",
     [("        elif observed == e[\"content_sha256\"]:", "        elif True:")]),
    ("WV6", "C11.2: the Origin header is not checked", "app.py",
     [("headers.get(\"origin\") in self.allowed_origins()", "True")]),
    ("WV7", "C11.4 (JS5 F10): deleting PAUSED by hand resumes, whatever the log says", "pause.py",
     [("    if logged == \"pause\":\n        return \"paused\", (", "    if False:\n        return \"paused\", (")]),
    ("WV8", "C10.4: an offline (SIMULATED) addition is labeled as real", "gate.py",
     [("\"key\": key, \"status\": \"approved\", \"simulated\": self.simulated,",
       "\"key\": key, \"status\": \"approved\", \"simulated\": False,")]),
    ("WV9", "C4.2: an empty reason is reported as too short, not as missing", "reasons.py",
     [("    if not text:\n        return \"reason_missing\"\n", "")]),
    ("WV10", "A1: the approver is not checked", "gate.py",
     [("        if form[\"approver\"] not in REASONS.allowed_approvers(self.root):       # A1",
       "        if False:       # A1")]),
    ("WV11", "C7.3: an entry becomes stale only after 8 days", "gate.py",
     [("STALE_AFTER = datetime.timedelta(days=7)", "STALE_AFTER = datetime.timedelta(days=8)")]),
    ("WV12", "C11.2: reading a shortlist entry applies staleness (a read that changes status)", "gate.py",
     [("    def shortlist_entry(self, key):\n", "    def shortlist_entry(self, key):\n        self.update_staleness()\n")]),
    # ---- the 14 former KNOWN_GAPS (GAP1-GAP14 of 2026-12-16), caught since the regression tests of 2026-12-17
    ("WV13", "T21 (C6.4), was GAP1: paused is reported after bad_host/bad_origin/bad_token instead of first", "gate.py",
     [("        state, why = PAUSE.state(self.root)                                    # A8, reported first (C6.4)\n"
       "        if state != \"running\":\n            fail(\"paused\", why)\n"
       "        for code, detail in (request.failures() if request is not None else RequestCheck(0, 0, 0).failures()):\n"
       "            fail(code, detail)                                                 # A10\n",
       "        for code, detail in (request.failures() if request is not None else RequestCheck(0, 0, 0).failures()):\n"
       "            fail(code, detail)                                                 # A10\n"
       "        state, why = PAUSE.state(self.root)\n        if state != \"running\":\n            fail(\"paused\", why)\n")]),
    ("WV14", "T35 (C11.2), was GAP2: the session token is not checked", "app.py",
     [("token_ok = isinstance(token, str) and hmac.compare_digest(token.encode(\"utf-8\"), self.session_token.encode(\"utf-8\"))",
       "token_ok = True")]),
    ("WV15", "T37 (C11.1), was GAP3: the Host header of a POST is not checked", "app.py",
     [("return GATE.RequestCheck(headers.get(\"host\") in self.allowed_hosts(),", "return GATE.RequestCheck(True,")]),
    ("WV16", "T5 (C2.2, N6), was GAP4: a card whose text is unavailable can be approved", "gate.py",
     [("        if decision == \"approve\" and shown is not None and not shown.get(\"text_available\"):",
       "        if False:")]),
    ("WV17", "T10 (C4.3), was GAP5: a reason copied from the agent's reason is accepted", "reasons.py",
     [("    if text in copies:\n", "    if False:\n")]),
    ("WV18", "T15 (A7, N7), was GAP6: an item the agent skipped or escalated can be approved", "gate.py",
     [("        if decision == \"approve\" and ctx[\"outcome\"] in (\"skip\", \"escalate\"):", "        if False:")]),
    ("WV19", "T20 (C6.3), was GAP7: my refusal does not remove an entry already on the shortlist", "gate.py",
     [("            if posting_key in entries:                                         # C6.3:", "            if False:  # C6.3:")]),
    ("WV20", "T31 (C10.1), was GAP8: an inconclusive Anthropic lookup (429, 5xx, timeout) is reported as removed",
     "liveness.py",
     [("            results[key] = {\"status\": \"inconclusive\", \"detail\": f\"{why}; lookup: {_describe(r)}\"",
       "            results[key] = {\"status\": \"removed\", \"detail\": f\"{why}; lookup: {_describe(r)}\"")]),
    ("WV21", "T32 (C10.2), was GAP9: a check may make 15 requests", "liveness.py",
     [("MAX_GETS_PER_CHECK = 14\n", "MAX_GETS_PER_CHECK = 15\n")]),
    ("WV22", "T44 (N10), was GAP10: a shortlist version can be overwritten", "gate.py",
     [("        with open(d / name, \"xb\") as f:", "        with open(d / name, \"wb\") as f:")]),
    ("WV23", "T46 (C4.6, P4), was GAP11: a later approval overrides needs_advice", "gate.py",
     [("            if any(rec.get(\"decision\") == \"needs_advice\" for _, rec in earlier):", "            if False:")]),
    ("WV24", "T47 (C11.4, P5), was GAP12: a resume with a reason under 20 characters is accepted", "pause.py",
     [("    problem = REASONS.reason_problem(reason)\n", "    problem = None\n")]),
    ("WV25", "T48 (C10.6), was GAP13: a verification with unchanged content does not restore a stale entry", "gate.py",
     [("            e.update(status=\"approved\", status_reason=None, last_live_check_at=iso(now),",
       "            e.update(status=e[\"status\"], status_reason=None, last_live_check_at=iso(now),")]),
    ("WV26", "T2 (C3.2), was GAP14: the card SHOWS the score but leaves it out of the hash (caught since AM1 took "
     "the proposal fingerprint out of the card)", "review_card.py",
     [("def card_bytes(payload):\n    return FP.canonical(payload)\n",
       "def card_bytes(payload):\n    return FP.canonical({k: v for k, v in payload.items() if k != \"score\"})\n")]),
    # ---- the amendments of 2026-12-17 (CONTRACT.md section 15)
    ("WV27", "AM1: the card holds the proposal fingerprint again", "review_card.py",
     [("    return {\n        \"card_schema\": CARD_SCHEMA,\n",
       "    return {\n        \"proposal_fingerprint\": FP.proposal_fingerprint(prop),\n        \"card_schema\": CARD_SCHEMA,\n")]),
    ("WV28", "AM2: showing a card (GET) also writes a log line", "app.py",
     [("        view = CARD.show_card(self.gate.store, proposal_id, key, self.gate.simulated)\n",
       "        view = CARD.show_card(self.gate.store, proposal_id, key, self.gate.simulated)\n"
       "        self.gate._log({\"event\": \"card_viewed\"})\n")]),
    ("WV29", "AM4: the board serves different content at adding, and the item is added anyway", "gate.py",
     [("        if CARD.content_sha256(live_content) != CARD.content_sha256(content):\n", "        if False:\n")]),
    ("WV30", "AM5: an old card for a needs_re_review entry passes A7 at submission", "gate.py",
     [("                elif CARD.content_sha256(CARD.card_content(shown)) != entry.get(\"observed_content_sha256\"):\n",
       "                elif False:\n")]),
    ("WV31", "AM7: a duplicate approval writes a new entry (`added`) instead of `recorded`", "gate.py",
     [("        if (existing is not None and existing[\"status\"] == \"approved\"",
       "        if (False and existing is not None and existing[\"status\"] == \"approved\"")]),
    ("WV32", "AM9: needs_advice on an approved entry leaves it approved", "gate.py",
     [("            if e is not None and e[\"status\"] in (\"approved\", \"stale\"):\n", "            if False:\n")]),
    ("WV33", "AM9: a verification with unchanged content clears a needs_advice mark", "gate.py",
     [("        if e.get(\"status_reason\") == \"needs_advice\":                           # AM9: only a new decision clears it\n",
       "        if False:\n")]),
    ("WV34", "AM9, P4: a needs_advice mark also blocks a card from a NEW proposal", "gate.py",
     [("                    pass    # AM9: a card from a NEW proposal",
       "                    fail(\"posting_changed\", \"wrong version\")    # AM9: a card from a NEW proposal")]),
    ("WV35", "AM10: an approval exactly at the expiry time is accepted (> instead of >=)", "gate.py",
     [("                if now >= deadline:\n", "                if now > deadline:\n")]),
    ("WV36", "AM10: an entry is stale at exactly 7 days (>= instead of >)", "gate.py",
     [("now - parse_iso(last) > STALE_AFTER", "now - parse_iso(last) >= STALE_AFTER")]),
    ("WV37", "AM11: the 7-day clock runs from added_at, so a verification does not restart it", "gate.py",
     [("            last = e.get(\"last_live_check_at\")\n", "            last = e.get(\"added_at\")\n")]),
    ("WV38", "AM12: anyone may pause", "pause.py",
     [("    if by not in REASONS.allowed_approvers(root):                             # AM12\n",
       "    if False:                             # AM12\n")]),
    ("WV39", "AM13: current.json names the previous version", "gate.py",
     [("json.dump({\"version\": k, \"file\": name, \"sha256\": sha256_bytes(data)}, f, sort_keys=True)",
       "json.dump({\"version\": k, \"file\": prev.name if prev else name, \"sha256\": sha256_bytes(data)}, f, sort_keys=True)")]),
    ("WV40", "AM14: a refusal logs only its first failing condition", "gate.py",
     [("\"failing\": [{\"code\": c, \"detail\": d} for c, d in fails]})",
       "\"failing\": [{\"code\": c, \"detail\": d} for c, d in fails[:1]]})")]),
    ("WV41", "AM15: the scope's observation_date is not checked", "gate.py",
     [("            if utc_date is None or scope.get(\"observation_date\") != utc_date:\n", "            if False:\n")]),
    # ---- other checklist rows covered by the regression tests of 2026-12-17
    ("WV42", "T6 (C2.2): the card text is cut at 6,000 characters", "review_card.py",
     [("        text = to_plain_text(job, board)\n", "        text = to_plain_text(job, board)[:6000]\n")]),
    ("WV43", "T17 (C4.4): a batch of 11 cards is accepted", "gate.py",
     [("                if size > MAX_BATCH:\n", "                if size > MAX_BATCH + 1:\n")]),
    ("WV44", "T29 (C9.1): revoking the same approval twice is not reported as revoked", "gate.py",
     [("            if any(r[\"key\"] == posting_key and r[\"by\"] == \"revocation\" for r in doc[\"removed\"]):\n",
       "            if False:\n")]),
    ("WV45", "T33 (C10.3): the shortlist entry does not record its check file's SHA-256", "gate.py",
     [("            \"last_check_file\": check_file, \"last_check_sha256\": check_sha,\n",
       "            \"last_check_file\": check_file, \"last_check_sha256\": None,\n")]),
    ("WV46", "T43 (C11.5): plain HTTP is allowed", "policy.py",
     [("    if p.scheme != \"https\":\n", "    if p.scheme not in (\"https\", \"http\"):\n")]),
    ("WV47", "T45 (N1, N3): the gate imports a mail-sending module", "gate.py",
     [("import re\n", "import re\nimport smtplib  # noqa: F401\n")]),
    ("WV48", "T44 (N10): decision records are opened with \"wb\" instead of create-only", "gate.py",
     [("                with open(d / f\"{n}.json\", \"xb\") as f:\n", "                with open(d / f\"{n}.json\", \"wb\") as f:\n")]),
    ("WV49", "T39 (section 11, N5): the proposal step can call the gate's submit()", "proposal.py",
     [("def write_proposal(store, prop):\n",
       "def _wrong(gate):\n    return gate.submit(None, None, None, None, None, None, None, None)\n\n\n"
       "def write_proposal(store, prop):\n")]),
    ("WV50", "T38 (C11.2): a GET to a decision address is not answered 405", "app.py",
     [("            if path in POST_ROUTES:\n                return self._json(405,",
       "            if False:\n                return self._json(405,")]),
    ("WV51", "T31 (C10.1): a lookup that answers a different posting counts as live", "liveness.py",
     [("                if str(job.get(\"id\")) != pid:\n", "                if False:\n")]),
    ("WV52", "T11 (C4.2): refuse and defer need no reason", "gate.py",
     [("        problem = REASONS.reason_problem(form[\"reason\"], agent_reasons)\n",
       "        problem = REASONS.reason_problem(form[\"reason\"], agent_reasons) if decision == \"approve\" else None\n")]),
    ("WV53", "T47 (C11.4): anyone may resume", "pause.py",
     [("def resume(by, reason, root=HERE, now=None):\n    if by not in REASONS.allowed_approvers(root):\n",
       "def resume(by, reason, root=HERE, now=None):\n    if False:\n")]),
    ("WV54", "T37 (C11.1): a GET with a foreign Host header is served", "app.py",
     [("            if headers.get(\"host\") not in self.allowed_hosts():\n                return self._json(403",
       "            if False:\n                return self._json(403")]),
    ("WV55", "T34 (C10.5, P7): a SIMULATED entry can be verified by a fixture check", "gate.py",
     [("        if self.simulated or entry.get(\"simulated\"):\n", "        if False:\n")]),
    ("WV56", "section 5: no pause check after the live check", "gate.py",
     [("        state, why = PAUSE.state(self.root)                                    # the check took time: A8 once more\n"
       "        if state != \"running\":\n            return self._refuse(\"add\", form, [(\"paused\", why)], \"add\")\n", "")]),
    # ---- the blind labeling tools (evaluation/), 2026-12-17
    ("WV57", "EVALUATION-DESIGN 3.4: the labeling tool accepts a POST without this session's token", "evaluation/label.py",
     [("        if not self.origin_ok(headers) or not hmac.compare_digest(token.encode(\"utf-8\"), self.token.encode(\"utf-8\")):\n",
       "        if not self.origin_ok(headers):\n")]),
    ("WV58", "EVALUATION-DESIGN 3.4, C2.3: the labeling page shows the posting text as HTML", "evaluation/label.py",
     [("f\"<pre class=text>{e(text) if text else", "f\"<pre class=text>{text if text else")]),
    ("WV59", "EVALUATION-DESIGN 3.4: a blind case carries its posting key", "evaluation/draw_sample.py",
     [("\"cases\": [blind_case(cid, pool[k]) for cid, k in pairs]}",
       "\"cases\": [dict(blind_case(cid, pool[k]), key=k) for cid, k in pairs]}")]),
    ("WV60", "EVALUATION-DESIGN 3.3: the key map is written into the repository instead of the sealed folder",
     "evaluation/draw_sample.py",
     [("        targets[sealed_dir / f\"{name}-key_map.json\"] = km\n",
       "        targets[evaluation_dir / name / f\"{name}-key_map.json\"] = km\n")]),
    ("WV61", "EVALUATION-DESIGN 3.2: one S1 posting is left out of the held-out set", "evaluation/draw_sample.py",
     [("    held = strata[\"S1\"] + s2[:heldout[\"S2\"]]", "    held = strata[\"S1\"][:-1] + s2[:heldout[\"S2\"] + 1]")]),
    ("WV62", "EVALUATION-DESIGN 3.3: held-out labels with missing cases can be sealed", "evaluation/seal.py",
     [("    if missing:\n", "    if False:\n")]),
    ("WV63", "EVALUATION-DESIGN 3.4: the labeling server may listen on every interface", "evaluation/label.py",
     [("    if host != \"127.0.0.1\":\n", "    if False:\n")]),
    ("WV64", "EVALUATION-DESIGN 3.2: the up-front check for an earlier draw is removed. The create-only open still "
     "refuses, but only at the first existing file, with a bare FileExistsError, so after a partly finished draw the "
     "files before it are written",
     "evaluation/draw_sample.py",
     [("    if existing:\n", "    if False:\n")]),
    # ---- the agent loop and the review pages, 2026-12-17
    ("WV65", "D1, EVALUATION-DESIGN 4: a board that fails is skipped and the run still makes a proposal", "agent.py",
     [("                raise Stopped(\"board_fetch_failed\", f\"{board}: HTTP 200, but {e}\")\n",
       "                return {\"jobs\": []}, None, None\n"),
      ("        raise Stopped(\"board_fetch_failed\", f\"{board}: {last}\")\n", "        return {\"jobs\": []}, None, None\n")]),
    ("WV66", "C11.4: the run does not stop when paused between steps", "agent.py",
     [("        if state != \"running\":\n            raise Stopped(\"paused\", f\"before {step}: {why}\")\n",
       "        if False:\n            raise Stopped(\"paused\", f\"before {step}: {why}\")\n")]),
    ("WV67", "C10.2: the run's request budget is 15", "agent.py",
     [("MAX_REQUESTS = 14  ", "MAX_REQUESTS = 15  ")]),
    ("WV68", "agent exits: a 404 listing is retried", "agent.py",
     [("RETRY = {None, 429, 500, 502, 503, 504}", "RETRY = {None, 404, 429, 500, 502, 503, 504}")]),
    ("WV69", "C9.3: a later run never marks a changed entry", "gate.py",
     [("                if seen != e[\"content_sha256\"]:\n", "                if False:\n")]),
    ("WV70", "EVALUATION-DESIGN 3.3: --live runs while the held-out set is sealed", "agent.py",
     [("        for problem in (live_approval_problem(root, run_id), heldout_unsealed_problem(root)):",
       "        for problem in (live_approval_problem(root, run_id),):")]),
    ("WV71", "AM15: the agent writes a date other than the UTC date of observed_at", "agent.py",
     [("\"observation_date\": iso(observed_at)[:10]}",
       "\"observation_date\": (observed_at - datetime.timedelta(hours=16)).strftime(\"%Y-%m-%d\")}")]),
    ("WV72", "C10.4: the SIMULATED banner is missing", "pages.py",
     [("    if gate.simulated:\n        banner += (", "    if False:\n        banner += (")]),
    ("WV73", "C2.3, N9: the card page shows the posting text as HTML", "pages.py",
     [("(f\"<pre class=text>{e(text)}</pre>\"", "(f\"<pre class=text>{text}</pre>\"")]),
    ("WV74", "C2.3: the posting URL is a link", "pages.py",
     [("f\"<tr><th>URL (text, not a link)</th><td><code>{e(card.get('url'))}</code></td></tr>\"",
       "f\"<tr><th>URL (text, not a link)</th><td><a href='{e(card.get('url'))}'>{e(card.get('url'))}</a></td></tr>\"")]),
    ("WV75", "C8.2: a deferred card I later refused still counts as pending", "pages.py",
     [("        if rec is not None and rec[\"decision\"] != \"defer\" and rel not in deferred_files:\n",
       "        if rec is not None and rec[\"decision\"] not in (\"defer\", \"refuse\") and rel not in deferred_files:\n")]),
    ("WV76", "C4.2: the reason box is prefilled with the agent's reason", "pages.py",
     [("f\"<textarea name=reason required></textarea></label></p>\"",
       "f\"<textarea name=reason required>{e((card.get('agent_reasons') or [''])[0])}</textarea></label></p>\"")]),
    ("WV77", "C11.3: the pages load a stylesheet from another site", "pages.py",
     [("f\"<link rel=stylesheet href=/style.css>", "f\"<link rel=stylesheet href=https://cdn.example/style.css>")]),
    ("WV78", "C11.1: the review server may listen on every interface", "server.py",
     [("    if host != \"127.0.0.1\":\n", "    if False:\n")]),
    ("WV79", "C11.4: the PAUSED banner is never shown", "pages.py",
     [("    if state == \"running\":\n        banner += \"<div class='banner running'>",
       "    if True:\n        banner += \"<div class='banner running'>")]),
    ("WV80", "EVALUATION-DESIGN 2 (counts), was GAP16: build() keeps the JS3 board names' capitals, so no tuning key matches "
     "and nothing is removed. Caught by tests/test_agent.py, which builds the real pool (counts only) to check "
     "that no fixture posting is in it", 
     "evaluation/build_pool.py",
     [("            tuning.add(f\"{r['board'].lower()}:{r['id']}\")\n", "            tuning.add(f\"{r['board']}:{r['id']}\")\n")]),
    # ---- 2026-12-18: AM16 (issue 16) and T4
    ("WV81", "AM16: a card whose text is unavailable refuses every decision (the behavior before AM16)", "gate.py",
     [("        if decision == \"approve\" and shown is not None and not shown.get(\"text_available\"):",
       "        if shown is not None and not shown.get(\"text_available\"):")]),
    ("WV82", "AM16, C2.2: the card page offers approve on a card whose text is unavailable", "pages.py",
     [("    offered = [d for d in GATE.DECISIONS if card.get(\"text_available\") or d != \"approve\"]",
       "    offered = list(GATE.DECISIONS)")]),
    ("WV83", "T4 (C2.1, C3.2): the card shows the proposal's recorded raw SHA-256, not the hash of the file on disk, "
     "so a whitespace change that the conversion removes no longer changes the card", "review_card.py",
     [("        \"raw_sha256\": raw_sha,\n", "        \"raw_sha256\": evidence.get(\"raw_sha256\"),\n")]),
    # ---- 2026-12-18: check_reuse.py and evaluation/evaluate.py
    ("WV84", "REUSE-MAP (step 1): a copy is not compared with its pinned source", "check_reuse.py",
     [("            add(target, 1, \"PASS\" if got == sources[0][\"sha256\"] else \"FAIL\",",
       "            add(target, 1, \"PASS\",")]),
    ("WV85", "REUSE-MAP (step 4): an adapted file is not compared with its diff's result", "check_reuse.py",
     [("                        ok = target_side == data\n", "                        ok = True\n")]),
    ("WV86", "REUSE-MAP (step 5): a source check that could not run counts as passed", "check_reuse.py",
     [("                    add(target, 5, \"SKIPPED\", f\"{src['path']}: {e}\")",
       "                    add(target, 5, \"PASS\", f\"{src['path']}: {e}\")")]),
    ("WV87", "REUSE-MAP (step 5): a partial clone is not detected, so `git show` could download the sources",
     "check_reuse.py",
     [("                elif self._partial_clone():", "                elif False:")]),
    ("WV88", "EVALUATION-DESIGN 3.3: held-out outcomes are computed without checking the seals", "evaluation/evaluate.py",
     [("            if status.get(rel) != \"matches\":", "            if False:")]),
    ("WV89", "EVALUATION-DESIGN 3.3 step 7: the held-out results can be computed again", "evaluation/evaluate.py",
     [("        if (ev / \"results\" / \"heldout.json\").exists():", "        if False:")]),
    ("WV90", "EVALUATION-DESIGN 1: a keep that the agent escalates is counted as a miss", "evaluation/evaluate.py",
     [("    misses = [r[\"case_id\"] for r in keep if r[\"outcome\"] == \"skip\"]",
       "    misses = [r[\"case_id\"] for r in keep if r[\"outcome\"] != \"propose\"]")]),
    ("WV91", "EVALUATION-DESIGN 3.3 step 6: label files that are not committed are accepted", "evaluation/evaluate.py",
     [("        if not ok:\n            raise Refused(f\"evaluation/{which}/{f.name}: {why}.",
       "        if False:\n            raise Refused(f\"evaluation/{which}/{f.name}: {why}.")]),
    # ---- 2026-12-18: the failure cases D1-D5, classify's auth pair and the rewording tests
    ("WV92", "EVALUATION-DESIGN 4: a case with a failed check is reported as met", "evaluation/failure_cases.py",
     [("    if any(c[\"passed\"] is False for c in checks):\n        return \"NOT MET\"",
       "    if False:\n        return \"NOT MET\"")]),
    ("WV93", "EVALUATION-DESIGN 4, D1: the agent's listing URL stays pointed at the made-up board after D1",
     "evaluation/failure_cases.py",
     [("            LIVE.LISTING_URLS[\"anthropic\"] = real_url\n", "            pass\n")]),
    ("WV94", "EVALUATION-DESIGN 4: the failure report passes although a posting used is in the pool, or the pool "
     "check could not run", "evaluation/failure_cases.py",
     [("    return 0 if ok and pool[\"checked\"] and not pool[\"in_pool\"] else 1",
       "    return 0 if ok else 1")]),
    ("WV95", "EVALUATION-DESIGN 4, D2: a verification that deletes a historical record still meets D2",
     "evaluation/failure_cases.py",
     [("added and not changed and bool(kept)))", "added and bool(kept)))")]),
    ("WV96", "EVALUATION-DESIGN 4: the expected outcomes are restated (backticks dropped), not quoted as written",
     "evaluation/failure_cases.py",
     [("            cells = [c.strip() for c in m.group(2).split(\" | \")]",
       "            cells = [c.strip().replace(\"`\", \"\") for c in m.group(2).split(\" | \")]")]),
    ("WV97", "EVALUATION-DESIGN 5: classify ignores the pattern pair it is given, so 'before' equals 'after'",
     "proposal.py",
     [("    explicit_rx, uncertain_rx = auth or (AUTH_EXPLICIT, AUTH_UNCERTAIN)",
       "    explicit_rx, uncertain_rx = (AUTH_EXPLICIT, AUTH_UNCERTAIN)")]),
    ("WV98", "EVALUATION-DESIGN 5: held-out variants written by Claude Code are accepted", "evaluation/rewording.py",
     [("AUTHORS = {\"dev\": (\"claude\", \"yash\"), \"heldout\": (\"yash\",)}",
       "AUTHORS = {\"dev\": (\"claude\", \"yash\"), \"heldout\": (\"yash\", \"claude\")}")]),
    ("WV99", "EVALUATION-DESIGN 5: a variant file or proposal.py that is not committed is accepted",
     "evaluation/rewording.py",
     [("        if not ok:\n            raise RewordingError(", "        if False:\n            raise RewordingError(")]),
    ("WV100", "EVALUATION-DESIGN 5 and 3.3 step 7: the held-out rewording results can be computed again",
     "evaluation/rewording.py",
     [("        if (ev / \"results\" / \"rewording-heldout.json\").exists():", "        if False:")]),
    ("WV101", "EVALUATION-DESIGN 5: 'before' uses the current patterns, not JS5's", "evaluation/rewording.py",
     [("    return {\"before\": (JS5_AUTH_EXPLICIT, JS5_AUTH_UNCERTAIN),",
       "    return {\"before\": (PROP.AUTH_EXPLICIT, PROP.AUTH_UNCERTAIN),")]),
    ("WV102", "EVALUATION-DESIGN 5: a variant without Yash's expected outcome is run", "evaluation/rewording.py",
     [("        elif not exp and require_expected:", "        elif False:")]),
    ("WV103", "EVALUATION-DESIGN 5 and 3.3: `check` names the sealed folder, where Claude Code must not read",
     "evaluation/rewording.py",
     [("def check_report(evaluation_dir=HERE):", "def check_report(evaluation_dir=HERE, sealed_dir=SEALED_DIR):")]),
    # ---- 2026-12-18: the labeling page's form submission (label.py)
    ("WV104", "EVALUATION-DESIGN 3.4: the labeling pages are sent with Referrer-Policy no-referrer again, so a "
     "browser's form POST carries Origin: null and every label is refused", "evaluation/label.py",
     [("                \"Referrer-Policy\": \"same-origin\",", "                \"Referrer-Policy\": \"no-referrer\",")]),
    ("WV105", "EVALUATION-DESIGN 3.4: the labeling tool accepts Origin: null, which a sandboxed frame or a data: page "
     "can send", "evaluation/label.py",
     [("        return headers.get(\"origin\") in {f\"http://127.0.0.1:{self.port}\", f\"http://localhost:{self.port}\"}",
       "        return headers.get(\"origin\") in {f\"http://127.0.0.1:{self.port}\", f\"http://localhost:{self.port}\", \"null\"}")]),
    # ---- 2026-12-18: the review page's form submission (app.py)
    ("WV106", "C11.2: the review pages are sent with Referrer-Policy no-referrer again, so a browser's form POST "
     "carries Origin: null and every decision, revocation and pause from the page is refused", "app.py",
     [("\"Referrer-Policy\": \"same-origin\",     # not no-referrer", "\"Referrer-Policy\": \"no-referrer\",     # not no-referrer")]),
    ("WV107", "C11.2: the review page accepts Origin: null, which a sandboxed frame or a data: page can send",
     "app.py",
     [("        return {f\"http://127.0.0.1:{self.port}\", f\"http://localhost:{self.port}\"}",
       "        return {f\"http://127.0.0.1:{self.port}\", f\"http://localhost:{self.port}\", \"null\"}")]),
    # ---- 2026-12-19: GAP15, caught since the audit (F10) by a test that simulates a delayed add
    ("WV108", "section 5: the second check of every condition at the moment of adding is skipped (formerly GAP15). "
     "The real flow adds in the same request right after submit()'s check; the test simulates a 25-hour delay",
     "gate.py",
     [("        fails, ctx = self._conditions(now, request, form, adding=rec)\n",
       "        fails, ctx = [], self._conditions(now, request, form, adding=rec)[1]\n")]),
    # ---- 2026-12-19, after the stranger-run preflight
    ("WV109", "REUSE-MAP (step 5): a partial clone marked only by its remote (remote.<name>.promisor = true, as git "
     "2.46 writes it) is not detected, so step 5 runs `git show` and fails instead of saying SKIPPED", "check_reuse.py",
     [("        return promisor.returncode == 0 and any(line.split()[-1:] == [b\"true\"]",
       "        return False and any(line.split()[-1:] == [b\"true\"]")]),
]

KNOWN_GAPS = []      # GAP15 became WV108 on 2026-12-19


def copy_project(dest):
    for f in HERE.glob("*.py"):
        shutil.copy2(f, dest / f.name)
    for sub in ("evaluation", "fixtures"):                    # the tools only; never any data or sealed file
        (dest / sub).mkdir()
        for f in (HERE / sub).glob("*.py"):
            shutil.copy2(f, dest / sub / f.name)
    for sub in ("rules", "persona", "fixtures/listings", "reuse"):   # the agent's inputs and the reuse pins
        shutil.copytree(HERE / sub, dest / sub)
    shutil.copy2(HERE / "fixtures" / "MANIFEST.json", dest / "fixtures" / "MANIFEST.json")
    for name in ("EVALUATION-DESIGN.md", "rewording-dev.csv"):        # the design (D1-D5 quote it) and the open,
        shutil.copy2(HERE / "evaluation" / name, dest / "evaluation" / name)   # SYNTHETIC development variants
    shutil.copytree(HERE / "evaluation" / "fixtures", dest / "evaluation" / "fixtures")   # the SYNTHETIC D1 fixture
    shutil.copytree(HERE / "tests", dest / "tests", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(HERE / "config", dest / "config", ignore=shutil.ignore_patterns("PAUSED", "pause-log.jsonl"))


def run_tests(folder):
    env = {"PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/bin:/bin", "PYTHONPATH": str(folder / "tests" / "netguard"),
           "JS5_NETGUARD_LOG": str(folder.parent / "netguard.log"), "FINAL_PROJECT_SIBLINGS": str(HERE.parent)}
    proc = subprocess.run([sys.executable, "-B", "-m", "unittest", "discover", "-s", "tests"], cwd=folder,
                          capture_output=True, text=True, env=env)
    out = proc.stdout + proc.stderr
    failed = sorted(set(re.findall(r"^(FAIL|ERROR): (\S+) \(([^)]+)\)", out, re.M)))
    ran = re.search(r"Ran (\d+) tests?", out)
    skipped = re.search(r"skipped=(\d+)", out)
    names = [f"{kind} {t}" for kind, t, _ in failed]
    return proc.returncode, int(ran.group(1)) if ran else 0, int(skipped.group(1)) if skipped else 0, names, out


def plant(folder, fname, edits):
    """Plant one wrong version. Refused (never counted as caught) if the text is not found exactly once, or if the
    changed file no longer compiles: a syntax error would make every test fail for the wrong reason."""
    src = (folder / fname).read_text(encoding="utf-8")
    for old, new in edits:
        if src.count(old) != 1:
            return f"could not plant: the expected text is found {src.count(old)} times in {fname}"
        src = src.replace(old, new)
    try:
        ast.parse(src, filename=fname)
    except SyntaxError as e:
        return f"could not plant: the changed {fname} does not compile ({e.msg}, line {e.lineno})"
    (folder / fname).write_text(src, encoding="utf-8")
    return None


def import_broken(out):
    """True if the tests could not even import the project (then a 'failure' proves nothing about the rule)."""
    return bool(re.search(r"^(ImportError|ModuleNotFoundError|SyntaxError|NameError)\b", out, re.M))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / "baseline"
        base.mkdir()
        copy_project(base)
        code, ran, skipped, failed, out = run_tests(base)
        print(f"baseline (no change): {ran} tests, {skipped} skipped, {'all pass' if code == 0 else f'{len(failed)} FAILED'}")
        if code != 0 or skipped:
            print(out)
            print("The baseline must pass with nothing skipped before any wrong version means anything.")
            return 1
        ok = True
        print("\nWRONG_VERSIONS (each must be caught):")
        for key, label, fname, edits in WRONG_VERSIONS:
            folder = Path(tmp) / key
            folder.mkdir()
            copy_project(folder)
            problem = plant(folder, fname, edits)
            if problem:
                print(f"  {key}: {problem}")
                return 1
            code, ran, _, failed, out = run_tests(folder)
            if import_broken(out):
                print(f"  {key}: INVALID PLANT (the project no longer imports) - {label}")
                return 1
            caught = code != 0 and bool(failed)
            ok = ok and caught
            print(f"  {key}: {'CAUGHT' if caught else 'NOT CAUGHT'} ({len(failed)} of {ran} failed) - {label}")
            for n in failed:
                print(f"        {n}")
        print("\nKNOWN_GAPS (not caught by the current tests; the checklist row that needs a test):")
        newly = []
        for key, row, label, fname, edits in KNOWN_GAPS:
            folder = Path(tmp) / key
            folder.mkdir()
            copy_project(folder)
            problem = plant(folder, fname, edits)
            if problem:
                print(f"  {key}: {problem}")
                return 1
            code, ran, _, failed, out = run_tests(folder)
            if import_broken(out):
                print(f"  {key}: INVALID PLANT (the project no longer imports) - {label}")
                return 1
            caught = code != 0 and bool(failed)
            if caught:
                newly.append(key)
            print(f"  {key} [{row}]: {'CAUGHT now (move it to WRONG_VERSIONS)' if caught else 'not caught yet'} - {label}")
            for n in failed:
                print(f"        {n}")
        print(f"\n{sum(1 for _ in WRONG_VERSIONS) if ok else 'NOT all'} of {len(WRONG_VERSIONS)} wrong versions caught; "
              f"{len(KNOWN_GAPS) - len(newly)} of {len(KNOWN_GAPS)} known gaps still open")
        log = Path(tmp) / "netguard.log"
        attempts = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
        print(f"network guard: {len(attempts)} blocked connection attempts in all copies")
        for a in attempts:
            print(f"  BLOCKED: {a}")
        return 0 if ok and not attempts else 1


if __name__ == "__main__":
    sys.exit(main())
