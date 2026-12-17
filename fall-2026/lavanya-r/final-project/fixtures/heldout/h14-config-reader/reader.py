import json

with open("config.json") as f:
    cfg = json.load(f)

print(f"Port: {cfg['port']}")
