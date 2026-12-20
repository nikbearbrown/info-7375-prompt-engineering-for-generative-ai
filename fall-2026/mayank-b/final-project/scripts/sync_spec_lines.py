"""Point each frictional-run.json command at the README line that shows it (run after editing the README)."""
import json

spec = json.load(open("frictional-run.json"))
lines = [x.strip() for x in open("README.md").read().splitlines()]
for phase in ("setup", "run", "test"):
    for c in spec[phase]:
        c["source"] = f"README.md:{lines.index(c['cmd']) + 1}"
        print(c["source"], c["cmd"])
json.dump(spec, open("frictional-run.json", "w"), indent=2)
open("frictional-run.json", "a").write("\n")
