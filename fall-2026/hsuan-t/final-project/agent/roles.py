"""Fill a profile's target_roles from the role catalog (D23).

Why: strict step 1 (D22) only keeps titles the user wrote, but nobody, native speaker or not, knows
every title a kind of work goes by. The user picks groups ("backend"); this copies the group's
titles into target_roles; the user then reviews the list and deletes or adds titles by hand.
Titles already in target_roles are kept, so a user's own additions are never lost.

Run:  python -m agent.roles personas/aarav-patel.profile.json            (show groups and current list)
      python -m agent.roles personas/aarav-patel.profile.json --add backend "devops and sre"
"""

import argparse
import json
from pathlib import Path

from .titles import load_catalog


def expand(current: list[str], groups: list[str], catalog: dict[str, list[str]]) -> list[str]:
    unknown = [g for g in groups if g not in catalog]
    if unknown:
        raise SystemExit(f"unknown group(s): {unknown}; known: {sorted(catalog)}")
    out = list(current)
    for g in groups:
        out += [t for t in catalog[g] if t not in out]
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("profile")
    ap.add_argument("--add", nargs="*", default=[], help="catalog groups to copy into target_roles")
    a = ap.parse_args()
    path, catalog = Path(a.profile), load_catalog()
    profile = json.loads(path.read_text())
    if a.add:
        profile["target_role_groups"] = sorted(set(profile.get("target_role_groups", [])) | set(a.add))
        profile["target_roles"] = expand(profile.get("target_roles", []), a.add, catalog)
        path.write_text(json.dumps(profile, indent=2, ensure_ascii=False) + "\n")
    print("groups:", ", ".join(sorted(catalog)))
    print("chosen:", ", ".join(profile.get("target_role_groups", [])) or "(none)")
    print("target_roles (review, then delete or add by hand):")
    for t in profile.get("target_roles", []):
        print("  -", t)


if __name__ == "__main__":
    main()
