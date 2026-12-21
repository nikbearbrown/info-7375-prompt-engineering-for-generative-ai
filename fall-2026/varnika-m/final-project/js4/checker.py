"""S7 (and the counts at the S1 and S3 edges): separate code that checks claims against the raw bodies.

It shares no parsing code with the claim maker (js4/claims.py) or the parser (js4/days.py): it decodes the
bodies itself, finds postings by position and exact id, rebuilds the posting text itself, and parses dollar
amounts itself. PLAN.md section 5 says what kind of check each one is; every result carries that label.
"""

import html
import json
import re

from js4.common import sha256

VERDICTS = ("supported", "not supported", "cannot tell", "unresolvable")
TAG = re.compile(r"<[^>]+>")
SPACE = re.compile(r"\s+")
DOLLARS = re.compile(r"\$\s*([0-9][0-9,]*(?:\.[0-9]+)?)(?![0-9])\s*([kK](?![A-Za-z])|)")


def top_list(system, decoded):
    """The top-level list of postings (PLAN.md section 2): .jobs for Greenhouse and Ashby, the array for Lever."""
    if system in ("greenhouse", "ashby"):
        return decoded["jobs"]
    if system == "lever":
        return decoded
    raise ValueError("unknown system %r" % system)


def posting_count(system, body):
    """The checker's posting count: the decoded list's length, never a text search for "id":."""
    return len(top_list(system, json.loads(body.decode("utf-8"))))


def top_ids(system, body):
    return [str(job.get("id")) for job in top_list(system, json.loads(body.decode("utf-8")))]


def text_of_job(system, job):
    """The posting text, rebuilt here from the decoded job (PLAN.md section 2)."""
    if system == "greenhouse":
        markup = html.unescape(job.get("content") or "")  # Greenhouse escapes its HTML once more
    elif system == "lever":
        parts = [job.get("description") or ""]
        for item in job.get("lists") or []:
            parts += [item.get("text") or "", item.get("content") or ""]
        parts.append(job.get("additional") or "")
        markup = " ".join(parts)
    elif system == "ashby":
        markup = job.get("descriptionHtml") or ""
    else:
        raise ValueError("unknown system %r" % system)
    return SPACE.sub(" ", html.unescape(TAG.sub(" ", markup))).strip()


def dollar_amounts(text):
    """Whole-dollar amounts in a piece of text: "$150,000" -> 150000, "$150K" -> 150000."""
    out = []
    for number, thousand in DOLLARS.findall(text):
        value = float(number.replace(",", ""))
        out.append(int(round(value * (1000 if thousand else 1))))
    return out


class Bodies:
    """Bodies by their SHA-256. A body is added only if its decompressed bytes hash to the name it is given."""

    def __init__(self):
        self.raw, self.systems, self._decoded = {}, {}, {}

    def add(self, system, body, expected_sha=None):
        digest = sha256(body)
        if expected_sha is not None and digest != expected_sha:
            raise ValueError("body hash %s is not the recorded %s" % (digest, expected_sha))
        self.raw[digest], self.systems[digest] = body, system
        return digest

    def jobs(self, digest):
        if digest not in self._decoded:
            self._decoded[digest] = top_list(self.systems[digest], json.loads(self.raw[digest].decode("utf-8")))
        return self._decoded[digest]

    def resolve(self, pointer):
        """The decoded job a claim points to, or None if the pointer does not resolve (section 8, S6 -> S7)."""
        digest = pointer.get("body_sha256")
        if digest not in self.raw:
            return None
        jobs = self.jobs(digest)
        index = pointer.get("index")
        if not isinstance(index, int) or not 0 <= index < len(jobs):
            return None
        job = jobs[index]
        return job if str(job.get("id")) == str(pointer.get("id")) else None


def _result(claim, verdict, kind, **evidence):
    return {"claim_id": claim["claim_id"], "job": claim["job"], "kind": claim["kind"], "verdict": verdict,
            "check_kind": kind, "evidence": evidence}


