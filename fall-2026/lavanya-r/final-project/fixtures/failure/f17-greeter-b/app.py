import json
import sys

path = sys.argv[sys.argv.index("--config") + 1]
with open(path) as f:
    cfg = json.load(f)

print(f"Hello, {cfg['name']}!")
