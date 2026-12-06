import sys, json
for line in sys.stdin:
    try: d = json.loads(line)
    except ValueError: continue
    if d.get("type") == "system":
        print("tools:", d.get("tools"))
        print("mcp_servers:", [(s.get("name"), s.get("status")) for s in d.get("mcp_servers", [])])
        break
