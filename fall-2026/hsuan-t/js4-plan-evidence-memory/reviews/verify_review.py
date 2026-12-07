"""Recompute the JS4 review counts from the saved capture without running the agent."""

from collections import Counter
import json
from pathlib import Path
import sys

# Run directly from reviews/ without installing the repo or creating bytecode files.
sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from job_agent.common.paths import Paths
from job_agent.inputs import load_criteria
from job_agent.judges.rule import judge
from job_agent.judges.verdict import RELEVANT
from job_agent.judges.words import salaries_in, strip_html
from job_agent.loop.budget import LIMITS
from job_agent.loop.runner import MAX_ATTEMPTS
from job_agent.watch.boards import ashby, greenhouse

CAPTURE = "2026-11-08T234257Z"


def main():
    """Match kept IDs to raw rows so Ashby field counts bypass the adapter."""
    paths = Paths(repo=REPO)
    criteria = load_criteria(paths.default_resume, paths.default_profile, paths)
    trace_file = paths.run(CAPTURE) / "trace.jsonl"
    trace_rows = (json.loads(line) for line in trace_file.read_text().splitlines())
    traced = {row["board"]: row["fetched"] for row in trace_rows if row["event"] == "board_end"}

    print(f"Raw inputs: evidence/raw/{CAPTURE}/{{stripe,openai}}_content.json")
    print("Rule: FILTER v2.1, Aarav Patel resume and profile, repo aliases and sponsorship phrases")
    total = 0
    for board, adapter in (("stripe", greenhouse), ("openai", ashby)):
        body = (paths.raw(CAPTURE) / f"{board}_content.json").read_bytes()
        payload = json.loads(body)
        jobs = payload["jobs"]
        total += len(jobs)
        kept = [
            posting for posting in adapter.parse(body)
            if judge(posting, criteria).verdict["verdict"] == RELEVANT
        ]
        print(f"{board}: kept {len(kept)} of {len(jobs)} raw jobs")
        with_salary = sum(bool(salaries_in(strip_html(posting.content))) for posting in kept)
        print(f"{board}: kept with salary in text {with_salary}/{len(kept)}")
        print(f"{board}: raw len(jobs)={len(jobs)}; trace fetched={traced[board]}")
        if board == "stripe":
            print(f"stripe: Greenhouse meta.total={payload['meta']['total']}; len(jobs)={len(jobs)}")
        else:
            kept_ids = {posting.id for posting in kept}
            for label, rows in (("all", jobs), ("kept", [job for job in jobs if job["id"] in kept_ids])):
                counts = Counter(
                    (job.get("isRemote", "<absent>"), job.get("workplaceType", "<absent>")) for job in rows
                )
                print(f"openai {label}: (isRemote, workplaceType) counts")
                for fields, count in sorted(counts.items(), key=lambda item: repr(item[0])):
                    print(f"  {fields!r}: {count}")
            print(f"openai: compensation key present in {sum('compensation' in job for job in jobs)}/{len(jobs)}")
    print(f"Both boards: {total} raw jobs")
    print(f"v1 request math: {LIMITS.requests} - 2 initial fetches = {LIMITS.requests - 2} slots")
    print(f"v1 request math: 4 kept details + 5 sample details = {4 + 5} slots needed")
    print(f"Request slots after two boards use every attempt: {LIMITS.requests - 2 * MAX_ATTEMPTS}")


if __name__ == "__main__":
    main()
