"""Claim extraction (PLAN §8 producer side). Real records where they exist; constructed ones are marked."""
import gzip
import json

from tests.helpers import REAL, ROOT, ashby_job, gh_job

from js4 import claims  # noqa: E402

S50_ID = "85947779-6b87-466a-98bc-30a640448c28"


def real_job(capture, jid):
    data = json.loads(gzip.decompress((ROOT / REAL[capture]).read_bytes()))
    return next(j for j in data["jobs"] if str(j["id"]) == str(jid))


def test_s50_workplace_signals_conflict():
    w = claims.workplace("ashby", real_job("nov10_notion", S50_ID))
    assert w["value"] == "conflicting"
    cats = {(s["source"], s["category"]) for s in w["signals"]}
    assert ("field:isRemote", "remote") in cats and ("field:workplaceType", "hybrid") in cats
    assert any(s["category"] == "onsite" and "#LI-Onsite" in s["quote"] for s in w["signals"])


def test_s50_pay_keeps_its_condition():
    p = claims.pay("ashby", real_job("nov10_notion", S50_ID))
    assert [(r["low"], r["high"]) for r in p] == [(130000, 150000)]
    assert "San Francisco and New York" in p[0]["quote"]


def test_s50_has_no_work_authorization_statement():
    a = claims.work_authorization("ashby", real_job("nov10_notion", S50_ID))
    assert a["value"] == "no statement found by this scan" and a["quotes"] == []


def test_s50_location_and_secondary_locations():
    loc = claims.location("ashby", real_job("nov10_notion", S50_ID))
    assert loc == {"location": "San Francisco, California", "secondary": []}


def test_sponsor_false_friends_are_not_authorization_statements():  # constructed
    job = gh_job(1, content="&lt;p&gt;Partner with executive sponsors. Win C-suite-sponsored deals.&lt;/p&gt;")
    assert claims.work_authorization("greenhouse", job)["value"] == "no statement found by this scan"


def test_authorization_statement_is_quoted_verbatim():  # constructed
    job = ashby_job("a", descriptionHtml="<p>We are unable to sponsor visas for this role. Apply now.</p>")
    a = claims.work_authorization("ashby", job)
    assert a["value"] == "statement found" and a["quotes"] == ["We are unable to sponsor visas for this role."]


def test_greenhouse_pay_zones_each_with_condition():
    p = claims.pay("greenhouse", real_job("nov10_dbx", 6865704002))
    pairs = [(r["low"], r["high"]) for r in p]
    assert (145000, 155000) in pairs and (137750, 147450) in pairs
    assert all("Pay Range" in r["quote"] for r in p)


def test_text_rendering_is_the_inherited_one():
    job = gh_job(1, content="&lt;p&gt;A&amp;nbsp;B&lt;/p&gt;&lt;script&gt;x&lt;/script&gt;")
    assert claims.render_text("greenhouse", job) == "A B"
