"""gateway: the public entry point. Forwards to api, retrying up to GATEWAY_RETRIES times."""
import os

import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from logsetup import setup

log = setup("gateway")
API_URL = os.getenv("API_URL", "http://api:8000")
RETRIES = int(os.getenv("GATEWAY_RETRIES", "1"))
TIMEOUT_S = float(os.getenv("GATEWAY_TIMEOUT_S", "3"))
app = FastAPI()


@app.get("/health")
def health():
    return {"ok": True}


@app.api_route("/{path:path}", methods=["GET", "POST"])
def forward(path: str, request: Request):
    route = f"{request.method} /{path}"
    last = None
    for attempt in range(1, RETRIES + 1):
        try:
            r = httpx.request(request.method, f"{API_URL}/{path}", timeout=TIMEOUT_S)
        except httpx.TimeoutException:
            last = 504
            log.warning(f"upstream api timed out for {route} (attempt {attempt}/{RETRIES})")
            continue
        except httpx.HTTPError:
            last = 502
            log.warning(f"upstream api unreachable for {route} (attempt {attempt}/{RETRIES})")
            continue
        if r.status_code >= 500:
            last = 502
            log.warning(f"upstream api returned {r.status_code} for {route} (attempt {attempt}/{RETRIES})")
            continue
        log.info(f"{route} -> {r.status_code}")
        return JSONResponse(r.json(), status_code=r.status_code)
    name = "504 Gateway Timeout" if last == 504 else "502 Bad Gateway"
    log.error(f"{route} -> {name} after {RETRIES} attempt(s)")
    return JSONResponse({"error": name}, status_code=last)
