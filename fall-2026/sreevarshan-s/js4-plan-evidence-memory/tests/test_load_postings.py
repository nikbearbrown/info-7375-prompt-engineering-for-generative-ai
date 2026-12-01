import hashlib
import json
import socket

import pytest

from js4 import load_postings as lp
from js4.load_postings import InputError, load, load_filter_results, load_raw


# ---------- helpers ----------

def write(path, obj):
    path.write_text(json.dumps(obj) if not isinstance(obj, str) else obj, encoding="utf-8")
    return path


def frow(id_, title, passed=True):
    return {"id": id_, "title": title, "passed": passed, "reason": "x"}


def gh_job(id_, title, url="https://example.com/job?gh_jid=1"):
    return {"id": id_, "title": title, "absolute_url": url}


def lever_job(id_, text, url="https://jobs.lever.co/acme/abc"):
    return {"id": id_, "text": text, "hostedUrl": url}


@pytest.fixture
def files(tmp_path):
    """A small valid setup: one Greenhouse company, one Lever company."""
    fr = write(tmp_path / "filter_results.json", {
        "gh": [frow(101, "Engineer A"), frow(102, "Sales", passed=False), frow(103, "Engineer B")],
        "lv": [frow("u-1", "Data Engineer")],
    })
    gh = write(tmp_path / "gh.json", {"jobs": [gh_job(101, "Engineer A"), gh_job(102, "Sales"),
                                               gh_job(103, "Engineer B")], "meta": {}})
    lv = write(tmp_path / "lv.json", [lever_job("u-1", "Data Engineer")])
    sources = {"gh": ("greenhouse", gh), "lv": ("lever", lv)}
    return tmp_path, fr, sources


def codes(excluded):
    return [(e.id, e.reason) for e in excluded]


# ---------- happy path ----------

def test_joins_passed_postings_only(files):
    _, fr, sources = files
    result = load(fr, sources)
    assert [(p.company, p.id, p.url) for p in result.postings] == [
        ("gh", "101", "https://example.com/job?gh_jid=1"),
        ("gh", "103", "https://example.com/job?gh_jid=1"),
        ("lv", "u-1", "https://jobs.lever.co/acme/abc"),
    ]
    assert result.excluded == []


def test_int_and_string_ids_join_as_strings(tmp_path):
    fr = write(tmp_path / "f.json", {"gh": [frow("101", "A")]})
    gh = write(tmp_path / "g.json", {"jobs": [gh_job(101, "A")]})
    result = load(fr, {"gh": ("greenhouse", gh)})
    assert [p.id for p in result.postings] == ["101"]


# ---------- missing ids ----------

def test_passed_id_missing_from_raw_is_excluded_not_fatal(files):
    tmp, fr, sources = files
    write(sources["gh"][1], {"jobs": [gh_job(101, "Engineer A")]})  # 103 gone
    result = load(fr, sources)
    assert [p.id for p in result.postings] == ["101", "u-1"]
    assert codes(result.excluded) == [("103", "url_missing")]
    assert "not found" in result.excluded[0].detail


def test_missing_id_field_in_filter_record_is_unsupported(tmp_path):
    fr = write(tmp_path / "f.json", {"gh": [{"title": "A", "passed": True}]})
    with pytest.raises(InputError) as exc:
        load_filter_results(fr)
    assert exc.value.code == "unsupported_format"


def test_missing_id_field_in_raw_record_is_unsupported(tmp_path):
    gh = write(tmp_path / "g.json", {"jobs": [{"title": "A"}]})
    with pytest.raises(InputError) as exc:
        load_raw(gh, "greenhouse")
    assert exc.value.code == "unsupported_format"


@pytest.mark.parametrize("bad_id", [None, "", True, 1.5, [1]])
def test_invalid_id_values_are_unsupported(tmp_path, bad_id):
    fr = write(tmp_path / "f.json", {"gh": [frow(bad_id, "A")]})
    with pytest.raises(InputError) as exc:
        load_filter_results(fr)
    assert exc.value.code == "unsupported_format"


# ---------- duplicate ids ----------

def test_duplicate_id_in_filter_results_stops(tmp_path):
    fr = write(tmp_path / "f.json", {"gh": [frow(101, "A"), frow(101, "A", passed=False)]})
    with pytest.raises(InputError) as exc:
        load_filter_results(fr)
    assert exc.value.code == "duplicate_id"


def test_duplicate_id_int_vs_string_counts_as_duplicate(tmp_path):
    fr = write(tmp_path / "f.json", {"gh": [frow(101, "A"), frow("101", "A")]})
    with pytest.raises(InputError) as exc:
        load_filter_results(fr)
    assert exc.value.code == "duplicate_id"


def test_duplicate_id_in_raw_stops(files):
    _, fr, sources = files
    write(sources["gh"][1], {"jobs": [gh_job(101, "Engineer A"), gh_job(101, "Engineer A"),
                                      gh_job(103, "Engineer B")]})
    with pytest.raises(InputError) as exc:
        load(fr, sources)
    assert exc.value.code == "duplicate_id"


