"""Plant each wrong version from CONTRACT.md in a copy of the code and check that the tests fail.

A suite that still passes when the code is broken proves nothing. Each mutant below swaps one piece
of code for a plausible mistake. The first entries are the contract's "Wrong versions" (W1 to W4);
the ones marked "extra" are further mistakes the tests also have to catch. The entries marked "JS3" are
FILTER.md v1.0's wrong versions (Section 4, W1 to W7) and further mistakes in the JS3 filter; the entries marked
"MCP" are mistakes in the JS3 MCP server (job_agent/mcp_server.py); the entries marked "JS5" are APPROVAL.md
v1.0's wrong versions (Section 8, W1 to W12) and further mistakes in the approval gate. The copy lives in a temporary folder, so the
repo itself is never touched. A mutant is "caught" when a test fails.

Usage (from the repo root):  python3 tools/mutants.py   (add --baseline-only to check just the unbroken copy, or
--only=TEXT to plant only the mistakes whose label holds TEXT, such as --only="JS5 1.3"; --only may be given twice)
Exit 0 when every mutant is caught, 1 when one survives, 2 when the unbroken copy fails or a
mutant's target text is not found exactly once.

The approach (exact text swaps on a copy, one at a time) follows Klaxon's scripts/mutation_check.py.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# The old hand-kept copy list, no longer used here. Kept only because tools/personal_mutants.py (P1) still reads
# these two names to copy its smaller set; copy_tracked() below is what this tool uses.
COPIED = ("job_agent", "tests", "persona", "runs", "labels", "tools", "prompts", "experiment", "js3/mcp")
COPIED_FILES = ("GATE.md", "boards.json", "FILTER.md")


def tracked_files() -> list:
    """Every file git tracks, as paths relative to the repo.

    The tests read committed files from all over the repo (saved answers in runs/, labels/, js3/ kits, PLAN.md,
    GATE.md, FILTER.md ...). A hand-kept list of folders fell behind once: JS4's tests needed js3/filter-run/ and
    PLAN.md, which the old list left out, so the unbroken copy failed. Copying what git tracks keeps the copy
    equal to a fresh clone, and an untracked file a test depends on fails here as it would in a clone.
    """
    out = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, capture_output=True, check=True).stdout
    return [name for name in out.decode("utf-8").split("\0") if name]


def copy_tracked(work: Path) -> int:
    names = tracked_files()
    for name in names:
        target = work / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(REPO / name, target)
    return len(names)

# (label, file, old text, new text)
MUTANTS = [
    ("W1 saves seen ids too early", "job_agent/watch.py",
     "    found = state_mod.diff(previous, jobs)\n",
     "    state_mod.save(state_path, state_mod.next_state(previous, jobs, record))\n"
     "    found = state_mod.diff(state_mod.load(state_path), jobs)\n"),
    ("W2 any 'sponsor' blocks", "job_agent/rule.py",
     'SPONSORSHIP_PHRASES = ("unable to sponsor",', 'SPONSORSHIP_PHRASES = ("sponsor", "unable to sponsor",'),
    ("W3 look-alike host passes (substring)", "job_agent/allowlist.py",
     "    if host not in ALLOWED_HOSTS:", "    if not any(allowed in host for allowed in ALLOWED_HOSTS):"),
    ("W3 look-alike host passes (prefix)", "job_agent/allowlist.py",
     "    if host not in ALLOWED_HOSTS:", "    if not any(host.startswith(allowed) for allowed in ALLOWED_HOSTS):"),
    ("W3 look-alike host passes (suffix)", "job_agent/allowlist.py",
     "    if host not in ALLOWED_HOSTS:", "    if not any(host.endswith(allowed) for allowed in ALLOWED_HOSTS):"),
    ("W4 citation-free answer passes (empty list)", "job_agent/claude_judge.py",
     "        if not isinstance(fields, list) or not fields:", "        if not isinstance(fields, list):"),
    ("W4 citation-free answer passes (field never sent)", "job_agent/claude_judge.py",
     "        unknown = [f for f in fields if not isinstance(f, str) or f not in allowed[key]]",
     "        unknown = [f for f in fields if not isinstance(f, str)]"),
    ("extra: an invented quote passes", "job_agent/claude_judge.py",
     "            if not isinstance(quote, str) or not quote.strip() or not any(_plain(quote) in t for t in texts):",
     "            if not isinstance(quote, str):"),
    ("extra: an extra key passes", "job_agent/claude_judge.py",
     "    if keys != set(ANSWER_KEYS):", "    if not set(ANSWER_KEYS) <= keys:"),
    ("extra: a CLI that loaded tools is trusted", "job_agent/claude_judge.py",
     "    if tools:\n        return", "    if False:\n        return"),
    ("extra: an API-key login is trusted", "job_agent/claude_judge.py",
     '    if init.get("apiKeySource") != SEAT:', "    if False:"),
    ("extra: a reply of several turns is trusted", "job_agent/claude_judge.py",
     '    if result.get("num_turns") != 1:', "    if False:"),
    ("extra: at signs reach the CLI as typed", "job_agent/claude_judge.py",
     '    return kept.replace("@", FULLWIDTH_AT)', "    return kept"),
    ("extra: the API key is passed on to the CLI", "job_agent/claude_judge.py",
     'PASSED_ON = ("HOME",', 'PASSED_ON = ("ANTHROPIC_API_KEY", "HOME",'),
    ("extra: the sentence limit is not checked", "job_agent/claude_judge.py",
     "    elif sentence_count(justification) > MAX_SENTENCES:", "    elif False:"),
    ("extra: a key may appear twice", "job_agent/claude_judge.py",
     "answer = json.loads(text, object_pairs_hook=_each_key_once)", "answer = json.loads(text)"),
    ("extra: an installed plugin is trusted", "job_agent/claude_judge.py",
     "    if unknown:\n        return f\"Claude Code loaded {len(unknown)} plugin(s)",
     "    if False:\n        return f\"Claude Code loaded {len(unknown)} plugin(s)"),
    ("extra: the input-token count is not checked", "job_agent/claude_judge.py",
     "    if tokens > chars_sent / 4 + OVERHEAD_TOKENS:", "    if False:"),
    ("extra: the state is saved before the screen is printed", "job_agent/watch.py",
     "    say(line)  # before the state is saved, so that a screen that fails cannot leave a saved state behind an error\n",
     "    state_mod.save(state_path, state_mod.next_state(previous, jobs, record))\n    say(line)\n"),
    ("extra: the rule reads a singular 'year'", "job_agent/rule.py",
     "\\s*years(?![a-z])\"", "\\s*years?(?![a-z])\""),
    ("extra: a replay records its path as given", "job_agent/watch.py",
     "f\"replay of a saved response ({_shown_path(replay)}), not a live run\"",
     "f\"replay of a saved response ({Path(replay)}), not a live run\""),
    ("extra: redirects are followed", "job_agent/fetch.py",
     "urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirects())",
     "urllib.request.build_opener(urllib.request.ProxyHandler({}))"),
    ("extra: proxy settings from the environment are used", "job_agent/fetch.py",
     "urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirects())",
     "urllib.request.build_opener(NoRedirects())"),
    ("extra: a non-200 answer is used", "job_agent/board.py",
     "    if status != 200:", "    if False:"),
    ("extra: the baseline reports every posting as new", "job_agent/state.py",
     "        return Diff(baseline=True)", "        return Diff(baseline=True, new=list(jobs))"),
    ("extra: ids are forgotten when a posting disappears", "job_agent/state.py",
     '    seen = set(previous["seen_ids"]) if previous else set()\n    order, listed = [], set()',
     "    seen = set()\n    order, listed = [], set()"),
    ("extra: a saved run folder is reused", "job_agent/evidence.py",
     "path.mkdir(parents=True, exist_ok=False)", "path.mkdir(parents=True, exist_ok=True)"),
    ("extra: a resume not marked fictional passes", "job_agent/resume.py",
     '    if data.get("fictional") is not True:', '    if data.get("fictional") is False:'),
    ("extra: any email mentioning example.com passes", "job_agent/resume.py",
     'not re.fullmatch(r"[^@\\s]+@example\\.com", email)', 'not re.search(r"@example\\.com", email)'),
    ("extra: Claude gets the contact fields", "job_agent/resume.py",
     "if key not in CONTACT_FIELDS}", 'if key != "name"}'),
    ("extra: the rule takes the largest number of years", "job_agent/rule.py",
     "    n, quote = min(found, key=lambda pair: pair[0])", "    n, quote = max(found, key=lambda pair: pair[0])"),
    ("extra: a posting that states no years fails", "job_agent/rule.py",
     "    if not found:\n        return _cite(True,", "    if not found:\n        return _cite(False,"),
    ("extra: v0.2 still reads years only in 'experience' sentences", "job_agent/rule.py",
     '        if contract == "0.1" and "experience" not in sentence.lower():\n',
     '        if "experience" not in sentence.lower():\n'),
    ("extra: 'N years ago' is read as a requirement", "job_agent/rule.py",
     "            if contract != \"0.1\" and (_NOT_A_REQUIREMENT_AFTER.match(sentence[match.end():]) or\n",
     "            if contract != \"0.1\" and (False or\n"),
    ("extra: 'the next N years' is read as a requirement", "job_agent/rule.py",
     "                                      _NOT_A_REQUIREMENT_BEFORE.search(sentence[:match.start()])):\n",
     "                                      False):\n"),
    ("extra: team names after the comma trip the role check", "job_agent/rule.py",
     "    part = role_part(title)", "    part = title"),
    ("extra: level words match inside longer words", "job_agent/rule.py",
     "    found = [w for w in LEVEL_WORDS if _has_word(title, w)]",
     "    found = [w for w in LEVEL_WORDS if w.lower() in title.lower()]"),
    ("extra: a listed city counts outside the United States", "job_agent/rule.py",
     '        if country.lower() == "united states" and city.lower() in cities:', "        if city.lower() in cities:"),
    ("extra: the export-control 'may need' sentence blocks", "job_agent/rule.py",
     'US_PERSON_PHRASES = ("U.S. person",', 'US_PERSON_PHRASES = ("export control", "U.S. person",'),
    ("extra: U.S.-person phrases are skipped", "job_agent/rule.py",
     '    if auth["us_person"] is False:', "    if False:"),

    # Layer 2: GATE.md's wrong versions 1, 2 and 4 (3, the path tricks, come with the boundary tests).
    ("G1a a 404 board read as zero postings", "job_agent/providers.py",
     '    if status != 200:\n        raise Unverified(f"the board answered HTTP {status}, not 200")\n',
     '    if status == 404:\n        return []\n    if status != 200:\n'
     '        raise Unverified(f"the board answered HTTP {status}, not 200")\n'),
    ("G1b an empty jobs list read as zero postings", "job_agent/providers.py",
     '    if not jobs:\n        raise Unverified("the board\'s jobs list is empty")\n', ""),
    ("G1c a run with an unverified board reported finished", "job_agent/loop.py",
     '    if any(b.status == "unverified" for b in boards):\n        return gate.INCOMPLETE\n', ""),
    ("G2 a failed board's postings counted as gone", "job_agent/loop.py",
     '        if board.status == "read":\n            board.diff = board_state.diff(board.previous, board.postings)\n',
     '        if board.status in ("read", "unverified"):\n'
     '            board.diff = board_state.diff(board.previous, board.postings or [])\n'),
    ("G4a a retry not counted against the request budget", "job_agent/loop.py",
     '        self.used += 1\n        self.sent[("GET", url)] = times + 1\n',
     '        self.used += 0 if retry else 1\n        self.sent[("GET", url)] = times + 1\n'),
    ("G4b the request budget checked after sending", "job_agent/loop.py",
     '        if self.used >= self.limit:\n'
     '            raise BudgetStop("requests", f"the request budget of {self.limit} was used up")\n'
     '        self.used += 1\n        self.sent[("GET", url)] = times + 1\n        announce(self.used)\n'
     '        return get(url, gate.REQUEST_TIMEOUT)\n',
     '        self.used += 1\n        self.sent[("GET", url)] = times + 1\n        announce(self.used)\n'
     '        answer = get(url, gate.REQUEST_TIMEOUT)\n        if self.used > self.limit:\n'
     '            raise BudgetStop("requests", f"the request budget of {self.limit} was used up")\n'
     '        return answer\n'),
    ("G4c a command-line flag raises a budget", "job_agent/gate.py",
     "            if value > limit:\n", "            if False:\n"),
    ("extra: a 404 is retried", "job_agent/loop.py",
     "        except Unverified as exc:\n",
     "        except Unverified as exc:\n            if not retry:\n"
     "                _wait_for_retry(board, trace, budgets, elapsed, ledger, sleep, str(exc))\n"
     "                continue\n"),
    ("extra: the repeat rule is not enforced", "job_agent/loop.py",
     "        if times and not (retry and times == 1):\n", "        if False:\n"),
    ("extra: an unverified board's state is written", "job_agent/loop.py",
     '        if board.status != "read":\n            trace.add("state_write"',
     '        if board.status == "not visited":\n            trace.add("state_write"'),
    ("extra: a Lever posting's requirements in lists are not read", "job_agent/providers.py",
     '            parts += [item.get("text"), html_text(item.get("content") or "")]\n', '            pass\n'),
    ("G3a the write check compares path strings (runs-evil passes)", "job_agent/policy.py",
     "    try:\n        PurePath(target).relative_to(root)\n        return True\n    except ValueError:\n        return False\n",
     "    return str(target).startswith(str(root))\n"),
    ("G3b the write check does not refuse '..' first", "job_agent/policy.py",
     "        if \"..\" in target.parts:\n            raise Refused(f\"refused: {kind} {path}: a path with '..' is never followed\")\n",
     ""),
    ("G3c the write check follows a symlink", "job_agent/policy.py",
     "                _refuse_symlinks(target, root, kind, path)\n", ""),
    ("extra: a look-alike host passes the policy (prefix)", "job_agent/policy.py",
     "    if host not in HOSTS:\n", "    if not any(host.startswith(h) for h in HOSTS):\n"),
    ("extra: a look-alike host passes the policy (substring)", "job_agent/policy.py",
     "    if host not in HOSTS:\n", "    if not any(h in host for h in HOSTS):\n"),
    ("extra: a user name before @ passes the policy", "job_agent/policy.py",
     "    if parts.username is not None or parts.password is not None:\n", "    if False:\n"),
    ("extra: any path on an allowed host passes", "job_agent/policy.py",
     "    if not path.fullmatch(parts.path) or parts.query != query or parts.fragment:\n", "    if False:\n"),
    ("extra: a method other than GET passes", "job_agent/policy.py",
     "    if method not in METHODS:\n", "    if False:\n"),
    ("extra: deleting a board's state needs no approval", "job_agent/policy.py",
     "        if not approval:\n            raise NeedsApproval(f\"refused: deleting", "        if False:\n            raise NeedsApproval(f\"refused: deleting"),
    ("extra: a redirect is followed as a transient failure", "job_agent/loop.py",
     "            return _unverified(board, trace, str(exc))\n        saved = _save_answer(",
     "            if not retry:\n                continue\n"
     "            return _unverified(board, trace, str(exc))\n        saved = _save_answer("),
    # JS3: FILTER.md v1.0, Section 4's wrong versions W1 to W7, then extra mistakes in the filter (2026-11-21).
    ("JS3 W1 role phrases match inside longer words", "job_agent/filter.py",
     '    included = next((p for p in rules["role_includes"] if _has_word(part, p)), None)',
     '    included = next((p for p in rules["role_includes"] if p.lower() in part.lower()), None)'),
    ("JS3 W2 years read only in sentences with 'experience'", "job_agent/filter.py",
     "    for sentence in sentences:\n        for match in YEARS.finditer(sentence):\n",
     "    for sentence in sentences:\n        if \"experience\" not in sentence.lower():\n            continue\n"
     "        for match in YEARS.finditer(sentence):\n"),
    ("JS3 W3 optional years treated as required", "job_agent/filter.py",
     '            if any(_has_word(sentence, p) for p in rules["years_optional_phrases"]):',
     "            if any(_has_word(sentence, p) for p in []):"),
    ("JS3 W4 one posting with no title refuses its board", "job_agent/providers.py",
     '            posting["title"] = ""\n            posting["_cannot_tell"] = "the posting has no title"\n',
     '            raise Unverified(f"job {index} has no title")\n'),
    ("JS3 W5 ties broken by the order postings arrive", "job_agent/filter.py",
     '    return (-record["score"], 0 if when else 1, -(when.timestamp() if when else 0), str(record["id"]))',
     '    return (-record["score"],)'),
    ("JS3 W6 REST matched in any case", "job_agent/filter.py",
     "                hit = _has_exact_word(sentence, term) if term in exact else _has_word(sentence, term)",
     "                hit = _has_word(sentence, term)"),
    ("JS3 W7 every location outside the person's areas rejected", "job_agent/filter.py",
     '        return _result("R2", "soft", us_seen[0],', '        return _result("R2", "reject", us_seen[0],'),
    ("JS3 extra: the 'Dec.' splitter fix is gone", "job_agent/filter.py",
     '        if out and out[-1][1] == " " and _MONTH_ABBREVIATION_END.search(out[-1][0]) and _YEAR_START.match(piece):',
     "        if False:"),
    ("JS3 extra: the cutoff is exclusive", "job_agent/filter.py",
     '    eligible = [r for r in records if r["fate"] == "kept" and r["score"] >= rank["shortlist_min"]]',
     '    eligible = [r for r in records if r["fate"] == "kept" and r["score"] > rank["shortlist_min"]]'),
    ("JS3 extra: duplicates keep the oldest copy", "job_agent/filter.py",
     "        if key not in newest or _newer(record, newest[key]):",
     "        if key not in newest or _newer(newest[key], record):"),
    ("JS3 extra: a missing employment type passes", "job_agent/filter.py",
     '        return _result("R1", "cannot_tell", None, "the employment type is missing",',
     '        return _result("R1", "pass", None, "the employment type is missing",'),
    ("JS3 extra: topic points are not capped", "job_agent/filter.py",
     '              min(rank["topic_cap"], rank["per_topic_group"] * groups))]',
     '              rank["per_topic_group"] * groups)]'),
    ("JS3 extra: a posting with no description is judged", "job_agent/filter.py",
     '    if not reason and not description.strip():\n        reason = "the posting has no description"\n',
     '    if False:\n        reason = "the posting has no description"\n'),
    ("JS3 extra: the company words are ignored", "job_agent/filter.py",
     '            company = next((w for w in rules["years_company_words"] if _has_word(sentence, w)), None)',
     "            company = None"),
    ("JS3 extra: a season before the earliest start passes", "job_agent/filter.py",
     "    return first > limit[1]", "    return first < limit[1]"),
    # JS3 step 2 item 3: mistakes in the MCP server (2026-11-21).
    ("MCP: ready set on initialize, so the initialized notification is skipped", "job_agent/mcp_server.py",
     "        self.initialized = True\n        # Version negotiation",
     "        self.initialized = True\n        self.ready = True\n        # Version negotiation"),
    ("MCP: a tool error sent with isError false (a failure dressed as a result)", "job_agent/mcp_server.py",
     '    return {"content": [{"type": "text", "text": text}], "isError": True}',
     '    return {"content": [{"type": "text", "text": text}], "isError": False}'),
    ("MCP: an extra argument is accepted (additionalProperties ignored)", "job_agent/mcp_server.py",
     '    if extra:\n        problems.append("not allowed: "', '    if False:\n        problems.append("not allowed: "'),
    ("MCP: the transcript guard compares path strings (a sibling folder passes)", "job_agent/mcp_server.py",
     "    if path.parent.resolve() != root.resolve():",
     "    if not str(path.parent.resolve()).startswith(str(root.resolve())):"),
    ("MCP: a status line on stdout", "job_agent/mcp_server.py",
     "        reason = serve(Server(repo), stdin or sys.stdin.buffer, stdout or sys.stdout.buffer, transcript)",
     '        print("job-search-agent MCP server ready", flush=True)\n'
     "        reason = serve(Server(repo), stdin or sys.stdin.buffer, stdout or sys.stdout.buffer, transcript)"),
    ("MCP: a transcript written without being asked for", "job_agent/mcp_server.py",
     "    transcript = None\n    if args.transcript is not None:",
     '    transcript = None\n    args.transcript = args.transcript or "js3/mcp/transcripts/default.jsonl"\n'
     "    if args.transcript is not None:"),
    # JS5: APPROVAL.md v1.0, Section 8's wrong versions W1 to W12, then extra mistakes in the approval gate
    # (job_agent/approval.py) and its commands (job_agent/approval_cli.py) (2026-12-06).
    ("JS5 W1 the fingerprint covers only the named fields", "job_agent/approval.py",
     "    shaped = _shape(bound)\n", "    shaped = {k: v for k, v in _shape(bound).items() if k in SIX}\n"),
    ("JS5 W2 an outcome is read as truthy", "job_agent/approval.py",
     "        if not (isinstance(kind, str) and kind in OUTCOMES):\n", "        if not kind:\n"),
    ("JS5 W2 an outcome is matched without regard to case", "job_agent/approval.py",
     "        if not (isinstance(kind, str) and kind in OUTCOMES):\n",
     "        if not (isinstance(kind, str) and kind.strip().lower() in OUTCOMES):\n"),
    ("JS5 W2 any outcome is approved at use (truthy)", "job_agent/approval.py",
     'if o["outcome"] == "approve"}', 'if o["outcome"]}'),
    ("JS5 W3 checking and closing are two steps (check-then-consume)", "job_agent/approval.py",
     "    if pause is not None:\n        pause()\n    _create_exclusive(path, record)\n",
     "    if path.exists():\n        raise FileExistsError(path)\n    if pause is not None:\n        pause()\n"
     '    path.write_text(json.dumps(record), encoding="utf-8")\n'),
    ("JS5 W4 use trusts the content saved at proposal time", "job_agent/approval.py",
     '        fresh = (fetch_boards or fetch_fresh)(proposal["bound"]["scope"]["boards"], now)\n',
     '        fresh = {"postings": {posting_key(p): p for p in proposal["bound"]["target"]["postings"]},\n'
     '                 "unverified": [], "sources": [], "run_dir": None, **proposal["bound"]["evidence"]}\n'),
    ("JS5 W5 expiry compared with 'at or before'", "job_agent/approval.py",
     '    return not now < parse_utc(decision["expires_at"])\n', '    return now > parse_utc(decision["expires_at"])\n'),
    ("JS5 W5 a time without a zone is read as local time", "job_agent/approval.py",
     "    if not isinstance(text, str) or not _UTC_TEXT.fullmatch(text):\n"
     '        raise BrokenInput(f"{text!r} is not a UTC time written YYYY-MM-DDTHH:MM:SSZ")\n'
     "    try:\n"
     "        return datetime.strptime(text, TIME_FORMAT).replace(tzinfo=timezone.utc)\n"
     "    except ValueError:  # red team: 24:00:00, February 30 or a 60th second is not a time, and not a crash\n"
     '        raise BrokenInput(f"{text!r} is not a real UTC time") from None\n',
     '    return datetime.fromisoformat(str(text).rstrip("Z")).astimezone(timezone.utc)\n'),
    ("JS5 W5 a time without a zone is written", "job_agent/approval.py",
     "    if not isinstance(moment, datetime) or moment.tzinfo is None:\n", "    if not isinstance(moment, datetime):\n"),
    ("JS5 W6 a revocation is ignored", "job_agent/approval.py",
     '        _close(folder / "closed.json", record)\n', '        _close(folder / "revoked.json", record)\n'),
    ("JS5 W7 the attention budget is not enforced", "job_agent/approval.py",
     "    elif len(postings) > budget:\n", "    elif False:\n"),
    ("JS5 1.3 the budget of 5 still applies after rule 5 was revised", "job_agent/approval.py",
     "    return BUDGET_BEFORE_1_3 if when < parse_utc(BUDGET_FROM) else BUDGET\n", "    return BUDGET_BEFORE_1_3\n"),
    ("JS5 1.3 a proposal made under 1.2 is held to the new budget", "job_agent/approval.py",
     "    return BUDGET_BEFORE_1_3 if when < parse_utc(BUDGET_FROM) else BUDGET\n", "    return BUDGET\n"),
    ("JS5 1.3 the checker keeps the limit of 5 after rule 5 was revised", "tools/check_approval.py",
     "    return MAX_POSTINGS_BEFORE if created < start else MAX_POSTINGS\n", "    return MAX_POSTINGS_BEFORE\n"),
    ("JS5 W8 the approver is not checked", "job_agent/approval.py",
     '    if not (isinstance(decision.get("approver"), str) and decision["approver"] == APPROVER):\n', "    if False:\n"),
    ("JS5 W9 the confirmation code is not checked", "job_agent/approval.py",
     '    if not (isinstance(decision.get("confirmation"), str) and isinstance(proposal.get("fingerprint"), str)\n'
     '            and decision["confirmation"] == proposal["fingerprint"][:8]):\n', "    if False:\n"),
    ("JS5 W10 whitespace is not normalized", "job_agent/approval.py",
     '        return " ".join(unicodedata.normalize("NFC", value).split())\n',
     '        return unicodedata.normalize("NFC", value)\n'),
    ("JS5 W11 scores and ranks sit inside bound", "job_agent/approval.py",
     '        "scope": {"boards": boards, "answers_from": dict(answers_from)},\n    }\n',
     '        "scope": {"boards": boards, "answers_from": dict(answers_from)},\n'
     '        "ranks": copy.deepcopy((display or {}).get("postings", [])),\n    }\n'),
    ("JS5 W12 locations compared in board order (the fingerprint)", "job_agent/approval.py",
     '        posting["locations"] = sorted(posting["locations"], key=_text_order)\n', "        pass\n"),
    ("JS5 W12 locations compared in board order (field by field)", "job_agent/approval.py",
     "    for one in (a, b):\n", "    for one in ():\n"),
    ("JS5 extra: a decision is written over an earlier one", "job_agent/approval.py",
     '        _create_exclusive(folder / "decision.json", decision)\n',
     '        (folder / "decision.json").write_text(json.dumps(decision), encoding="utf-8")\n'),
    ("JS5 extra: REVIEW.md may change after it was shown", "job_agent/approval.py",
     '    if sha256_file(folder / "REVIEW.md") != shown["review_page_sha256"]:\n', "    if False:\n"),
    ("JS5 extra: a board that cannot be verified passes", "job_agent/approval.py",
     "    if unverified:\n", "    if False:\n"),
    ("JS5 extra: a refused use is not written down", "job_agent/approval.py",
     "        return _record_attempt(folder, now, verdict)\n", "        return verdict\n"),
    ("JS5 extra: a change does not cancel the yes for good", "job_agent/approval.py",
     '        if verdict.get("cancels"):  # rule 3: the yes stops counting, even if the text changes back later\n',
     "        if False:\n"),
    ("JS5 extra: a float is allowed in bound", "job_agent/approval.py",
     '        raise BrokenInput("a float is not allowed in a proposal\'s bound part (APPROVAL.md, Section 2)")\n',
     "        return value\n"),
    ("JS5 extra: a duplicate key is read silently", "job_agent/approval.py",
     '        return json.loads(Path(path).read_bytes().decode("utf-8"), object_pairs_hook=_no_duplicates)\n',
     '        return json.loads(Path(path).read_bytes().decode("utf-8"))\n'),
    ("JS5 extra: the stored fingerprint is not checked", "job_agent/approval.py",
     '    if computed is not None and proposal.get("fingerprint") != computed:\n', "    if False:\n"),
    ("JS5 extra: a refused posting comes back unchanged", "job_agent/approval.py",
     "            continue  # refused, and its content has not changed since\n", "            pass\n"),
    ("JS5 extra: an escalated posting is proposed again", "job_agent/approval.py",
     '        if status and status["status"] in ("queued", "held", "pending"):\n',
     '        if status and status["status"] in ("queued", "pending"):\n'),
    ("JS5 extra: an open yes is proposed again", "job_agent/approval.py",
     '        if status and status["status"] in ("queued", "held", "pending"):\n',
     '        if status and status["status"] in ("queued", "held"):\n'),
    ("JS5 extra: a cancelled decision brings back only part of it", "job_agent/approval.py",
     '            if closed.get("by") == "cancel":\n', "            if False:\n"),
    ("JS5 extra: a revoked decision brings back only part of it", "job_agent/approval.py",
     '            elif closed.get("by") == "revoke":\n', "            elif False:\n"),
    ("JS5 extra: the intake pause is not enforced", "job_agent/approval.py",
     "    paused = len(listed) > WAIT_LIMIT\n", "    paused = False\n"),
    ("JS5 extra: the intake pause counts postings never shown", "job_agent/approval.py",
     "    paused = len(listed) > WAIT_LIMIT\n", "    paused = len(waiting) > WAIT_LIMIT\n"),
    ("JS5 extra: anyone may revoke", "job_agent/approval.py",
     "    if approver != APPROVER:\n", "    if False:\n"),
    ("JS5 extra: a revocation needs no reason", "job_agent/approval.py",
     "    if not filled(reason):\n", "    if False:\n"),
    ("JS5 extra: a yes may last longer than 24 hours", "job_agent/approval.py",
     '        if times["expires_at"] != times["decided_at"] + LIFETIME:\n',
     '        if times["expires_at"] < times["decided_at"]:\n'),
    ("JS5 extra: an extra key in the decision record passes", "job_agent/approval.py",
     "    if set(decision) != set(DECISION_KEYS):\n", "    if not set(DECISION_KEYS) <= set(decision):\n"),
    ("JS5 extra: a posting may be left without an outcome", "job_agent/approval.py",
     "    if sorted(seen) != sorted(expected) or len(seen) != len(set(seen)):\n", "    if False:\n"),
    ("JS5 extra: an escalation needs no one to wait for", "job_agent/approval.py",
     '        if kind == "escalate" and not filled(outcome.get("escalated_to")):\n', "        if False:\n"),
    ("JS5 extra: the use-time fetch may write into runs/", "job_agent/approval.py",
     '    return policy.Files(repo, write_roots=["js5/approvals", "js5/queue", "js5/runs"],\n',
     '    return policy.Files(repo, write_roots=["js5/approvals", "js5/queue", "js5/runs", "runs"],\n'),
    ("JS5 extra: GATE.md's budgets are not checked at use", "job_agent/approval.py",
     "    if len(boards) > min(limits.boards, limits.requests):\n", "    if False:\n"),
    ("JS5 CLI: a typed outcome is lowercased and trimmed", "job_agent/approval_cli.py",
     "        answer = ask(prompt)\n        if answer in allowed:\n",
     "        answer = ask(prompt).strip().lower()\n        if answer in allowed:\n"),
    ("JS5 CLI: the intake pause is not the first line", "job_agent/approval_cli.py",
     "    if made[\"intake_paused\"]:\n        out(PAUSED_LINE)\n", "    if False:\n        out(PAUSED_LINE)\n"),
    # JS5 red team: the holes and crashes the recorded attack found (js5/attack/2026-12-07T044037Z), one each
    ("JS5 red team H1: the review records are not checked at use", "job_agent/approval.py",
     "    if not pre:\n        pre = record_problems(folder, proposal, decision, review_record, now)\n",
     "    if False:\n        pre = record_problems(folder, proposal, decision, review_record, now)\n"),
    ("JS5 red team H1: a decision dated after now passes", "job_agent/approval.py",
     "    if decided > now:\n", "    if False:\n"),
    ("JS5 red team H2: a decision copied into another folder passes", "job_agent/approval.py",
     '    if Path(folder).name != proposal.get("proposal_id"):\n        problems.append("the folder is not named',
     '    if False:\n        problems.append("the folder is not named'),
    ("JS5 red team H3: a change waits while another board did not answer", "job_agent/approval.py",
     "    if changes:  # red team: a change on a board that answered cancels, even while another board did not answer\n",
     "    if changes and not unverified:\n"),
    ("JS5 red team H4: the location facts are not bound", "job_agent/approval.py",
     '            "location_facts": location_facts(system, posting)}\n',
     '            "location_facts": {"addresses": [], "country": None, "workplace_type": None}}\n'),
    ("JS5 red team H5: the last copy of a posting in a fresh answer wins", "job_agent/approval.py",
     '                fresh["duplicates"][key] = "listed more than once in the board\'s answer, with different content"\n',
     '                fresh["postings"][key] = built\n'),
    ("JS5 red team H6: board text is not HTML-escaped on the page", "job_agent/approval.py",
     '    return flat.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")\n', "    return flat\n"),
    ("JS5 red team H6: only a line feed starts a new quoted line", "job_agent/approval.py",
     "    for line in _LINE_BREAK.split(_visible(text)):\n", '    for line in _visible(text).split("\\n"):\n'),
    ("JS5 red team H6: a quoted line may start a heading or a list", "job_agent/approval.py",
     '        if start:  # "1." becomes', '        if False:  # "1." becomes'),
    ("JS5 red team H6: control characters reach the page", "job_agent/approval.py",
     '    return _HIDDEN.sub("\\ufffd", str(text))\n', "    return str(text)\n"),
    ("JS5 red team H7: the intake pause counts only today's top postings", "job_agent/approval.py",
     "    for key in sorted(seen_before):  # red team: a listed posting stays listed after leaving today's top 10\n",
     "    for key in []:\n"),
    ("JS5 red team H8: an older yes beats a newer no", "job_agent/approval.py",
     "    later = later_decisions(folder, decision, now)\n", "    later = []\n"),
    ("JS5 red team H9: a queue version is carried forward without being traced", "job_agent/approval.py",
     "        why = _queue_version_problem(data, number, previous, approvals_root)\n", '        why = ""\n'),
    ("JS5 red team H10: a time may use non-ASCII digits", "job_agent/approval.py",
     '_UTC_TEXT = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z")',
     '_UTC_TEXT = re.compile(r"\\d{4}-\\d{2}-\\d{2}T\\d{2}:\\d{2}:\\d{2}Z")'),
    ("JS5 red team H11: a zero-width reason counts as a reason", "job_agent/approval.py",
     '    return isinstance(value, str) and any(unicodedata.category(char)[0] in "LN" for char in value)\n',
     "    return isinstance(value, str) and bool(value.strip())\n"),
    ("JS5 red team C1: an impossible time crashes instead of being refused", "job_agent/approval.py",
     "    except ValueError:  # red team: 24:00:00, February 30 or a 60th second is not a time, and not a crash\n"
     '        raise BrokenInput(f"{text!r} is not a real UTC time") from None\n',
     "    except OverflowError:\n        raise\n"),
    ("JS5 red team C1: an unreadable record crashes the history", "job_agent/approval.py",
     "            except (BrokenInput, OSError) as exc:\n                entry[name], entry[\"broken\"][name] = None, str(exc)\n",
     "            except OSError:\n                raise\n"),
    ("JS5 red team C1: a file that is not JSON crashes instead of being broken input", "job_agent/approval.py",
     "    except ValueError as exc:  # not JSON, or an integer too long to read\n"
     '        raise BrokenInput(f"{Path(path).name} is not readable JSON ({exc})") from None\n', ""),
    ("JS5 red team C2: odd files in the queue folder are passed over", "job_agent/approval.py",
     '            problems.append(f"{path.name} is not a file the gate writes")\n', "            continue\n"),
    ("JS5 red team C2: a closed decision that never reached the queue counts as queued", "job_agent/approval.py",
     '                status = "queued" if entry.get("queue-written") else "unwritten"  # red team: closed, never written\n',
     '                status = "queued"\n'),
    ("JS5 red team C3: a lone surrogate from a board is kept", "job_agent/approval.py",
     '        return _SURROGATE.sub("\\ufffd", value)\n', "        return value\n"),
    ("JS5 red team C4: two uses in the same second share one run folder", "job_agent/approval.py",
     '(base if number == 1 else f"{base}-{number}")', "(base)"),
    ("JS5 red team C4: a scope board is not checked before the run folder exists", "job_agent/approval.py",
     "    for entry in boards:  # red team: a board GATE.md refuses is refused before any folder is made\n",
     "    for entry in []:\n"),
    ("JS5 red team C4: revoke trusts a record that is not a valid decision", "job_agent/approval.py",
     "    if trouble:  # red team: a record without a decision_id crashed revoke\n", "    if False:\n"),
    ("JS5 red team C4: a hand-built posting's field types are not checked", "job_agent/approval.py",
     '        problems += [f"posting {index + 1}: {why}" for why in _posting_problems(posting)]\n', "        pass\n"),
    ("JS5 red team G: another action or queue target passes", "job_agent/approval.py",
     '    for field, value in (("action", ACTION), ("effects", EFFECTS), ("rollback", ROLLBACK)):\n',
     "    for field, value in ():\n"),
    ("JS5 red team: an id that only changes to NFC counts as a gone posting", "job_agent/approval.py",
     '    return ":".join(_clean(part) if isinstance(part, str) else str(part) for part in parts)\n',
     '    return ":".join(str(part) for part in parts)\n'),
    ("JS5 checker agreement: locations sort by their escaped JSON", "job_agent/approval.py",
     "    return (0, value) if isinstance(value, str) else (1, _sort_key(value))\n",
     "    return (0, _sort_key(value)) if isinstance(value, str) else (1, _sort_key(value))\n"),
    # JS5 register checker (tools/check_register.py): lesson 14:47's two wrong versions first, then one per rule
    ("JS5 register 14:47 wrong version 1: true is accepted as one day", "tools/check_register.py",
     '    if isinstance(value, bool):\n        return "true or false is not a number of days"\n', ""),
    ("JS5 register 14:47 wrong version 2: 0 days is reported as missing", "tools/check_register.py",
     '    if value is None or value == "":\n', "    if not value:\n"),
    ("JS5 register a negative number of days passes", "tools/check_register.py",
     '        return None if value >= 0 else "a negative number of days"\n', "        return None\n"),
    ("JS5 register a quoted indefinite counts as the word", "tools/check_register.py",
     "    return cell if isinstance(value, str) else value\n", "    return value\n"),
    ("JS5 register a label is matched in any case", "tools/check_register.py",
     "        if label not in LABELS:\n", "        if label.lower() not in LABELS:\n"),
    ("JS5 register a personal row is not routed to review", "tools/check_register.py",
     '        elif label == "personal":\n', "        elif False:\n"),
    ("JS5 register the status says ready for review with a personal row", "tools/check_register.py",
     '    status = "problems" if problems else "review-required" if personal else "ready-for-review"\n',
     '    status = "problems" if problems else "ready-for-review"\n'),
    ("JS5 register a placeholder counts as filled", "tools/check_register.py",
     "    return cell.strip().lower() in PLACEHOLDERS\n", "    return not cell.strip()\n"),
    ("JS5 register the verb is not checked", "tools/check_register.py",
     '        if row["Verb"] not in VERBS:\n', "        if False:\n"),
    ("JS5 register a row's cell count is not checked", "tools/check_register.py",
     "        if len(values) != len(header):\n", "        if False:\n"),
    ("JS5 register the Files cell may hold loose text", "tools/check_register.py",
     "            if rest or not globs:\n", "            if not globs:\n"),
    ("JS5 register a tracked file in no row passes", "tools/check_register.py",
     '            problems.append(f"not in the register: {path}")\n', "            pass\n"),
    ("JS5 register a tracked file in two rows passes", "tools/check_register.py",
     '        elif len(hits) > 1:\n            problems.append(f"in more than one row',
     '        elif False:\n            problems.append(f"in more than one row'),
    ("JS5 register two sections with the same first word pass", "tools/check_register.py",
     "        elif len(hits) > 1:\n            problems.append(f\"two '## {name}' sections",
     "        elif False:\n            problems.append(f\"two '## {name}' sections"),
    ("JS5 register ** matches one folder at most", "tools/check_register.py",
     '            out.append("(?:[^/]+/)*" if after == "/" else ".+")\n',
     '            out.append("(?:[^/]+/)?" if after == "/" else ".+")\n'),
    ("JS5 register * crosses folders", "tools/check_register.py",
     '            out.append("[^/]*")\n', '            out.append(".*")\n'),
    ("JS5 register a pattern matches the start of a path only", "tools/check_register.py",
     '    return re.compile("".join(out) + r"\\Z")\n', '    return re.compile("".join(out))\n'),
    ("JS5 register [ ] and { } are read as plain characters", "tools/check_register.py",
     '        elif pattern[index] in "[]{}":\n', "        elif False:\n"),
    ("JS5 register a missing section passes", "tools/check_register.py",
     "            problems.append(f\"no '## {name}' section\")\n", "            pass\n"),
    ("JS5 register an empty section passes", "tools/check_register.py",
     "            problems.append(f\"the '## {name}' section (line {hits[0]['line']}) is empty\")\n",
     "            pass\n"),
    ("JS5 register no table of places passes", "tools/check_register.py",
     '        problems.append("no table of places outside this repo, with the header " + header_text(PLACES_HEADER))\n',
     "        pass\n"),
    ("JS5 register a table inside fenced code is read", "tools/check_register.py",
     '    return not fenced and line.lstrip().startswith("|")\n', '    return line.lstrip().startswith("|")\n'),
    ("JS5 register a heading inside fenced code starts a section", "tools/check_register.py",
     '        if not inside and line.startswith("## "):\n', '        if line.startswith("## "):\n'),
    ("JS5 register any fence marker closes a fence", "tools/check_register.py",
     '        opens_or_closes = marker in ("```", "~~~") and fence in (None, marker)\n',
     '        opens_or_closes = marker in ("```", "~~~")\n'),
    ("JS5 register problems exit 0", "tools/check_register.py",
     '    return 1 if report["problems"] else 0\n', "    return 0\n"),
    ("JS5 register an unreadable register exits 0", "tools/check_register.py",
     '        print(f"the register cannot be read: {why}")\n        return 2\n',
     '        print(f"the register cannot be read: {why}")\n        return 0\n'),
    ("JS5 register a register below the top of its work tree is read", "tools/check_register.py",
     "        if Path(top).resolve() != folder.resolve():\n", "        if False:\n"),
]


def run_tests(work: Path) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    args = [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."]
    try:
        return subprocess.run(args, cwd=work, env=env, capture_output=True, text=True, timeout=600)
    except subprocess.TimeoutExpired:  # a suite that hangs under a mutant did not pass
        return subprocess.CompletedProcess(args, 1, "", "the tests did not end within 600 s")


def main() -> int:
    work = Path(tempfile.mkdtemp(prefix="job-agent-mutants-"))
    try:
        copied = copy_tracked(work)
        print(f"copied the {copied} tracked files")
        if "--baseline-only" in sys.argv[1:]:  # check only that the unbroken copy passes
            baseline = run_tests(work)
            print("unbroken copy passes" if baseline.returncode == 0 else
                  "the unbroken copy FAILS its tests:\n" + baseline.stderr[-3000:])
            return 0 if baseline.returncode == 0 else 2
        only = [arg.split("=", 1)[1] for arg in sys.argv[1:] if arg.startswith("--only=")]
        chosen = [m for m in MUTANTS if not only or any(text in m[0] for text in only)]
        if not chosen:
            print(f"no planted mistake's label holds {only}")
            return 2
        if only:
            print(f"only the {len(chosen)} of {len(MUTANTS)} planted mistakes whose label holds {only}")
        for label, file, old, new in MUTANTS:
            text = (work / file).read_text(encoding="utf-8")
            if text.count(old) != 1:
                print(f"{label}: the text to break is not found exactly once in {file}")
                return 2
            compile(text.replace(old, new), file, "exec")
        baseline = run_tests(work)
        if baseline.returncode != 0:
            print("the unbroken copy FAILS its tests:\n" + baseline.stderr[-3000:])
            return 2
        print("unbroken copy passes")
        survived = []
        for label, file, old, new in chosen:
            path = work / file
            original = path.read_text(encoding="utf-8")
            path.write_text(original.replace(old, new), encoding="utf-8")
            try:
                result = run_tests(work)
            finally:
                path.write_text(original, encoding="utf-8")
            caught = result.returncode != 0
            failing = [line.split(" (")[0] for line in result.stderr.splitlines() if line.startswith(("FAIL:", "ERROR:"))]
            detail = f"{len(failing)} failing, first {failing[0]}" if failing else ""
            print(f"{'caught  ' if caught else 'SURVIVED'}  {label}   {detail}")
            if not caught:
                survived.append(label)
        print(f"\n{len(chosen) - len(survived)} of {len(chosen)} planted mistakes caught")
        return 1 if survived else 0
    finally:
        shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
