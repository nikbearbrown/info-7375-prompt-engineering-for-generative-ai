"""Shared test helpers. Every posting and memory file built here is CONSTRUCTED for a test,
in a temporary folder. Nothing here reads the real memory/ folder or the network."""
import contextlib
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import shared_memory as SM  # noqa: E402


@contextlib.contextmanager
def temp_memory():
    """A temporary memory folder holding a CONSTRUCTED postings store at version 1."""
    with tempfile.TemporaryDirectory() as d:
        store = SM.Store(Path(d), "postings", "postings")
        store.create_version_1({"boards": {}, "postings": {}}, who="test")
        yield store


def greenhouse_job(i, title="Data Engineer", location="San Francisco, CA", content=None):
    content = content if content is not None else (
        "&lt;p&gt;Build data pipelines in Python.&lt;/p&gt;&lt;div class=&quot;pay-range&quot;&gt;"
        "&lt;span&gt;$150,000&lt;/span&gt;&lt;span class=&quot;divider&quot;&gt;&amp;mdash;&lt;/span&gt;"
        "&lt;span&gt;$200,000 USD&lt;/span&gt;&lt;/div&gt;&lt;p&gt;Visa sponsorship: We do sponsor visas!&lt;/p&gt;")
    return {"id": i, "title": title, "location": {"name": location}, "absolute_url": f"https://example.invalid/{i}",
            "content": content}


def ashby_job(i, title="Applied AI Engineer", location="San Francisco", remote=True, workplace="Hybrid",
              pay="$200K – $250K • Offers Equity", html="<p>Build agents in Python.</p>"):
    return {"id": i, "title": title, "location": location, "secondaryLocations": [], "isRemote": remote,
            "workplaceType": workplace, "jobUrl": f"https://example.invalid/{i}", "descriptionHtml": html,
            "compensation": {"compensationTierSummary": pay}}


def listing(jobs):
    return json.dumps({"jobs": jobs}).encode("utf-8")
