"""payments: a stand-in for an external card processor. PAYMENTS_MODE = ok | error500 | slow."""
import os
import time

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from logsetup import setup

log = setup("payments")
MODE = os.getenv("PAYMENTS_MODE", "ok")
app = FastAPI()


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/charge")
def charge():
    if MODE == "error500":
        log.error("charge failed: card processor returned 503 Service Unavailable")
        return JSONResponse({"error": "processor unavailable"}, status_code=500)
    if MODE == "slow":
        time.sleep(5)
        log.warning("charge ok but slow: card processor took 5.0 s")
        return {"ok": True}
    log.info("charge ok")
    return {"ok": True}
