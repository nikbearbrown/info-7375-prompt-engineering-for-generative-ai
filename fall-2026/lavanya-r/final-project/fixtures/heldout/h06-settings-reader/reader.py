import json

with open("settings.json") as f:
    settings = json.load(f)

print(f"Theme: {settings['theme']}")
