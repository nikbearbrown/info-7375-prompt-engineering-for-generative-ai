"""Open every link in the JS5 documents and confirm it says what the link claims.

python3 tools/check_links.py [--github]

The documents checked are README.md, APPROVAL.md, REGISTER.md, CONTROLLED-FAILURE.md, CLAIMS.md,
SOURCES.md, FRICTIONAL.md and packet/*.md. For each link:

- a file in this folder: it must exist. A "#section" must match a heading in that file, made into an
  anchor the way GitHub does it;
- a GitHub link pinned to a commit of the fork: the commit and path must exist in this repository's
  objects (`git cat-file -e`). With --github, the path is also fetched from GitHub's API through `gh`;
- the course pull request: with --github, GitHub's API must name this branch as its head.

It then confirms content for the links listed in EXPECT: the target must contain the phrase the link's
text relies on. Every other link is reported as opened (its target exists), not as confirmed. Exit 0
only when no link is broken and every expectation holds. Written by Claude Code on 2026-12-13."""
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ["README.md", "APPROVAL.md", "REGISTER.md", "CONTROLLED-FAILURE.md", "CLAIMS.md", "SOURCES.md",
        "FRICTIONAL.md", "CLAUDE-CODE-LOG.md"] + sorted(str(p.relative_to(ROOT)) for p in (ROOT / "packet").glob("*.md"))
LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]+)\)")
GH_RE = re.compile(r"^https://github\.com/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/"
                   r"(?:blob|tree)/([0-9a-f]{40})/(.+?)(?:#.*)?$")
# target (as resolved) -> a phrase the target must contain for the link's claim to hold
EXPECT = {
    "js1-contract-and-watch/CONTRACT.md": "## 1. Persona",
    "js2-loop-tools-diff/GATE.md": "## 6. Permission policy",
    "js4-plan-evidence-memory/PLAN.md": "## 10. Premortem",
    "js4-plan-evidence-memory/EVIDENCE.md": "the tool evidence matrix",
    "js4-plan-evidence-memory/MEMORY.md": "notes",
    "inputs/answers-round1-2026-12-13.md": "I expect the agent might use the same approval twice",
    "evidence/js5/fingerprint-demo-2026-12-13.json": "\"status\": \"INVALID\"",
    "evidence/js5/refuse-demo-2026-12-13.json": "\"status\": \"REFUSED\"",
    "evidence/js5/case14-real-expiry-2026-12-13.txt": "\"status\": \"DEFERRED\"",
    "evidence/js5/deferral-case-E5-2026-12-13.json": "\"outcome\": \"escalate\"",
    "evidence/js5/controlled-failure/real-check.txt": "8 of 8 checks passed",
    "evidence/js5/controlled-failure/w3-check-before-recovery.txt": "5 of 8 checks passed",
    "evidence/js5/controlled-failure/w3-check-after-recovery.txt": "6 of 8 checks passed",
    "evidence/js5/evalset-20261213T083154Z.md": "before 2 of 8, after 8 of 8",
    "evidence/js5/tests-after-code-2026-12-13.txt": "Ran 361 tests",
    "evidence/js5/tests-before-code-2026-12-13.txt": "ModuleNotFoundError",
    "evidence/js5/cleanup-dry-run-2026-12-13.json": "\"kept_undated\"",
    "evidence/js5/decide-attempts-2026-12-13.md": "Recorded decision d-20261214T004233Z-4c91d50b-3d72fa",
    "tracker/alex-morgan.jsonl": "d-20261214T004233Z-4c91d50b-3d72fa",
    "gate/review/20261213-day4-LIVE-4c91d50b32ba.md": "Offered: 2 posting(s)",
    "runs/20261213-day4-LIVE/report.md": "20261213-day4-LIVE",
    "plan/APPROVED.json": "sha256_budget_table",
}


def anchor(heading):
    a = heading.strip().lower()
    a = re.sub(r"[^\w\- ]", "", a)
    return a.replace(" ", "-")


