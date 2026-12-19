"""The morning digest (PERSONAL.md, The digest): new postings since the last private run, freshest first.

The first line is always the counts line, even on a day with nothing new, so a quiet day never looks like a
broken run (the kit's idea). Then the exit line, then these sections, in this order:
1. New and fitting you: freshest first by hours since the job system says the posting was published; one line
   each, saying why it fits.
2. New, with a catch: below the fits, freshest first, each with its catch. Never dropped.
3. Reposts of roles you applied to: the same company (or board) and title at a new link, with when you applied.
4. You applied to these: new posting ids that are applications you imported; never counted as new.
5. Blocked: each with the blocker and the posting's own words.
6. Boards that need you: unverified boards, with the reason.
7. Not listed here: postings outside your lanes and unlisted ones, counted; hidden.md lists every one.
A board read for the first time is a silent baseline: its postings are recorded as seen and none counts as new.
baseline.md lists those boards' open postings that fit, have a catch or are blocked, for checking the rules.
"""

from __future__ import annotations

from . import privacy
from .applications import when
from .assess import short

SECTIONS = ("fits", "catches", "reposts", "applied", "blocked")
SCREEN_FITS = 12


def sort_key(item: dict):
    hours = item.get("hours")
    return (hours is None, hours if hours is not None else 0.0, item["company"].lower(), item["title"].lower())


def place_of(item: dict) -> str:
    """The digest section of one new posting."""
    if item.get("unlisted"):
        return "unlisted"
    if item.get("applied"):
        return "applied"
    verdict = item["verdict"]
    if verdict["place"] == "outside":
        return "outside"
    if item.get("repost"):
        return "reposts"
    return {"blocked": "blocked", "catch": "catches", "fits": "fits"}[verdict["place"]]


def build(context: dict, boards: list, items: list, baseline_items: list) -> dict:
    groups = {name: [] for name in SECTIONS + ("outside", "unlisted")}
    for item in sorted(items, key=sort_key):
        groups[place_of(item)].append(item)
    read = [b for b in boards if b["status"] == "read"]
    counts = {
        "boards_listed": len(boards),
        "boards_read": len(read),
        "boards_unverified": sum(1 for b in boards if b["status"] == "unverified"),
        "boards_not_visited": sum(1 for b in boards if b["status"] == "not visited"),
        "boards_first_read": sum(1 for b in read if b["baseline"]),
        "postings": sum(b["postings"] or 0 for b in read),
        "new": sum(len(groups[g]) for g in groups if g != "applied"),
        "fits": len(groups["fits"]),
        "catches": len(groups["catches"]),
        "reposts": len(groups["reposts"]),
        "blocked": len(groups["blocked"]),
        "outside": len(groups["outside"]),
        "unlisted": len(groups["unlisted"]),
        "applied": len(groups["applied"]),
        "gone": sum(len(b["gone"]) for b in read),
    }
    base = {name: [] for name in ("fits", "catches", "blocked", "outside", "unlisted", "applied")}
    for item in sorted(baseline_items, key=sort_key):
        place = place_of(item)
        if place == "reposts":  # on a first read, a repost is listed by its own verdict
            place = {"blocked": "blocked", "catch": "catches", "fits": "fits"}[item["verdict"]["place"]]
        base[place].append(item)
    data = privacy.stamped({
        "run_id": context["run_id"], "started_at": context["started_at"], "source": context["source"],
        "exit": context["exit"], "exit_code": context["exit_code"], "reasons": context["reasons"],
        "applications": context["applications"], "counts": counts, "boards": boards,
        "new": {name: [_record(i) for i in groups[name]] for name in groups},
        "baseline": {name: [_record(i) for i in base[name]] for name in base},
    })
    data["counts_line"] = counts_line(context["run_id"], counts)
    data["exit_line"] = exit_line(context)
    return data


def counts_line(run_id: str, c: dict) -> str:
    line = (f"Private run {run_id}: {c['boards_listed']} boards ({c['boards_read']} read, {c['boards_unverified']} "
            f"unverified, {c['boards_not_visited']} not visited; {c['boards_first_read']} read for the first time). "
            f"{c['postings']:,} postings. {c['new']} new since the last private run: {c['fits']} fit you, "
            f"{c['catches']} with a catch, {c['reposts']} reposts of roles you applied to, {c['blocked']} blocked, "
            f"{c['outside']} outside your lanes, {c['unlisted']} unlisted. {c['applied']} you applied to (not new). "
            f"{c['gone']} gone.")
    if c["boards_read"] and c["boards_first_read"] == c["boards_read"]:
        line += (" Every board read was read for the first time, so every posting is recorded as seen and none "
                 "counts as new; from the next run on, new postings are listed here.")
    return line


def exit_line(context: dict) -> str:
    because = " ".join(r.rstrip(".") + "." for r in context["reasons"]) or "Every board on the list was read."
    return f"Exit: {context['exit']} (code {context['exit_code']}). {because}"


def age(hours) -> str:
    if hours is None:
        return "time not given"
    if hours < 1:
        return "<1 h"
    if hours < 72:
        return f"{hours:.0f} h"
    return f"{hours:.0f} h ({hours / 24:.0f} d)"


