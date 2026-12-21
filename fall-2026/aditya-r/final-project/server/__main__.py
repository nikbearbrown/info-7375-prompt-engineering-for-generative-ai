"""Serve the DayThread API and dashboard on http://127.0.0.1:8765 (local only)."""

import os

import uvicorn

from server.app import create_app

if __name__ == "__main__":
    uvicorn.run(create_app(), host="127.0.0.1", port=int(os.environ.get("DAYTHREAD_PORT", "8765")),
                log_level="info")