def check_claim(claim, bodies, day1_sha):
    """One claim, checked by the method its kind requires (PLAN.md section 5)."""
    pointer = claim["source"]
    job = bodies.resolve(pointer)
    if job is None:
        return _result(claim, "unresolvable", "none", pointer=pointer, why="the pointer does not resolve")
    system = bodies.systems[pointer["body_sha256"]]
    kind, value = claim["kind"], claim["value"]

    if kind == "live":
        ids = set(str(j.get("id")) for j in bodies.jobs(pointer["body_sha256"]))  # exact equality, no text search
        found = str(pointer["id"]) in ids
        return _result(claim, "supported" if (value is True and found) else "not supported", "consistency",
                       day2_body_sha256=pointer["body_sha256"], day2_unique_ids=len(ids), id_found=found)

    if kind == "new":
        if day1_sha is None:
            return _result(claim, "cannot tell", "independent recomputation",
                           why="this board has no usable Day 1 body")
        day1 = set(str(j.get("id")) for j in bodies.jobs(day1_sha))
        day2 = set(str(j.get("id")) for j in bodies.jobs(pointer["body_sha256"]))
        recomputed = str(pointer["id"]) in day2 and str(pointer["id"]) not in day1
        return _result(claim, "supported" if value is recomputed else "not supported", "independent recomputation",
                       day1_body_sha256=day1_sha, day1_unique_ids=len(day1), recomputed_new=recomputed)

    if kind == "location":
        path_value = _location_field(system, job)
        remote_primary, second = _remote_fields(system, job)
        same = path_value == value["location"] and remote_primary == value["remote"]
        if not same:
            return _result(claim, "not supported", "consistency", path=claim["evidence"]["path"],
                           read_again=path_value, remote_read_again=remote_primary)
        if second is None:
            return _result(claim, "supported", "consistency", path=claim["evidence"]["path"], read_again=path_value)
        field, agrees = second
        if not agrees:
            return _result(claim, "cannot tell", "consistency + cross-check", path=claim["evidence"]["path"],
                           second_field=field, why="the second field disagrees with the first")
        return _result(claim, "supported", "consistency + cross-check", path=claim["evidence"]["path"],
                       second_field=field)

    text = text_of_job(system, job)
    if kind == "sponsorship":
        if value == "stated":
            found = claim["evidence"]["quote"] in text
            return _result(claim, "supported" if found else "not supported", "consistency", quote_found=found)
        hit = re.search(claim["evidence"]["pattern"], text)
        return _result(claim, "not supported" if hit else "supported", "consistency",
                       searched="posting text rebuilt by the checker", pattern_found=bool(hit))

    if kind == "pay":
        if value == "not stated":
            amounts = dollar_amounts(text)
            return _result(claim, "not supported" if amounts else "supported", "consistency",
                           dollar_amounts_in_text=len(amounts))
        quote = claim["evidence"]["quote"]
        found = quote in text
        parsed = dollar_amounts(quote) if found else None
        ok = found and parsed == value["amounts"]
        return _result(claim, "supported" if ok else "not supported", "consistency + independent recomputation",
                       quote_found=found, amounts_claimed=value["amounts"], amounts_parsed_from_quote=parsed)

    raise ValueError("unknown claim kind %r" % kind)


def _location_field(system, job):
    if system == "greenhouse":
        return (job.get("location") or {}).get("name")
    if system == "lever":
        return (job.get("categories") or {}).get("location")
    return job.get("location")


def _remote_fields(system, job):
    """(the remote value from the first field, (second field, agrees) or None) -- PLAN.md section 5 (b)."""
    if system == "greenhouse":
        return "remote" in ((job.get("location") or {}).get("name") or "").lower(), None
    if system == "lever":
        primary = (job.get("workplaceType") or "").lower() == "remote"
        says_remote = "remote" in ((job.get("categories") or {}).get("location") or "").lower()
        # The location text naming "Remote" while workplaceType is not remote is a disagreement; a location
        # that does not mention remote says nothing either way.
        return primary, ("categories.location", not (says_remote and not primary))
    primary = bool(job.get("isRemote"))
    workplace = job.get("workplaceType")
    if workplace is None:
        return primary, None
    return primary, ("workplaceType", (workplace == "Remote") == primary)