def test_same_id_in_two_companies_is_allowed(tmp_path):
    fr = write(tmp_path / "f.json", {"a": [frow(1, "X")], "b": [frow(1, "Y")]})
    a = write(tmp_path / "a.json", {"jobs": [gh_job(1, "X")]})
    b = write(tmp_path / "b.json", {"jobs": [gh_job(1, "Y")]})
    result = load(fr, {"a": ("greenhouse", a), "b": ("greenhouse", b)})
    assert [(p.company, p.id) for p in result.postings] == [("a", "1"), ("b", "1")]


# ---------- missing urls ----------

@pytest.mark.parametrize("url", [None, "", "http://example.com/job", "not a url", "https://", 42])
def test_bad_or_missing_greenhouse_url_is_excluded(tmp_path, url):
    fr = write(tmp_path / "f.json", {"gh": [frow(1, "A")]})
    job = {"id": 1, "title": "A"}
    if url is not None:
        job["absolute_url"] = url
    gh = write(tmp_path / "g.json", {"jobs": [job]})
    result = load(fr, {"gh": ("greenhouse", gh)})
    assert result.postings == []
    assert codes(result.excluded) == [("1", "url_missing")]


def test_lever_uses_hostedurl_not_applyurl(tmp_path):
    fr = write(tmp_path / "f.json", {"lv": [frow("u", "A")]})
    lv = write(tmp_path / "l.json", [{"id": "u", "text": "A", "applyUrl": "https://jobs.lever.co/x/u/apply"}])
    result = load(fr, {"lv": ("lever", lv)})
    assert codes(result.excluded) == [("u", "url_missing")]


# ---------- title mismatch ----------

def test_title_mismatch_is_excluded(files):
    _, fr, sources = files
    write(sources["gh"][1], {"jobs": [gh_job(101, "Engineer A"), gh_job(103, "Something Else")]})
    result = load(fr, sources)
    assert codes(result.excluded) == [("103", "title_mismatch")]


# ---------- unsupported input formats ----------

@pytest.mark.parametrize("content", [
    [],                                   # top level is a list
    {"gh": {"id": 1}},                    # company value is not a list
    {"gh": ["not a record"]},             # record is not an object
    {"gh": [frow(1, "A", passed="yes")]}, # passed is not a bool
    {"gh": [frow(1, None)]},              # title is not a string
    "{not json",                          # not JSON
])
def test_unsupported_filter_results(tmp_path, content):
    fr = write(tmp_path / "f.json", content)
    with pytest.raises(InputError) as exc:
        load_filter_results(fr)
    assert exc.value.code == "unsupported_format"


@pytest.mark.parametrize("ats,content", [
    ("greenhouse", [gh_job(1, "A")]),            # Greenhouse must be {"jobs": [...]}
    ("greenhouse", {"postings": []}),            # no jobs key
    ("greenhouse", {"jobs": "nope"}),            # jobs not a list
    ("lever", {"jobs": [lever_job("u", "A")]}),  # Lever must be a top-level list
    ("lever", "[broken"),                        # not JSON
])
def test_unsupported_raw_files(tmp_path, ats, content):
    raw = write(tmp_path / "r.json", content)
    with pytest.raises(InputError) as exc:
        load_raw(raw, ats)
    assert exc.value.code == "unsupported_format"


def test_unknown_ats_is_unsupported(tmp_path):
    raw = write(tmp_path / "r.json", [])
    with pytest.raises(InputError) as exc:
        load_raw(raw, "workday")
    assert exc.value.code == "unsupported_format"


def test_company_without_configured_source_is_unsupported(files):
    _, fr, sources = files
    del sources["lv"]
    with pytest.raises(InputError) as exc:
        load(fr, sources)
    assert exc.value.code == "unsupported_format"


# ---------- missing files ----------

def test_missing_filter_results_is_missing_input(tmp_path):
    with pytest.raises(InputError) as exc:
        load(tmp_path / "nope.json", {})
    assert exc.value.code == "missing_input"


def test_missing_raw_file_is_missing_input(files):
    tmp, fr, sources = files
    sources["gh"] = ("greenhouse", tmp / "gone.json")
    with pytest.raises(InputError) as exc:
        load(fr, sources)
    assert exc.value.code == "missing_input"


# ---------- real JS3 / JS2 data (read only, no network) ----------

REAL_FILES = [lp.FILTER_RESULTS] + [path for _, path in lp.SOURCES.values()]
real_data = pytest.mark.skipif(not all(p.exists() for p in REAL_FILES),
                               reason="JS3/JS2 data not present on this machine")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def no_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise AssertionError("Phase 1 must not open network connections")
    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@real_data
def test_real_data_loads_47_with_https_urls(no_network):
    result = load()
    assert result.excluded == []
    assert len(result.postings) == 47
    by_company = {}
    for p in result.postings:
        by_company[p.company] = by_company.get(p.company, 0) + 1
        assert p.url.startswith("https://")
    assert by_company == {"databricks": 14, "stripe": 19, "spotify": 14}
    assert len({(p.company, p.id) for p in result.postings}) == 47


@real_data
def test_real_data_files_are_not_modified(no_network):
    before = {p: (digest(p), p.stat().st_mtime_ns) for p in REAL_FILES}
    load()
    after = {p: (digest(p), p.stat().st_mtime_ns) for p in REAL_FILES}
    assert before == after
