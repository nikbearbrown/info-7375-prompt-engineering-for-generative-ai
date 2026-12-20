import asyncio, json, sys, time
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

def text(r):
    return "".join(getattr(c, "text", "") for c in r.content)

async def main(py, cwd):
    params = StdioServerParameters(command=py, args=["-m", "sf.mcp_server"], cwd=cwd)
    async with stdio_client(params) as (rd, wr):
        async with ClientSession(rd, wr) as s:
            await s.initialize()
            tools = await s.list_tools()
            print("tools:", sorted(t.name for t in tools.tools))
            r = await s.call_tool("list_faults", {}); print("list_faults:", [f["id"] for f in json.loads(text(r))["faults"]])
            suite = [{"id": "payment_type_codes", "type": "accepted_values", "column": "payment_type", "values": [0,1,2,3,4,5,6]},
                     {"id": "vendor_codes", "type": "accepted_values", "column": "VendorID", "values": [1,2,6,7]}]
            r = await s.call_tool("score_suite", {"suite_json": json.dumps(suite)}); d = json.loads(text(r))
            print("score_suite:", d["dev_faults_caught"], "/", d["dev_faults_total"], "caught", d["caught"], "noisy", d["noisy_tests"])
            r = await s.call_tool("explain_fault", {"fault_id": "D04"}); d = json.loads(text(r))
            print("explain D04:", d["before"]["payment_type"], "->", d["after"]["payment_type"], "detectable", d["detectable"])
            r = await s.call_tool("explain_fault", {"fault_id": "H01"}); print("explain H01:", json.loads(text(r)))
            r = await s.call_tool("propose_suite", {"run_name": "e2e-" + time.strftime("%Y%m%d%H%M%S")}); d = json.loads(text(r))
            print("propose:", d["exit"], d["suite_size"], "tests", d["dev_faults_caught"], "dev caught; fp", d["fingerprint"][:12])
            print("  next:", d["next_for_a_person"])
            r = await s.call_tool("propose_suite", {"run_name": "../approvals"}); print("bad name:", json.loads(text(r)))
            try:
                r = await s.call_tool("approve", {}); print("approve call:", "is_error" , getattr(r, "is_error", None), text(r)[:120])
            except Exception as e:
                print("approve call raised:", type(e).__name__, str(e)[:120])

asyncio.run(main(sys.argv[1], sys.argv[2]))
