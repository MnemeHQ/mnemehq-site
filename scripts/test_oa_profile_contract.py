"""The site port of the OA publication gate must match the pinned Core contract."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oa_profile_contract as c  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
CONTRACT = REPO / "tests" / "open_architecture" / "contract"
VALID = CONTRACT / "valid"
SOURCE = CONTRACT / "source"
SHA = "0a5f1c7e0a5f1c7e0a5f1c7e0a5f1c7e0a5f1c7e"
REPO_NAME = "example/synthetic-architecture"
OTHER_SHA = "1" * 40

P0 = json.loads((VALID / "profile.json").read_bytes())
M0 = json.loads((VALID / "manifest.json").read_bytes())
PROFILE_SCHEMA = json.loads((CONTRACT / "schema" / "oa-profile.v0.schema.json").read_bytes())
MANIFEST_SCHEMA = json.loads((CONTRACT / "schema" / "oa-snapshot-manifest.v0.schema.json").read_bytes())


# -- helpers -------------------------------------------------------------------


def seal(p: dict[str, Any], m: dict[str, Any]) -> None:
    digest = c.profile_digest(p)
    m["profile_sha256"] = digest
    m["approval"]["approved_profile_sha256"] = digest
    m["snapshot_digest"] = c.manifest_digest(m)


def sealed(p_fn=None, m_fn=None) -> tuple[dict[str, Any], dict[str, Any]]:
    p, m = copy.deepcopy(P0), copy.deepcopy(M0)
    if p_fn:
        p_fn(p)
    if m_fn:
        m_fn(m)
    seal(p, m)
    return p, m


def write_bundle(root: Path, p: Any, m: Any, name: str = "bundle") -> Path:
    d = root / name
    d.mkdir(parents=True)
    (d / "profile.json").write_bytes(json.dumps(p, indent=2).encode("utf-8"))
    (d / "manifest.json").write_bytes(json.dumps(m, indent=2).encode("utf-8"))
    return d


def gate(tmp_path: Path, p: Any, m: Any, *, source: Path | None = SOURCE,
         allow_synthetic: bool = True) -> list[str]:
    reader = c.directory_source_reader(source) if source is not None else None
    return c.check_publishable(write_bundle(tmp_path, p, m), source_reader=reader,
                               allow_synthetic=allow_synthetic)


# -- contract parity -----------------------------------------------------------


def test_copied_valid_fixture_passes_the_site_gate():
    reader = c.directory_source_reader(SOURCE)
    assert c.check_publishable(VALID, source_reader=reader, allow_synthetic=True) == []


def test_recomputed_digests_equal_the_sealed_values():
    assert c.profile_digest(P0) == M0["profile_sha256"]
    assert M0["profile_sha256"].startswith("sha256:0f0d810b")
    assert c.manifest_digest(M0) == M0["snapshot_digest"]
    assert M0["snapshot_digest"].startswith("sha256:26d5f29d")


def test_every_evidence_span_hashes_to_its_pinned_value():
    reader = c.directory_source_reader(SOURCE)
    for ev in P0["evidence"]:
        raw = reader(ev["repository"], ev["commit_sha"], ev["path"])
        assert c.span_sha256(raw, ev["start_line"], ev["end_line"]) == ev["content_sha256"]


def test_canonical_json_matches_the_documented_form():
    value = {"b": [1, "é"], "a": None}
    assert c.canonical_json(value) == json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("ascii")
    with pytest.raises(ValueError):
        c.canonical_json({"x": float("nan")})


# -- pin integrity -------------------------------------------------------------


def test_every_copied_file_matches_pin_json():
    pin = json.loads((CONTRACT / "PIN.json").read_bytes())
    assert pin["core_repo"] == "MnemeHQ/mneme"
    assert pin["commit"] == "6a4bceb681aaf865964e049c98cb883d9c215743"
    pinned = {entry["path"] for entry in pin["files"]}
    on_disk = {
        p.relative_to(CONTRACT).as_posix()
        for p in CONTRACT.rglob("*")
        if p.is_file() and p.name not in {"PIN.json", ".gitattributes"}
    }
    assert pinned == on_disk
    for entry in pin["files"]:
        data = (CONTRACT / entry["path"]).read_bytes()
        assert hashlib.sha256(data).hexdigest() == entry["sha256"], entry["path"]
        assert b"\r" not in data, f"{entry['path']} was converted to CRLF"


def test_contract_copies_are_marked_binary_for_git():
    assert (CONTRACT / ".gitattributes").read_bytes() == b"* -text\n"


# -- schema parity: the hand-coded mirror equals the pinned schema JSON ----------


HANDLED_KEYWORDS = {
    "$schema", "$id", "title", "description", "type", "additionalProperties", "required",
    "properties", "$defs", "$ref", "const", "pattern", "items", "minItems", "uniqueItems",
    "minLength", "minimum", "enum", "anyOf", "if", "then", "else", "not", "format",
}


def _walk_schema(node: Any, parent_key: str | None = None):
    if isinstance(node, dict):
        yield node, parent_key
        for key, value in node.items():
            if key in {"properties", "$defs"}:
                for child in value.values():
                    yield from _walk_schema(child, key)
            elif isinstance(value, (dict, list)):
                yield from _walk_schema(value, key)
    elif isinstance(node, list):
        for item in node:
            yield from _walk_schema(item, parent_key)


@pytest.mark.parametrize("schema", [PROFILE_SCHEMA, MANIFEST_SCHEMA], ids=["profile", "manifest"])
def test_schema_uses_only_keywords_the_port_implements(schema):
    """A re-pin that adds a keyword (maxLength, oneOf, ...) fails until the port handles it."""
    keywords: set[str] = set()
    for node, _ in _walk_schema(schema):
        keywords.update(node)
    assert keywords - HANDLED_KEYWORDS == set()


@pytest.mark.parametrize("schema", [PROFILE_SCHEMA, MANIFEST_SCHEMA], ids=["profile", "manifest"])
def test_every_object_schema_forbids_additional_properties(schema):
    for node, _ in _walk_schema(schema):
        if node.get("type") == "object":
            assert node.get("additionalProperties") is False, node.get("title", node.get("required"))


def test_profile_required_keys_consts_and_minimums():
    s = PROFILE_SCHEMA
    assert s["required"] == list(c.PROFILE_REQUIRED)
    assert set(s["properties"]) == set(c.PROFILE_REQUIRED)
    assert s["properties"]["schema_version"]["const"] == c.CONSTS["profile.schema_version"]
    assert s["properties"]["independent_validation"]["const"] == c.CONSTS["profile.independent_validation"]
    mins = {k: v.get("minItems", 0) for k, v in s["properties"].items() if v.get("type") == "array"}
    assert mins == {"source_revisions": 1, "decisions": 1, "components": 0, "relationships": 0,
                    "controls": 0, "evidence": 1, "limitations": 1}
    d = s["$defs"]
    assert d["sourceRevision"]["required"] == list(c.SOURCE_REVISION_REQUIRED)
    assert d["decision"]["required"] == list(c.DECISION_REQUIRED)
    assert set(d["decision"]["properties"]) == set(c.DECISION_REQUIRED) | set(c.DECISION_OPTIONAL)
    assert d["component"]["required"] == list(c.COMPONENT_REQUIRED)
    assert d["relationship"]["required"] == list(c.RELATIONSHIP_REQUIRED)
    assert d["control"]["required"] == list(c.CONTROL_REQUIRED)
    assert d["evidence"]["required"] == list(c.EVIDENCE_REQUIRED)
    for name in ("sourceRevision", "decision", "component", "relationship", "control", "evidence"):
        assert set(d[name]["properties"]) >= set(d[name]["required"])
    assert d["evidenceIds"]["minItems"] == 1 and d["evidenceIds"]["uniqueItems"] is True
    assert d["nonEmptyString"]["minLength"] == 1
    assert d["nullableNonEmptyString"]["type"] == ["string", "null"]
    for key in ("rationale", "scope", "lifecycle"):
        assert d["decision"]["properties"][key] == {"$ref": "#/$defs/nullableNonEmptyString"}
    assert d["evidence"]["properties"]["start_line"]["minimum"] == 1
    assert d["evidence"]["properties"]["end_line"]["minimum"] == 1


def test_profile_enums_and_maintainer_rule():
    d = PROFILE_SCHEMA["$defs"]
    assert tuple(d["decision"]["properties"]["interpretation"]["enum"]) == c.ENUMS["decision.interpretation"]
    assert tuple(d["decision"]["properties"]["review_status"]["enum"]) == c.ENUMS["decision.review_status"]
    assert tuple(d["control"]["properties"]["status"]["enum"]) == c.ENUMS["control.status"]
    cond = d["decision"]["if"]["properties"]["review_status"]["enum"]
    assert set(cond) == c.MAINTAINER_REVIEW_STATUSES
    assert d["decision"]["then"] == {"required": ["maintainer_consent_ref"]}
    assert d["decision"]["else"] == {"not": {"required": ["maintainer_consent_ref"]}}


def test_profile_patterns_equal_the_schema_text():
    s, d = PROFILE_SCHEMA, PROFILE_SCHEMA["$defs"]
    assert d["slug"]["pattern"] == c.PATTERNS["slug"]
    assert s["properties"]["upstream_url"]["pattern"] == c.PATTERNS["upstream_url"]
    assert d["date"]["pattern"] == c.PATTERNS["date"]
    assert d["date"]["format"] == "date"
    assert d["repository"]["pattern"] == c.PATTERNS["repository"]
    assert d["commitSha"]["pattern"] == c.PATTERNS["commit_sha"]
    assert d["sha256"]["pattern"] == c.PATTERNS["sha256"]
    assert d["repoPath"]["pattern"] == c.PATTERNS["repo_path"]
    assert d["evidenceIds"]["items"]["pattern"] == c.PATTERNS["evidence_id"]
    assert d["evidence"]["properties"]["id"]["pattern"] == c.PATTERNS["evidence_id"]
    assert d["decision"]["properties"]["id"]["pattern"] == c.PATTERNS["decision_id"]
    assert d["component"]["properties"]["id"]["pattern"] == c.PATTERNS["component_id"]
    assert d["relationship"]["properties"]["from"]["pattern"] == c.PATTERNS["component_id"]
    assert d["relationship"]["properties"]["to"]["pattern"] == c.PATTERNS["component_id"]
    assert d["relationship"]["properties"]["kind"]["pattern"] == c.PATTERNS["relationship_kind"]
    assert d["control"]["properties"]["id"]["pattern"] == c.PATTERNS["control_id"]
    assert d["sourceRevision"]["properties"]["license"]["pattern"] == c.PATTERNS["license"]
    assert d["sourceRevision"]["properties"]["license"]["type"] == ["string", "null"]
    assert d["sourceRevision"]["properties"]["license_ref"]["anyOf"] == [
        {"$ref": "#/$defs/repoPath"}, {"type": "null"}]


def test_manifest_schema_mirror():
    s, d = MANIFEST_SCHEMA, MANIFEST_SCHEMA["$defs"]
    p = s["properties"]
    assert s["required"] == list(c.MANIFEST_REQUIRED)
    assert set(p) == set(c.MANIFEST_REQUIRED)
    for key in ("schema_version", "publication_purpose", "cohort_declaration"):
        assert p[key]["const"] == c.CONSTS[f"manifest.{key}"]
    assert p["snapshot_id"]["pattern"] == c.PATTERNS["snapshot_id"]
    assert p["profile_slug"]["pattern"] == c.PATTERNS["slug"]
    assert p["profile_version"] == {"type": "integer", "minimum": 1}
    assert p["approved_public_source_refs"]["minItems"] == 1
    assert p["approved_public_source_refs"]["uniqueItems"] is True
    assert p["exclusions"]["uniqueItems"] is True and "minItems" not in p["exclusions"]
    assert p["license_attribution"]["required"] == list(c.LICENSE_ATTRIBUTION_REQUIRED)
    assert p["approval"]["required"] == list(c.APPROVAL_REQUIRED)
    assert p["approval"]["properties"]["approval_date"]["pattern"] == c.PATTERNS["date"]
    assert p["synthetic"] == {"type": "boolean"}
    assert d["sha256"]["pattern"] == c.PATTERNS["sha256"]
    assert d["repoPath"]["pattern"] == c.PATTERNS["repo_path"]
    ref = d["approvedSourceRef"]
    assert ref["required"] == list(c.APPROVED_SOURCE_REF_REQUIRED)
    assert ref["properties"]["repository"]["pattern"] == c.PATTERNS["repository"]
    assert ref["properties"]["commit_sha"]["pattern"] == c.PATTERNS["commit_sha"]
    assert ref["properties"]["license"]["pattern"] == c.PATTERNS["license"]
    assert s["if"] == {"properties": {"profile_version": {"const": 1}}, "required": ["profile_version"]}
    assert s["then"] == {"properties": {"parent_snapshot_digest": {"type": "null"}}}
    assert s["else"] == {"properties": {"parent_snapshot_digest": {"$ref": "#/$defs/sha256"}}}


# -- version registry ------------------------------------------------------------


def test_the_registry_holds_only_oa_profile_0_1_today():
    assert sorted(c.CONTRACTS) == ["oa-profile/0.1"] == c.supported_profile_schema_versions()
    assert c.supported_manifest_schema_versions() == ["oa-snapshot-manifest/0.1"]
    assert c.CONTRACTS["oa-profile/0.1"] is c.CONTRACT_V0_1


def test_the_module_tables_are_the_0_1_entry_so_the_parity_tests_cover_it():
    v = c.CONTRACT_V0_1
    assert v.patterns is c.PATTERNS and v.consts is c.CONSTS and v.enums is c.ENUMS
    assert v.consts["profile.schema_version"] == v.profile_schema_version
    assert v.consts["manifest.schema_version"] == v.manifest_schema_version


@pytest.mark.parametrize("version", sorted(c.CONTRACTS))
def test_each_entry_names_pinned_schema_files_that_declare_its_versions(version):
    entry = c.CONTRACTS[version]
    assert entry.profile_schema_version == version
    root = REPO / entry.fixture_root
    pin = json.loads((root / entry.pin_file).read_bytes())
    pinned = {item["path"]: item["sha256"] for item in pin["files"]}
    for name in (entry.profile_schema_file, entry.manifest_schema_file):
        assert hashlib.sha256((root / name).read_bytes()).hexdigest() == pinned[name], name
    profile_schema = json.loads((root / entry.profile_schema_file).read_bytes())
    manifest_schema = json.loads((root / entry.manifest_schema_file).read_bytes())
    assert profile_schema["properties"]["schema_version"]["const"] == entry.profile_schema_version
    assert manifest_schema["properties"]["schema_version"]["const"] == entry.manifest_schema_version


def test_the_declared_version_selects_the_contract():
    assert c.contract_for("oa-profile/0.1") is c.CONTRACT_V0_1
    assert c.contract_for_profile(P0) is c.CONTRACT_V0_1
    assert c.contract_for_manifest(M0) is c.CONTRACT_V0_1


UNSUPPORTED_PROFILE_VERSIONS = [
    ("not_yet_supported_0_2", "oa-profile/0.2", "'oa-profile/0.2' is not supported"),
    ("unknown", "oa-profile/9", "'oa-profile/9' is not supported"),
    ("empty", "", "'' is not supported"),
    ("manifest_version_on_profile", "oa-snapshot-manifest/0.1", "'oa-snapshot-manifest/0.1' is not supported"),
    ("non_string_int", 1, "must be a string, got int 1"),
    ("non_string_null", None, "must be a string, got NoneType None"),
    ("non_string_list", ["oa-profile/0.1"], "must be a string, got list"),
    ("missing", None, "is missing"),
]


@pytest.mark.parametrize("name, version, problem", UNSUPPORTED_PROFILE_VERSIONS,
                         ids=[n for n, _, _ in UNSUPPORTED_PROFILE_VERSIONS])
def test_an_unsupported_profile_version_fails_closed_naming_the_supported_versions(
        tmp_path, name, version, problem):
    def fn(p):
        if name == "missing":
            del p["schema_version"]
        else:
            p["schema_version"] = version
    p, m = sealed(p_fn=fn)
    expected = (f"schema_version: profile schema_version {problem}"
                if name != "missing" else "schema_version: profile schema_version is missing")
    if name != "missing":
        with pytest.raises(c.PublicationContractError) as exc:
            c.contract_for(version)
        assert exc.value.reasons == ("profile_schema_invalid",)
        assert "(supported: oa-profile/0.1)" in exc.value.details[0]
    with pytest.raises(c.PublicationContractError) as exc:
        c.contract_for_profile(p)
    assert exc.value.reasons == ("profile_schema_invalid",)
    detail = exc.value.details[0]
    assert detail.startswith(expected) and detail.endswith("(supported: oa-profile/0.1)"), detail
    assert c.profile_schema_errors(p) == [detail]
    assert c.profile_reasons(p) == (["profile_schema_invalid"], [detail])
    assert gate(tmp_path, p, m) == ["profile_schema_invalid"]


@pytest.mark.parametrize("version", ["oa-snapshot-manifest/0.2", "oa-profile/0.1", 1, None, "missing"])
def test_an_unsupported_manifest_version_fails_closed_naming_the_supported_versions(tmp_path, version):
    def fn(m):
        if version == "missing":
            del m["schema_version"]
        else:
            m["schema_version"] = version
    p, m = sealed(m_fn=fn)
    with pytest.raises(c.PublicationContractError) as exc:
        c.contract_for_manifest(m)
    assert exc.value.reasons == ("manifest_schema_invalid",)
    detail = exc.value.details[0]
    assert detail.startswith("schema_version: manifest schema_version ")
    assert detail.endswith("(supported: oa-snapshot-manifest/0.1)"), detail
    assert c.manifest_schema_errors(m) == [detail]
    codes, details = c.manifest_reasons(m, p)
    assert codes == ["manifest_schema_invalid"] and details == [detail]
    assert gate(tmp_path, p, m) == ["manifest_schema_invalid"]


def test_the_manifest_version_must_pair_with_the_profile_version(monkeypatch):
    """With a second registered version, a 0.1 manifest beside a newer profile is refused."""
    newer = c.Contract(**{**c.CONTRACT_V0_1.__dict__,
                          "profile_schema_version": "oa-profile/test-next",
                          "manifest_schema_version": "oa-snapshot-manifest/test-next"})
    monkeypatch.setitem(c.CONTRACTS, newer.profile_schema_version, newer)
    assert c.supported_profile_schema_versions() == ["oa-profile/0.1", "oa-profile/test-next"]
    p, m = sealed(p_fn=_set("schema_version", "oa-profile/test-next"))
    assert c.contract_for_profile(p) is newer and c.contract_for_manifest(m) is c.CONTRACT_V0_1
    codes, details = c.manifest_reasons(m, p)
    assert codes == ["manifest_schema_invalid"]
    assert details == ["schema_version: manifest schema_version 'oa-snapshot-manifest/0.1' does not pair "
                       "with profile schema_version 'oa-profile/test-next' "
                       "(expected 'oa-snapshot-manifest/test-next')"]
    assert c.manifest_reasons(copy.deepcopy(M0), copy.deepcopy(P0)) == ([], [])


# -- strict JSON ---------------------------------------------------------------


@pytest.mark.parametrize("data, code", [
    (b'{"a": 1, "a": 2}', "json_duplicate_key"),
    (b'{"a": NaN}', "json_non_finite_number"),
    (b'{"a": Infinity}', "json_non_finite_number"),
    (b'{"a": -Infinity}', "json_non_finite_number"),
    (b'{"a": 1.0}', "json_float_not_allowed"),
    (b'{"a": 1e3}', "json_float_not_allowed"),
    (b'{"a": "\xff"}', "json_not_utf8"),
    (b'{"a": ' + b"9" * 5000 + b"}", "json_invalid"),
    (b"[" * 100000 + b"]" * 100000, "json_invalid"),
    (b'{"a": 1', "json_invalid"),
], ids=["duplicate_key", "nan", "infinity", "neg_infinity", "float", "exponent", "not_utf8",
        "huge_int", "deep_nesting", "truncated"])
def test_strict_loader_rejects(data, code):
    with pytest.raises(c.PublicationContractError) as exc:
        c.load_json_strict(data)
    assert exc.value.reasons == (code,)


def test_strict_loader_rejects_non_bytes():
    with pytest.raises(c.PublicationContractError) as exc:
        c.load_json_strict("{}")  # type: ignore[arg-type]
    assert exc.value.reasons == ("json_invalid",)


def test_unparseable_bundle_file_reports_both_codes(tmp_path):
    d = write_bundle(tmp_path, P0, M0)
    (d / "profile.json").write_bytes(b'{"a": 1, "a": 2}')
    codes = c.check_publishable(d, source_reader=c.directory_source_reader(SOURCE), allow_synthetic=True)
    assert {"profile_unparseable", "json_duplicate_key"} <= set(codes)


# -- schema negatives ----------------------------------------------------------


def _set(path: str, value: Any):
    def fn(doc):
        *parents, last = path.split(".")
        node = doc
        for key in parents:
            node = node[int(key)] if key.isdigit() else node[key]
        if value is _DELETE:
            del node[int(last) if last.isdigit() else last]
        else:
            node[int(last) if last.isdigit() else last] = value
    return fn


_DELETE = object()

PROFILE_SCHEMA_NEGATIVES = [
    ("unknown_top_level_key", "extra", "x"),
    ("unknown_nested_key", "decisions.0.extra", "x"),
    ("missing_required_key", "summary", _DELETE),
    ("missing_nested_key", "decisions.0.scope", _DELETE),
    ("wrong_schema_version", "schema_version", "oa-profile/0.2"),
    ("validation_not_deferred", "independent_validation", "passed"),
    ("commit_sha_trailing_newline", "source_revisions.0.commit_sha", SHA + "\n"),
    ("malformed_sha256", "evidence.0.content_sha256", "sha256:abc"),
    ("upstream_not_github", "upstream_url", "https://gitlab.com/example/synthetic-architecture"),
    ("upstream_dotdot", "upstream_url", "https://github.com/example/.."),
    ("path_dotdot", "evidence.0.path", "docs/../adr/0001-example.md"),
    ("path_leading_slash", "evidence.0.path", "/docs/adr/0001-example.md"),
    ("path_backslash", "evidence.0.path", "docs\\adr\\0001-example.md"),
    ("unsupported_review_status", "decisions.0.review_status", "approved"),
    ("unsupported_interpretation", "decisions.0.interpretation", "guessed"),
    ("empty_nonempty_string", "decisions.0.title", ""),
    ("empty_nullable_string", "decisions.0.scope", ""),
    ("impossible_date", "reviewed_at", "2026-02-30"),
    ("date_trailing_newline", "reviewed_at", "2026-12-04\n"),
    ("bool_line_number", "evidence.0.start_line", True),
    ("zero_line_number", "evidence.0.start_line", 0),
    ("empty_decisions", "decisions", []),
    ("empty_limitations", "limitations", []),
    ("duplicate_evidence_ids_in_item", "decisions.0.evidence_ids",
     ["ev-adr-storage-adapter", "ev-adr-storage-adapter"]),
    ("bad_relationship_kind", "relationships.0.kind", "Calls"),
    ("bad_license_spdx", "source_revisions.0.license", "MIT License"),
]


@pytest.mark.parametrize("name, path, value", PROFILE_SCHEMA_NEGATIVES,
                         ids=[n for n, _, _ in PROFILE_SCHEMA_NEGATIVES])
def test_profile_schema_negatives(name, path, value):
    p = copy.deepcopy(P0)
    _set(path, value)(p)
    assert "profile_schema_invalid" in c.profile_reasons(p)[0]


def test_profile_that_is_not_an_object_is_schema_invalid():
    assert c.profile_reasons([])[0] == ["profile_schema_invalid"]


MANIFEST_SCHEMA_NEGATIVES = [
    ("unknown_key", "extra", "x"),
    ("missing_key", "exclusions", _DELETE),
    ("wrong_schema_version", "schema_version", "oa-snapshot-manifest/9"),
    ("wrong_purpose", "publication_purpose", "marketing"),
    ("synthetic_not_bool", "synthetic", "yes"),
    ("approval_unknown_key", "approval.extra", "x"),
    ("license_attribution_empty", "license_attribution.basis", ""),
    ("approval_date_impossible", "approval.approval_date", "2026-13-01"),
    ("version_zero", "profile_version", 0),
    ("snapshot_id_bad", "snapshot_id", "synthetic-example@v0"),
    ("duplicate_exclusion", "exclusions", ["a", "a"]),
]


@pytest.mark.parametrize("name, path, value", MANIFEST_SCHEMA_NEGATIVES,
                         ids=[n for n, _, _ in MANIFEST_SCHEMA_NEGATIVES])
def test_manifest_schema_negatives(name, path, value):
    p, m = sealed(m_fn=_set(path, value))
    assert "manifest_schema_invalid" in c.manifest_reasons(m, p)[0]


def test_parent_digest_rule_both_directions():
    p, m = sealed(m_fn=_set("parent_snapshot_digest", "sha256:" + "a" * 64))
    assert c.manifest_reasons(m, p)[0] == ["manifest_schema_invalid", "parent_digest_rule_violation"]

    def v2_null(m):
        m["profile_version"] = 2
        m["snapshot_id"] = "synthetic-example@v2"
    p, m = sealed(m_fn=v2_null)
    assert c.manifest_reasons(m, p)[0] == ["manifest_schema_invalid", "parent_digest_rule_violation"]

    def v2_ok(m):
        v2_null(m)
        m["parent_snapshot_digest"] = M0["snapshot_digest"]
    p, m = sealed(m_fn=v2_ok)
    assert c.manifest_reasons(m, p)[0] == []


# -- semantic negatives (each re-sealed to fail on exactly the intended code) ------


def _dup(path: str, index: int = 0):
    def fn(doc):
        doc[path].append(copy.deepcopy(doc[path][index]))
    return fn


def _add_orphan(p):
    ev = copy.deepcopy(p["evidence"][2])
    ev["id"] = "ev-unreferenced"
    p["evidence"].append(ev)


SEMANTIC_NEGATIVES = [
    ("duplicate_decision_id", _dup("decisions"), ["duplicate_id"]),
    ("duplicate_component_id", _dup("components"), ["duplicate_id"]),
    ("duplicate_control_id", _dup("controls"), ["duplicate_id"]),
    ("duplicate_evidence_id", _dup("evidence"), ["duplicate_evidence_id"]),
    ("self_relationship", _set("relationships.0.to", "cmp-web-layer"), ["self_relationship"]),
    ("unknown_component", _set("relationships.0.to", "cmp-missing"), ["unknown_relationship_component"]),
    ("duplicate_relationship", _dup("relationships"), ["duplicate_relationship"]),
    ("dangling_evidence_ref", _set("decisions.0.evidence_ids", ["ev-adr-storage-adapter", "ev-missing"]),
     ["dangling_evidence_ref"]),
    ("orphan_evidence", _add_orphan, ["orphan_evidence"]),
    ("duplicate_source_revision", _dup("source_revisions"), ["duplicate_source_revision"]),
]


@pytest.mark.parametrize("name, fn, expected", SEMANTIC_NEGATIVES, ids=[n for n, _, _ in SEMANTIC_NEGATIVES])
def test_semantic_negatives_fail_the_gate_on_exactly_one_code(tmp_path, name, fn, expected):
    p, m = sealed(p_fn=fn)
    assert gate(tmp_path, p, m) == expected


@pytest.mark.parametrize("prefix", ["ref-", "cand-", "ddec-"])
def test_banned_id_prefixes(tmp_path, prefix):
    def fn(p):
        p["decisions"][0]["id"] = f"{prefix}adrkit-001"
    p, m = sealed(p_fn=fn)
    assert gate(tmp_path, p, m) == ["banned_id_prefix", "profile_schema_invalid"]


def test_invalid_line_span(tmp_path):
    def fn(p):
        p["evidence"][1]["start_line"], p["evidence"][1]["end_line"] = 12, 10
    p, m = sealed(p_fn=fn)
    assert c.profile_reasons(p)[0] == ["invalid_line_span"]
    assert gate(tmp_path, p, m) == ["anchor_span_out_of_range", "invalid_line_span"]


def test_evidence_at_unpinned_revision(tmp_path):
    p, m = sealed(p_fn=_set("evidence.0.commit_sha", OTHER_SHA))
    assert c.profile_reasons(p)[0] == ["evidence_revision_not_pinned"]
    assert gate(tmp_path, p, m) == ["anchor_source_unreadable", "evidence_revision_not_pinned"]


def test_consent_ref_without_maintainer_status(tmp_path):
    p, m = sealed(p_fn=_set("decisions.0.maintainer_consent_ref", "consent-0001"))
    assert gate(tmp_path, p, m) == ["maintainer_consent_mismatch", "profile_schema_invalid"]


def test_maintainer_status_without_consent_ref(tmp_path):
    p, m = sealed(p_fn=_set("decisions.0.review_status", "maintainer_confirmed"))
    assert gate(tmp_path, p, m) == ["maintainer_consent_mismatch", "profile_schema_invalid"]


def test_maintainer_status_with_consent_ref_passes(tmp_path):
    def fn(p):
        p["decisions"][0]["review_status"] = "maintainer_corrected"
        p["decisions"][0]["maintainer_consent_ref"] = "consent-0001"
    p, m = sealed(p_fn=fn)
    assert gate(tmp_path, p, m) == []


def test_unhashable_values_fail_closed_without_raising(tmp_path):
    """Core raises TypeError here; the port must return reason codes instead."""
    p, m = sealed(p_fn=_set("evidence.0.commit_sha", {"x": 1}))
    codes = gate(tmp_path, p, m)
    assert "profile_schema_invalid" in codes and "evidence_revision_not_pinned" in codes


# The fields MnemeHQ/mneme#865 guarded in Core (TypeError: unhashable type when a
# list or dict reached a set member or dict key). The port uses _h() for each.
UNHASHABLE_FIELDS = [
    ("profile", "source_revisions.0.repository", "profile_schema_invalid"),
    ("profile", "source_revisions.0.commit_sha", "profile_schema_invalid"),
    ("profile", "evidence.0.repository", "profile_schema_invalid"),
    ("profile", "evidence.0.commit_sha", "profile_schema_invalid"),
    ("profile", "relationships.0.from", "profile_schema_invalid"),
    ("profile", "relationships.0.to", "profile_schema_invalid"),
    ("profile", "relationships.0.kind", "profile_schema_invalid"),
    ("profile", "decisions.0.review_status", "profile_schema_invalid"),
    ("manifest", "approved_public_source_refs.0.repository", "manifest_schema_invalid"),
    ("manifest", "approved_public_source_refs.0.commit_sha", "manifest_schema_invalid"),
]


@pytest.mark.parametrize("value", [[], {}, ["x"], {"a": []}, [[1]]])
@pytest.mark.parametrize("doc,field,schema_code", UNHASHABLE_FIELDS)
def test_mneme_865_unhashable_fields_return_codes(tmp_path, doc, field, schema_code, value):
    if doc == "profile":
        p, m = sealed(p_fn=_set(field, value))
    else:
        p, m = sealed(m_fn=_set(field, value))
    codes = gate(tmp_path, p, m)
    assert schema_code in codes
    assert codes == sorted(codes)


def _leaf_paths(value: Any, prefix: tuple = ()) -> list[tuple]:
    out = [prefix] if prefix else []
    if isinstance(value, dict):
        for key, item in value.items():
            out += _leaf_paths(item, prefix + (key,))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            out += _leaf_paths(item, prefix + (index,))
    return out


def _put(doc: Any, path: tuple, value: Any) -> None:
    for key in path[:-1]:
        doc = doc[key]
    doc[path[-1]] = value


@pytest.mark.parametrize("doc", ["profile", "manifest"])
def test_non_scalar_fuzz_never_raises(tmp_path, doc):
    """Every field of the fixture, replaced by a list or dict: codes only, never an exception."""
    base = P0 if doc == "profile" else M0
    reader = c.directory_source_reader(SOURCE)
    for i, path in enumerate(_leaf_paths(base)):
        for value in ([], {"k": [1]}):
            p, m = copy.deepcopy(P0), copy.deepcopy(M0)
            _put(p if doc == "profile" else m, path, value)
            bundle = write_bundle(tmp_path / f"{i}-{type(value).__name__}", p, m)
            codes = c.check_publishable(bundle, source_reader=reader, allow_synthetic=True)
            assert isinstance(codes, list) and codes == sorted(codes), path


def test_valid_input_is_unchanged_by_the_guards(tmp_path):
    assert gate(tmp_path, copy.deepcopy(P0), copy.deepcopy(M0)) == []
    assert c.profile_digest(P0) == M0["profile_sha256"]
    assert c.manifest_digest(M0) == M0["snapshot_digest"]


# -- digest and approval negatives -----------------------------------------------


def test_profile_edited_without_resealing(tmp_path):
    p = copy.deepcopy(P0)
    p["summary"] += " Edited."
    assert gate(tmp_path, p, copy.deepcopy(M0)) == ["profile_digest_mismatch"]


def test_approval_for_a_different_digest(tmp_path):
    p, m = sealed()
    m["approval"]["approved_profile_sha256"] = "sha256:" + "b" * 64
    m["snapshot_digest"] = c.manifest_digest(m)
    assert gate(tmp_path, p, m) == ["approval_digest_mismatch"]


def test_manifest_edited_after_sealing(tmp_path):
    p, m = sealed()
    m["exclusions"].append("something added later")
    assert gate(tmp_path, p, m) == ["snapshot_digest_mismatch"]


def test_blank_approval_field_is_missing_approval(tmp_path):
    p, m = sealed(m_fn=_set("approval.approved_by", " "))
    assert gate(tmp_path, p, m) == ["approval_missing"]


def test_empty_approval_field(tmp_path):
    p, m = sealed(m_fn=_set("approval.approval_ref", ""))
    assert gate(tmp_path, p, m) == ["approval_missing", "manifest_schema_invalid"]


def test_absent_approval_never_passes_on_digest_equality(tmp_path):
    p, m = copy.deepcopy(P0), copy.deepcopy(M0)
    del m["approval"]
    m["snapshot_digest"] = c.manifest_digest(m)
    assert c.profile_digest(p) == m["profile_sha256"]
    assert gate(tmp_path, p, m) == ["approval_digest_mismatch", "approval_missing", "manifest_schema_invalid"]


def test_slug_mismatch(tmp_path):
    def fn(m):
        m["profile_slug"] = "other-project"
        m["snapshot_id"] = "other-project@v1"
    p, m = sealed(m_fn=fn)
    assert gate(tmp_path, p, m) == ["profile_slug_mismatch"]


def test_snapshot_id_mismatch(tmp_path):
    p, m = sealed(m_fn=_set("snapshot_id", "synthetic-example@v2"))
    assert gate(tmp_path, p, m) == ["snapshot_id_mismatch"]


def test_source_revision_not_approved(tmp_path):
    p, m = sealed(m_fn=_set("approved_public_source_refs.0.commit_sha", OTHER_SHA))
    assert gate(tmp_path, p, m) == ["private_source", "source_revision_not_approved"]


def test_approved_ref_license_mismatch(tmp_path):
    p, m = sealed(m_fn=_set("approved_public_source_refs.0.license", "Apache-2.0"))
    assert gate(tmp_path, p, m) == ["approved_ref_license_mismatch"]


def test_null_license_is_missing_license_basis(tmp_path):
    p, m = sealed(p_fn=_set("source_revisions.0.license", None),
                  m_fn=_set("approved_public_source_refs.0.license", None))
    assert gate(tmp_path, p, m) == ["license_basis_missing"]


# -- anchors -------------------------------------------------------------------


def _copy_source(tmp_path: Path) -> Path:
    dst = tmp_path / "source"
    shutil.copytree(SOURCE, dst)
    return dst


def test_one_changed_byte_in_the_blob(tmp_path):
    src = _copy_source(tmp_path)
    blob = src / "example" / "synthetic-architecture" / SHA / "docs" / "adr" / "0001-example.md"
    data = bytearray(blob.read_bytes())
    data[0] ^= 0x01
    blob.write_bytes(bytes(data))
    assert gate(tmp_path, P0, M0, source=src) == ["anchor_hash_mismatch"]


def test_span_past_end_of_file(tmp_path):
    p, m = sealed(p_fn=_set("evidence.2.end_line", 999))
    assert gate(tmp_path, p, m) == ["anchor_span_out_of_range"]


def test_missing_blob(tmp_path):
    empty = tmp_path / "empty"
    empty.mkdir()
    assert gate(tmp_path, P0, M0, source=empty) == ["anchor_source_unreadable"]


def test_no_reader_means_verification_unavailable(tmp_path):
    assert gate(tmp_path, P0, M0, source=None) == ["anchor_verification_unavailable"]


def test_reader_refuses_dotdot_escape(tmp_path):
    reader = c.directory_source_reader(SOURCE)
    with pytest.raises(c.PublicationContractError) as exc:
        reader(REPO_NAME, SHA, "../../../../PIN.json")
    assert exc.value.reasons == ("anchor_source_outside_root",)


def test_reader_refuses_symlink_escape(tmp_path):
    root = tmp_path / "root"
    inner = root / "example" / "synthetic-architecture" / SHA
    inner.mkdir(parents=True)
    outside = tmp_path / "outside.md"
    outside.write_bytes(b"secret\n")
    try:
        os.symlink(outside, inner / "link.md")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not available on this platform")
    reader = c.directory_source_reader(root)
    with pytest.raises(c.PublicationContractError) as exc:
        reader(REPO_NAME, SHA, "link.md")
    assert exc.value.reasons == ("anchor_source_outside_root",)


def test_reader_rejects_bad_locators():
    reader = c.directory_source_reader(SOURCE)
    for args in ((REPO_NAME, "nothex", "a.md"), ("bad", SHA, "a.md"), (REPO_NAME, SHA, "")):
        with pytest.raises(c.PublicationContractError) as exc:
            reader(*args)
        assert exc.value.reasons == ("anchor_source_unreadable",)


def test_line_semantics_lf_only_with_cr_kept():
    raw = b"a\r\nb\rc\nd"
    assert c.split_lines(raw) == [b"a\r\n", b"b\rc\n", b"d"]
    assert c.span_sha256(raw, 1, 1) == c.sha256_digest(b"a\r\n")
    assert c.span_sha256(raw, 2, 3) == c.sha256_digest(b"b\rc\nd")
    assert c.split_lines(b"x\n") == [b"x\n"]
    assert c.split_lines(b"") == []
    for start, end in ((0, 1), (2, 1), (1, 4), (True, 1)):
        with pytest.raises(c.PublicationContractError) as exc:
            c.span_sha256(raw, start, end)
        assert exc.value.reasons == ("anchor_span_out_of_range",)


def test_pinned_url_percent_encodes_the_path():
    ev = {"repository": REPO_NAME, "commit_sha": SHA, "path": "docs/my adr #1?.md",
          "start_line": 3, "end_line": 4}
    assert c.pinned_github_url(ev) == (
        f"https://github.com/{REPO_NAME}/blob/{SHA}/docs/my%20adr%20%231%3F.md#L3-L4")
    ev["path"] = "docs/été.md"
    assert c.pinned_github_url(ev).endswith("/docs/%C3%A9t%C3%A9.md#L3-L4")
    ev["path"] = "../x.md"
    with pytest.raises(c.PublicationContractError):
        c.pinned_github_url(ev)


# -- gate negatives ------------------------------------------------------------


def test_extra_file_in_bundle(tmp_path):
    d = write_bundle(tmp_path, P0, M0)
    (d / "notes.txt").write_bytes(b"x")
    codes = c.check_publishable(d, source_reader=c.directory_source_reader(SOURCE), allow_synthetic=True)
    assert codes == ["bundle_file_set_invalid"]


@pytest.mark.parametrize("key", ["gold", "token", "coverage", "protected", "coverage_percent", "api_key"])
def test_denylisted_keys(tmp_path, key):
    p, m = sealed(p_fn=_set(key, "x"))
    codes = gate(tmp_path, p, m)
    assert "denylisted_key" in codes


@pytest.mark.parametrize("text", ["‮", "​", "ghp_abc", "-----BEGIN KEY", "<script>", "<SCRIPT"])
def test_unsafe_strings(tmp_path, text):
    p, m = sealed(p_fn=_set("summary", f"Summary {text} here."))
    assert gate(tmp_path, p, m) == ["unsafe_string_content"]


def test_synthetic_bundle_needs_allow_synthetic(tmp_path):
    assert gate(tmp_path, P0, M0, allow_synthetic=False) == ["synthetic_bundle"]


def test_wrong_cohort_declaration(tmp_path):
    p, m = sealed(m_fn=_set("cohort_declaration", "blind_efficacy"))
    assert gate(tmp_path, p, m) == ["active_holdout_risk", "manifest_schema_invalid"]


def test_upstream_outside_approved_refs_is_private_source(tmp_path):
    p, m = sealed(p_fn=_set("upstream_url", "https://github.com/example/other-repo"))
    assert gate(tmp_path, p, m) == ["private_source"]
