"""The committed bundle matches its manifest and the known hashes of the originals."""
import hashlib
import json
from pathlib import Path

from js5 import bundle_inputs as bi

REPO = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((REPO / "inputs" / "MANIFEST.json").read_text(encoding="utf-8"))
FILES = {f["bundled"]: f for f in MANIFEST["files"]}

# Full sha256 of each original, computed on 2026-12-07 and listed in APPROVAL.md section 0.
# Written here by hand so the test does not trust the manifest it is checking.
KNOWN_ORIGINALS = {
    "inputs/js3/filter_results_passed.json": "d29347ded722736f23b92278ee1fb1b60030684b2378814a2d08d9554a0fe3a3",
    "inputs/js3/scorer.py": "6f069bc75be1d9ea3e15d305a691dc3c7f9348e529e8220140cc89cb6cbdffee",
    "inputs/js3/claim_labels.json": "2dcc7b380df83d0f9d36042fb51c9e14c28fdfcb0ea590036d36f1c38dccc27c",
    "inputs/js2_raw/20261106T191045895303Z-greenhouse-databricks.json": "9d0adfcd3188b418efbc9aaadbfe820810a4e861eeeccd178109ec66d0135c57",
    "inputs/js2_raw/20261106T191046089299Z-greenhouse-stripe.json": "70f13f47ec1c26e8c9ca7454398382a20e3dd5060c448395b487dbb5e609bcf3",
    "inputs/js2_raw/20261106T191046946413Z-lever-spotify.json": "96d8afe3047653bf271ea31fc8d6b7ecd47547faec7f7ca73a48386070c03ca6",
    "inputs/js4/liveness_results.json": "28cb4a759e0405d8c43cc1ce6faae77611e5e227e2041e196f7d33056c0987b5",
}
# JS4's bundled files (eng_job_4/inputs/MANIFEST.json): JS5 re-derives the same bytes.
JS4_BUNDLED = {
    "inputs/js3/filter_results_passed.json": "f45519600a4526c2f6e5854148550a9c953b93eb528408c7235dbe940e87bf0c",
    "inputs/js3/scorer.py": "6f069bc75be1d9ea3e15d305a691dc3c7f9348e529e8220140cc89cb6cbdffee",
    "inputs/js2_raw/20261106T191045895303Z-greenhouse-databricks.json": "4ae5c5d53be864f7a192a13c0cefc9dfcee4a664144e982d9b2fb89a33d50ce5",
    "inputs/js2_raw/20261106T191046089299Z-greenhouse-stripe.json": "7bf2ff42a899c897677b33e20a31a2e05e8dc28e224c7fc422a8c69ae6d3ea87",
    "inputs/js2_raw/20261106T191046946413Z-lever-spotify.json": "0df5fc233d0ee0923b8e1a2a514be5fba0b45d2d062b89fcd574b5d6eac0fc80",
}


def _sha(path: str) -> str:
    return hashlib.sha256((REPO / path).read_bytes()).hexdigest()


def test_committed_bundle_verifies():
    assert bi.verify(REPO) == []


def test_manifest_lists_exactly_the_allowed_files():
    assert set(FILES) | {"inputs/MANIFEST.json"} == bi.ALLOWED_FILES
    on_disk = {p.relative_to(REPO).as_posix() for p in (REPO / "inputs").rglob("*") if p.is_file()}
    assert on_disk == bi.ALLOWED_FILES


def test_every_bundled_file_matches_its_manifest_hash_and_size():
    for path, f in FILES.items():
        data = (REPO / path).read_bytes()
        assert hashlib.sha256(data).hexdigest() == f["bundled_sha256"], path
        assert len(data) == f["bundled_bytes"], path


def test_manifest_original_hashes_match_the_known_originals():
    for path, sha in KNOWN_ORIGINALS.items():
        assert FILES[path]["original_sha256"] == sha, path


def test_every_file_has_provenance_and_derivation():
    for path, f in FILES.items():
        for k in ("original", "original_sha256", "original_bytes", "provenance", "derivation"):
            assert f[k], (path, k)
    assert MANIFEST["spec_version"] == bi.SPEC_VERSION
    assert MANIFEST["excluded"] == bi.EXCLUDED


def test_shared_files_are_byte_identical_to_js4_bundle():
    for path, sha in JS4_BUNDLED.items():
        assert _sha(path) == sha, path


def test_byte_copies_are_exact():
    assert _sha("inputs/js3/scorer.py") == KNOWN_ORIGINALS["inputs/js3/scorer.py"]
    assert _sha("inputs/js4/liveness_results.json") == KNOWN_ORIGINALS["inputs/js4/liveness_results.json"]


def test_tampered_byte_is_detected(real_bundle_copy):
    p = real_bundle_copy / "inputs/js4/liveness_results.json"
    data = bytearray(p.read_bytes())
    data[-3] ^= 0x01
    p.write_bytes(bytes(data))
    assert any("liveness_results.json: sha256 or size differs" in x for x in bi.verify(real_bundle_copy))


def test_unlisted_file_is_detected(real_bundle_copy):
    (real_bundle_copy / "inputs/js3/extra.json").write_text("{}", encoding="utf-8")
    problems = bi.verify(real_bundle_copy)
    assert "inputs/js3/extra.json: in inputs/ but not in the manifest" in problems
    assert "inputs/js3/extra.json: not an allowed bundled file" in problems


def test_deleted_file_is_detected(real_bundle_copy):
    (real_bundle_copy / "inputs/js3/claim_labels.json").unlink()
    problems = bi.verify(real_bundle_copy)
    assert "inputs/js3/claim_labels.json: listed in manifest but missing" in problems
