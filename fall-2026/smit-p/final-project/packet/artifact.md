# Artifact

## Executive summary

The archive contains the backend, web app, MCP servers, test inputs and saved evidence. Start with the rules planner. It needs no paid keys, but live city searches still need internet access.

## Run from the extracted Waypoint folder

Use two terminals in the folder containing `backend` and `frontend`. These commands use macOS or Linux. The December 20 clean install used Python 3.14.5 and Node 22.16.0. See [first-time setup](../README.md) for installation help.

**Terminal 1** starts the API. Leave it running.

```bash
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests
WAYPOINT_ENGINE=rules WAYPOINT_FAULT='' SERPAPI_KEY='' TICKETMASTER_API_KEY='' .venv/bin/uvicorn waypoint.api:app --host 127.0.0.1 --port 8000
```

**Terminal 2** starts the web app.

```bash
cd frontend
npm ci
npm run dev -- --hostname 127.0.0.1 --port 3000
```

1. Open [health](http://127.0.0.1:8000/api/health) and check that `ok` is true. Open [Waypoint](http://127.0.0.1:3000).
2. Plan Boston to Los Angeles for four future days, two travelers and $2,500. Prices and stops depend on the sources available that day.
3. Select “make day 2 more relaxed” and click **Propose change**. Compare all days and both known totals. If there’s nothing to remove, try a busier trip.
4. Enter a name and choose **Refuse** to keep the original plan or **Approve** to apply the checked edit. Look for the result in history. Use the same browser session throughout.
5. Press Control-C in each terminal to stop. The local decision log persists. See [data boundary](data-boundary.md).

## Repeat the failure without provider calls

From the root, after installation, run the following in a separate terminal.

```bash
cd backend
PYTHONPATH=.:tests .venv/bin/python ../evidence/day2-check.py
```

Expect zero gates on rejection and one gate on retry. Both saved versions should be 1. This uses a synthetic trip. The [browser evidence](evidence.md) describes a separate live run.

[Optional keys and Docker](../README.md) · [MCP setup](../mcp/README.md) · [Tester feedback](../STRANGER-RUN.md) · [Demo link and recording details](../DEMO.md)

---

Chapter 15 · 8 of 10 · Next → [Audit note](audit-note.md)