def headings(text):
    return {anchor(m.group(1)) for m in re.finditer(r"^#{1,6}\s+(.+?)\s*$", text, re.M)}


def git_text(commit, path):
    out = subprocess.run(["git", "show", f"{commit}:{path}"], cwd=ROOT, capture_output=True)
    return out.stdout.decode("utf-8", "replace") if out.returncode == 0 else None


def git_tree_exists(commit, path):
    return subprocess.run(["git", "cat-file", "-e", f"{commit}:{path}"], cwd=ROOT, capture_output=True).returncode == 0


def main(argv):
    use_github = "--github" in argv
    broken, opened, confirmed = [], 0, 0
    seen = set()
    for doc in DOCS:
        dpath = ROOT / doc
        if not dpath.exists():
            continue
        text = dpath.read_text(encoding="utf-8")
        for label, target in LINK_RE.findall(text):
            if target.startswith(("mailto:", "#")) and not target.startswith("#"):
                continue
            key = (doc, target)
            if key in seen:
                continue
            seen.add(key)
            m = GH_RE.match(target)
            if m:
                commit, path = m.group(1), m.group(2).rstrip("/")
                if not git_tree_exists(commit, path):
                    broken.append(f"{doc}: {target} (not in commit {commit[:7]})")
                    continue
                if use_github:
                    api = subprocess.run(["gh", "api", f"repos/shreyashyadav1/info-7375-prompt-engineering-for-generative-ai/"
                                          f"contents/{path}?ref={commit}", "--silent"], capture_output=True)
                    if api.returncode != 0:
                        broken.append(f"{doc}: {target} (GitHub API did not return it)")
                        continue
                opened += 1
                for suffix, phrase in EXPECT.items():
                    if path.endswith(suffix):
                        body = git_text(commit, path) or ""
                        if phrase in body:
                            confirmed += 1
                        else:
                            broken.append(f"{doc}: {target} does not contain {phrase!r}")
                continue
            pr = re.match(r"^https://github\.com/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/pull/(\d+)$", target)
            if pr:
                # the course pull request: opened through GitHub's API with --github, otherwise counted as not opened
                if use_github:
                    api = subprocess.run(["gh", "api", f"repos/nikbearbrown/info-7375-prompt-engineering-for-generative-ai/"
                                          f"pulls/{pr.group(1)}", "--jq", ".head.ref"], capture_output=True, text=True)
                    if api.returncode != 0 or api.stdout.strip() != "shreyash-y/js5-gate-register-run":
                        broken.append(f"{doc}: {target} (not this branch's pull request)")
                        continue
                    opened += 1
                    confirmed += 1
                continue
            if target.startswith("http"):
                broken.append(f"{doc}: {target} (an unpinned web link; not checked)")
                continue
            file_part, _, frag = target.partition("#")
            tpath = (dpath.parent / file_part).resolve() if file_part else dpath
            if ROOT not in tpath.parents and tpath != ROOT:
                broken.append(f"{doc}: {target} points outside this folder")
                continue
            if not tpath.exists():
                broken.append(f"{doc}: {target} (missing)")
                continue
            if frag and tpath.is_file() and tpath.suffix == ".md" and frag not in headings(tpath.read_text(encoding="utf-8")):
                broken.append(f"{doc}: {target} (no heading #{frag})")
                continue
            opened += 1
            rel = str(tpath.relative_to(ROOT)) if tpath != ROOT else "."
            if rel in EXPECT:
                if tpath.is_file() and EXPECT[rel] in tpath.read_text(encoding="utf-8", errors="replace"):
                    confirmed += 1
                else:
                    broken.append(f"{doc}: {target} does not contain {EXPECT[rel]!r}")
    for b in broken:
        print("BROKEN  " + b)
    print(f"{opened} links opened, {confirmed} of them confirmed against the phrase their claim relies on, "
          f"{len(broken)} broken" + (" (GitHub API checked too)" if use_github else ""))
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
