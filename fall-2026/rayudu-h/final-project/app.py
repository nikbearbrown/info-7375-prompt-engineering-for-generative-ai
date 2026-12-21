"""Fair Rate's web page. Local only:  streamlit run app.py

The page is one more person at the gates. Behind it are the same controller, the same two gates,
the same fingerprints and the same records in runs/<id>/ as `python -m fairrate check`
(see fairrate/webgates.py). .streamlit/config.toml keeps it on localhost with usage stats off.
"""
from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
from pathlib import Path

import streamlit as st

from fairrate import ROOT, model
from fairrate.cli import client_factory
from fairrate.controller import RUNS
from fairrate.gates import Decision, check_resumable, deferred_runs, purge_expired
from fairrate.policy import Policy, Refused
from fairrate.webgates import WebRun

st.set_page_config(page_title="Fair Rate", layout="wide")
st.title("Fair Rate")
st.caption("Local only. Nothing is sent to Claude until you approve Gate 1.")

S = st.session_state
TEST_BILLS = [ROOT / "bills" / "controlled" / "CF1.jpg"] + sorted((ROOT / "bills" / "practice").glob("P*.*"))


def start(bill: Path, live: bool, upload_dir: str | None = None, run_id: str | None = None) -> None:
    def cleanup(_w: WebRun) -> None:
        if upload_dir:                       # the uploaded file is deleted whatever the outcome
            shutil.rmtree(upload_dir, ignore_errors=True)
    S.web = WebRun(bill, client_factory(live, model.DEFAULT_MODEL), run_id=run_id, on_end=cleanup).start()
    S.images = {}


def bill_image(path: Path) -> bytes:
    """The bill as an image for Gate 2. A PDF's first page is rendered to a temp file, then deleted."""
    key = str(path)
    if key not in S.setdefault("images", {}):
        if path.suffix.lower() == ".pdf":
            tmp = tempfile.mkdtemp(prefix="fairrate-page-")
            try:
                subprocess.run(["pdftoppm", "-png", "-r", "80", "-f", "1", "-l", "1", str(path), f"{tmp}/page"],
                               check=True, capture_output=True)
                S.images[key] = next(Path(tmp).glob("page*.png")).read_bytes()
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        else:
            S.images[key] = path.read_bytes()
    return S.images[key]


def money(text: str) -> str:
    return text.replace("$", "\\$")          # Streamlit reads $...$ as math


def gate1(w: WebRun, ask) -> None:
    st.subheader("GATE 1: this exact text would be sent to Claude (account, name, address masked)")
    st.code(ask.masked, language=None, height=320)
    st.caption(f"fingerprint {ask.fp[:16]}")
    a, r, d = st.columns(3)
    choice = None
    if a.button("Approve", key=f"g1a{ask.fp}", type="primary"):
        choice = "approve"
    if r.button("Refuse", key=f"g1r{ask.fp}"):
        choice = "refuse"
    if d.button("Defer (up to 12 hours)", key=f"g1d{ask.fp}"):
        choice = "defer"
    if choice:
        w.answer(ask.fp, Decision(choice, "person"))
        st.rerun()


def gate2(w: WebRun, ask) -> None:
    view = ask.view
    st.subheader("GATE 2: check each number against the bill image")
    flagged = view["flagged"]
    rows = [{"field": n, "value": f["value"], "quote": f["quote"],
             "flagged": "⚠" if (n in flagged or "quotes" in flagged) else ""} for n, f in view["fields"].items()]
    left, right = st.columns([3, 2])
    with left:
        st.dataframe(rows, hide_index=True)
        st.caption(f"fingerprint {ask.fp[:16]}")
        names = list(view["fields"])
        first = next((n for n in flagged if n in names), names[0])
        fc1, fc2, fc3 = st.columns([2, 2, 1], vertical_alignment="bottom")
        field = fc1.selectbox("Fix a field", names, index=names.index(first), key=f"g2f{ask.fp}")
        value = fc2.text_input("Correct value", key=f"g2v{ask.fp}")
        if fc3.button("Fix", key=f"g2x{ask.fp}"):
            if value.strip():
                w.answer(ask.fp, Decision("fix", "person", field, value.strip()))
                st.rerun()
            st.warning("Type the correct value first.")
        a, r, d = st.columns(3)
        choice = None
        if a.button("Approve", key=f"g2a{ask.fp}", type="primary"):
            choice = "approve"
        if r.button("Refuse", key=f"g2r{ask.fp}"):
            choice = "refuse"
        if d.button("Defer (up to 12 hours)", key=f"g2d{ask.fp}"):
            choice = "defer"
        if choice:
            w.answer(ask.fp, Decision(choice, "person"))
            st.rerun()
    with right:
        st.image(bill_image(ask.bill), caption="the bill", width="stretch")


def result(w: WebRun) -> None:
    if w.error:
        st.error(f"The run hit an error: {w.error}")
    else:
        r = w.result
        st.subheader(r.outcome.upper())
        if r.detail:
            st.write(money(r.detail))
        if r.answer:
            st.markdown(money(r.answer))
        st.caption(money(f"model calls {r.calls} · {r.seconds}s (gates not counted) · cost ${r.cost_usd} · "
                         f"records in runs/{r.run_id}/"))
    if st.button("Check another bill", type="primary"):
        del S["web"]
        st.rerun()


w: WebRun | None = S.get("web")
busy = w is not None and (w.alive or w.pending is not None)

if not busy and w is None:
    source = st.radio("Bill", ["A made-up test bill", "Upload my bill"], horizontal=True)
    if source == "A made-up test bill":
        pick = st.selectbox("Test bill", TEST_BILLS, format_func=lambda p: f"{p.parent.name}/{p.name}")
        upload = None
    else:
        upload = st.file_uploader("Your bill (PDF, JPG or PNG). It is deleted when the run ends.",
                                  type=["pdf", "jpg", "jpeg", "png"])
        pick = None
    live = st.checkbox("live (uses your key; saved answers are used first)", value=False,
                       help="Off: only saved model answers are used, and a bill without one ends can't verify. "
                            "An uploaded bill needs live.")
    if st.button("Check this bill", type="primary"):
        if pick is not None:
            start(pick, live)
            st.rerun()
        elif upload is not None:
            tmp = tempfile.mkdtemp(prefix="fairrate-upload-")
            path = Path(tmp) / ("bill" + Path(upload.name).suffix.lower())
            path.write_bytes(upload.getvalue())
            start(path, live, upload_dir=tmp)
            st.rerun()
        else:
            st.warning("Choose a bill first.")

    with st.expander("Deferred runs (kept 12 hours)"):
        purge_expired(RUNS)
        waiting = deferred_runs(RUNS)
        if not waiting:
            st.write("None.")
        for d in waiting:
            c1, c2 = st.columns([4, 1])
            c1.write(f"{d['run_id']} · deferred at {d['gate']} · time left {d['time_left']}")
            if c2.button("Resume", key=f"resume{d['run_id']}"):
                try:
                    check_resumable(RUNS, d["run_id"], Policy(RUNS / d["run_id"]))
                except Refused as e:
                    st.error(f"Refused: {e}")
                else:
                    start(next((RUNS / d["run_id"]).glob("bill.*")), live, run_id=d["run_id"])
                    st.rerun()
elif w is not None:
    ask = w.pending
    if ask is not None and ask.gate == "gate1":
        gate1(w, ask)
    elif ask is not None and ask.gate == "gate2":
        gate2(w, ask)
    elif w.alive:
        st.info("Working… (reading the bill, asking Claude, or checking)")
        time.sleep(0.4)
        st.rerun()
    else:
        result(w)