def line(item: dict, section: str) -> str:
    verdict = item["verdict"]
    where = verdict.get("where") or item.get("locations") or "location not stated"
    head = f"- {age(item.get('hours'))} | {item['company']}: {item['title']}"
    tail = f" | {item.get('link') or 'no link'}"
    if section == "fits":
        extras = list(verdict["fits"]) + list(verdict.get("notes") or [])
        if item.get("deadline"):
            extras.append(f"closes {item['deadline']}")
        return f"{head} | {where} | fits: {'; '.join(extras) or 'passes every check'}{tail}"
    if section == "catches":
        notes = "; ".join(verdict.get("notes") or [])
        return f"{head} | {where} | catch: {short(verdict)}{' (' + notes + ')' if notes else ''}{tail}"
    if section == "reposts":
        record = item["repost"]
        return (f"{head} | repost: {when(record)}, at {record.get('link') or 'no link'} | now: "
                f"{verdict['place']}: {short(verdict)}{tail}")
    if section == "applied":
        return f"- {item['company']}: {item['title']} | {when(item['applied'])}; not shown as new{tail}"
    if section == "blocked":
        first = verdict["blockers"][0]
        more = f" (and {len(verdict['blockers']) - 1} more)" if len(verdict["blockers"]) > 1 else ""
        return f'{head} | blocked, {first["blocker"]}: {first["why"]}{more}: "{first["quote"]}"{tail}'
    if section == "outside":
        return f"- {item['company']}: {item['title']} | {verdict['why']}{tail}"
    return f"- {item['company']}: {item['title']} | unlisted on the board{tail}"


TITLES = {"fits": "New and fitting you", "catches": "New, with a catch (ranked low, not dropped)",
          "reposts": "Reposts of roles you applied to", "applied": "You applied to these (not counted as new)",
          "blocked": "Blocked, with the posting's own words"}


def markdown(data: dict) -> str:
    c, items = data["counts"], data["new"]
    out = [data["counts_line"], "", data["exit_line"], "", f"# Morning digest, private run {data['run_id']}", ""]
    out += [f"- Started (UTC): {data['started_at']}", f"- Source: {data['source']}",
            f"- Applications: {data['applications']}",
            "- Hours are counted from when the job system says the posting was published to this run's start.", ""]
    for name in SECTIONS:
        group = items[name]
        out += [f"## {TITLES[name]} ({len(group)})", ""]
        out += [line(i, name) for i in group] or ["None today."]
        out.append("")
    needs = [b for b in data["boards"] if b["status"] == "unverified"]
    out += [f"## Boards that need you ({len(needs)})", ""]
    out += [f"- {b['key']} ({b['company']}): {b['reason']}" for b in needs] or ["None today."]
    out += ["", "## Not listed here", "",
            f"- {c['outside']} new postings outside your lanes and {c['unlisted']} unlisted ones: hidden.md lists "
            "each one with the reason.", f"- {c['gone']} postings gone since the last run: digest.json lists them."]
    if c["boards_first_read"]:
        out.append(f"- {c['boards_first_read']} boards were read for the first time: baseline.md lists their open "
                   "postings that fit you, have a catch or are blocked.")
    out += ["", privacy.marker_comment(), ""]
    return "\n".join(out)


def hidden_markdown(data: dict) -> str:
    items = data["new"]
    out = [data["counts_line"], "", f"# Not in the digest, private run {data['run_id']}", ""]
    for name, heading in (("outside", "Outside your lanes"), ("unlisted", "Unlisted on the board")):
        out += [f"## {heading} ({len(items[name])})", ""]
        out += [line(i, name) for i in items[name]] or ["None."]
        out.append("")
    out += [privacy.marker_comment(), ""]
    return "\n".join(out)


def baseline_markdown(data: dict) -> str:
    base = data["baseline"]
    out = [data["counts_line"], "", f"# Boards read for the first time, private run {data['run_id']}", "",
           "Not new: these postings were open when the board was first read. They are listed once, for checking the "
           "rules against postings you already know.", ""]
    for name, heading in (("fits", "Fit you"), ("catches", "With a catch"), ("blocked", "Blocked"),
                          ("applied", "You applied to these")):
        out += [f"## {heading} ({len(base[name])})", ""]
        out += [line(i, name) for i in base[name]] or ["None."]
        out.append("")
    out += [f"Outside your lanes: {len(base['outside'])}. Unlisted: {len(base['unlisted'])}.", "",
            privacy.marker_comment(), ""]
    return "\n".join(out)


def screen_lines(data: dict, digest_path) -> list:
    items = data["new"]
    lines = [data["counts_line"], data["exit_line"]]
    for item in items["fits"][:SCREEN_FITS]:
        lines.append(line(item, "fits"))
    more = len(items["fits"]) - SCREEN_FITS
    if more > 0:
        lines.append(f"... and {more} more that fit.")
    lines.append(f"Digest: {digest_path}")
    return lines


def _record(item: dict) -> dict:
    return {k: v for k, v in item.items() if k != "raw"}
