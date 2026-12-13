#!/usr/bin/env python3
"""Open Architecture profile contract: strict loader, digests, schema mirror and gate.

A standard-library port of the publication gate in MnemeHQ/mneme
``mneme/open_architecture/publication.py`` at the commit pinned in
``tests/open_architecture/contract/PIN.json`` (contract MnemeHQ/mneme#862,
site consumer MnemeHQ/mnemehq-site#389).

The site does not import Core and does not depend on ``jsonschema``. The two
v0 schemas are mirrored by hand below; ``scripts/test_oa_profile_contract.py``
checks every required-key set, enum, const and pattern against the pinned
schema JSON, so a re-pin that changes the schema fails until this file is
updated. Reason-code strings are identical to Core's.

The contract is version-aware: ``CONTRACTS`` maps each accepted profile
``schema_version`` to a ``Contract`` holding that version's tables, validators
and pinned schema files. The public validators read ``schema_version`` first and
fail closed, naming the supported versions, when it is missing or not
registered. Today the registry has one entry, ``oa-profile/0.1``; the module
level tables (``PATTERNS``, ``CONSTS``, ``ENUMS``, the ``*_REQUIRED`` tuples) are
that entry's tables.

A profile is exploratory research. It is never canonical authority, never
benchmark gold and never independent validation (which is DEFERRED). Passing
this gate means the bundle is internally consistent, approved for exactly this
digest and anchored to pinned source. It is not a claim that the profile is
correct. Digest equality alone never counts as approval.
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlsplit

# -- Errors ------------------------------------------------------------------


class PublicationContractError(Exception):
    """Any contract violation. ``reasons`` is a sorted tuple of reason codes."""

    def __init__(self, reasons: Iterable[str], details: Iterable[str] = ()) -> None:
        self.reasons: tuple[str, ...] = tuple(sorted(set(reasons)))
        self.details: tuple[str, ...] = tuple(details)
        message = ", ".join(self.reasons) or "unknown"
        if self.details:
            message += " | " + "; ".join(self.details[:5])
        super().__init__(message)


# -- Constants (identical to Core) -------------------------------------------

BUNDLE_FILES = frozenset({"profile.json", "manifest.json"})
COHORT_DECLARATION = "disclosed_excluded_from_blind_efficacy"
PUBLICATION_PURPOSE = "exploratory_architecture_profile"
MAINTAINER_REVIEW_STATUSES = frozenset({"maintainer_confirmed", "maintainer_corrected"})
BANNED_ID_PREFIXES = ("ref-", "cand-", "ddec-")

DENYLIST_KEY_TOKENS = frozenset({
    "gold", "adjudication", "scenario", "holdout", "credential", "token",
    "password", "secret", "private", "coverage", "protected", "enforced",
})
DENYLIST_KEY_COMPOUNDS = (
    "api_key", "apikey", "expected_governing_decision_ids", "reference_decision_id",
)
UNSAFE_SUBSTRINGS = ("-----BEGIN", "ghp_", "AKIA")
_SCRIPT_RE = re.compile(r"<script", re.IGNORECASE)
_UNSAFE_CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")
_UNSAFE_FORMAT_RE = re.compile(r"[​-‏‪-‮⁠-⁤⁦-⁩﻿]")

# -- Schema mirror (oa-profile/0.1) ------------------------------------------
# These tables belong to the oa-profile/0.1 entry of CONTRACTS (below).
# Pattern strings are the schema's own (JSON-decoded) text. They are applied
# with ECMA-262 end anchoring: a trailing "$" means end of input, so
# "<40 hex>\n" does not match "^[0-9a-f]{40}$" (Python's "$" would accept it).

PATTERNS: dict[str, str] = {
    "slug": r"^[a-z0-9]+(-[a-z0-9]+)*$",
    "upstream_url": r"^https://github\.com/[A-Za-z0-9-]+/(?!\.\.?$)[A-Za-z0-9._-]+$",
    "date": r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$",
    "repository": r"^[A-Za-z0-9-]+/(?!\.\.?$)[A-Za-z0-9._-]+$",
    "commit_sha": r"^[0-9a-f]{40}$",
    "sha256": r"^sha256:[0-9a-f]{64}$",
    "repo_path": (
        r"^(?!\.\.?(/|$))(?!.*/\.\.?(/|$))[^/\\\x00-\x1f\x7f]+(/[^/\\\x00-\x1f\x7f]+)*$"
    ),
    "license": r"^[A-Za-z0-9][A-Za-z0-9.+-]*$",
    "evidence_id": r"^ev-[a-z0-9][a-z0-9-]*$",
    "decision_id": r"^dec-[a-z0-9][a-z0-9-]*$",
    "component_id": r"^cmp-[a-z0-9][a-z0-9-]*$",
    "control_id": r"^ctl-[a-z0-9][a-z0-9-]*$",
    "relationship_kind": r"^[a-z][a-z0-9_]*$",
    "snapshot_id": r"^[a-z0-9]+(-[a-z0-9]+)*@v[1-9][0-9]*$",
}

CONSTS: dict[str, str] = {
    "profile.schema_version": "oa-profile/0.1",
    "profile.independent_validation": "deferred",
    "manifest.schema_version": "oa-snapshot-manifest/0.1",
    "manifest.publication_purpose": PUBLICATION_PURPOSE,
    "manifest.cohort_declaration": COHORT_DECLARATION,
}

ENUMS: dict[str, tuple[str, ...]] = {
    "decision.interpretation": ("documented", "inferred"),
    "decision.review_status": (
        "unreviewed",
        "mneme_reviewed",
        "maintainer_confirmed",
        "maintainer_corrected",
        "disputed",
    ),
    "control.status": ("observed", "candidate"),
}

PROFILE_REQUIRED = (
    "schema_version", "project_slug", "project_name", "upstream_url", "summary",
    "reviewed_at", "methodology_version", "independent_validation", "source_revisions",
    "decisions", "components", "relationships", "controls", "evidence", "limitations",
)
SOURCE_REVISION_REQUIRED = ("repository", "commit_sha", "license", "license_ref")
DECISION_REQUIRED = (
    "id", "title", "statement", "rationale", "scope", "lifecycle", "interpretation",
    "review_status", "evidence_ids", "limitations",
)
DECISION_OPTIONAL = ("maintainer_consent_ref",)
COMPONENT_REQUIRED = ("id", "name", "description", "evidence_ids")
RELATIONSHIP_REQUIRED = ("from", "to", "kind", "evidence_ids")
CONTROL_REQUIRED = ("id", "description", "status", "evidence_ids")
EVIDENCE_REQUIRED = (
    "id", "repository", "commit_sha", "path", "start_line", "end_line", "content_sha256",
)
MANIFEST_REQUIRED = (
    "schema_version", "snapshot_id", "profile_slug", "profile_version",
    "parent_snapshot_digest", "profile_sha256", "approved_public_source_refs", "exclusions",
    "license_attribution", "approval", "publication_purpose", "cohort_declaration",
    "synthetic", "snapshot_digest",
)
LICENSE_ATTRIBUTION_REQUIRED = ("basis", "attribution_text")
APPROVAL_REQUIRED = ("approval_ref", "approved_by", "approval_date", "approved_profile_sha256")
APPROVED_SOURCE_REF_REQUIRED = SOURCE_REVISION_REQUIRED


def _ecma(pattern: str) -> re.Pattern[str]:
    if pattern.endswith("$") and not pattern.endswith("\\$"):
        pattern = pattern[:-1] + r"\Z"
    return re.compile(pattern)


_COMPILED = {name: _ecma(p) for name, p in PATTERNS.items()}


def matches(name: str, value: Any) -> bool:
    """True if ``value`` is a string matching schema pattern ``name`` (ECMA anchoring)."""
    return isinstance(value, str) and _COMPILED[name].search(value) is not None


_SHA256_RE = re.compile(r"sha256:[0-9a-f]{64}")
_COMMIT_RE = re.compile(r"[0-9a-f]{40}")
_REPOSITORY_RE = re.compile(r"[A-Za-z0-9-]+/(?!\.\.?$)[A-Za-z0-9._-]+")
_PATH_RE = re.compile(
    r"(?!\.\.?(/|$))(?!.*/\.\.?(/|$))[^/\\\x00-\x1f\x7f]+(/[^/\\\x00-\x1f\x7f]+)*"
)

SourceReader = Callable[[str, str, str], bytes]

# -- Canonical serialisation and digests -------------------------------------


def canonical_json(value: Any) -> bytes:
    """Sorted keys, compact separators, ASCII-escaped; NaN/Infinity rejected (ValueError)."""
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=True, allow_nan=False
    ).encode("ascii")


def sha256_digest(data: bytes) -> str:
    return f"sha256:{hashlib.sha256(data).hexdigest()}"


def profile_digest(profile: dict[str, Any]) -> str:
    """Digest of the whole canonical profile."""
    return sha256_digest(canonical_json(profile))


def manifest_digest(manifest: dict[str, Any]) -> str:
    """Digest of the canonical manifest with ``snapshot_digest`` removed."""
    return sha256_digest(canonical_json({k: v for k, v in manifest.items() if k != "snapshot_digest"}))


# -- Strict loader -----------------------------------------------------------


def _reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise PublicationContractError(["json_duplicate_key"], [f"duplicate key {key!r}"])
        out[key] = value
    return out


def _reject_constant(name: str) -> Any:
    raise PublicationContractError(["json_non_finite_number"], [f"{name} is not allowed"])


def _reject_float(text: str) -> Any:
    raise PublicationContractError(["json_float_not_allowed"], [f"float {text} is not allowed"])


def load_json_strict(data: bytes) -> Any:
    """Parse UTF-8 JSON bytes; reject duplicate keys, NaN/Infinity, floats, huge ints, deep nesting."""
    if not isinstance(data, (bytes, bytearray)):
        raise PublicationContractError(["json_invalid"], ["input must be bytes"])
    try:
        text = bytes(data).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise PublicationContractError(["json_not_utf8"], [str(exc)]) from None
    try:
        return json.loads(
            text,
            object_pairs_hook=_reject_duplicates,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except json.JSONDecodeError as exc:
        raise PublicationContractError(["json_invalid"], [str(exc)]) from None
    except (ValueError, RecursionError) as exc:
        raise PublicationContractError(
            ["json_invalid"], [f"{type(exc).__name__}: {str(exc)[:200]}"]
        ) from None


def load_json_file(path: Path) -> Any:
    return load_json_strict(Path(path).read_bytes())


# -- Structural validation (hand-coded mirror of the v0 schemas) -------------


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _schema_int(value: Any) -> bool:
    """JSON Schema "integer": an int (not bool) or an integral float."""
    return _is_int(value) or (isinstance(value, float) and value.is_integer())


def _freeze(value: Any) -> Any:
    if isinstance(value, dict):
        return ("o", tuple(sorted((k, _freeze(v)) for k, v in value.items())))
    if isinstance(value, list):
        return ("a", tuple(_freeze(v) for v in value))
    if isinstance(value, bool):
        return ("b", value)
    if isinstance(value, (int, float)):
        return ("n", value)
    return (type(value).__name__, value)


class _Errors:
    def __init__(self) -> None:
        self.items: list[str] = []

    def add(self, path: str, message: str) -> None:
        self.items.append(f"{path or '<root>'}: {message}")


def _object(errs: _Errors, path: str, value: Any, required: Iterable[str],
            optional: Iterable[str] = ()) -> bool:
    if not isinstance(value, dict):
        errs.add(path, "is not an object")
        return False
    required = tuple(required)
    allowed = set(required) | set(optional)
    for key in value:
        if key not in allowed:
            errs.add(path, f"additional property {key!r} is not allowed")
    for key in required:
        if key not in value:
            errs.add(path, f"{key!r} is a required property")
    return True


def _nonempty(errs: _Errors, path: str, value: Any) -> None:
    if not isinstance(value, str):
        errs.add(path, "is not a string")
    elif len(value) < 1:
        errs.add(path, "is shorter than 1 character")


def _nullable_nonempty(errs: _Errors, path: str, value: Any) -> None:
    if value is not None:
        _nonempty(errs, path, value)


def _pattern(errs: _Errors, path: str, value: Any, name: str) -> None:
    if not isinstance(value, str):
        errs.add(path, "is not a string")
    elif not matches(name, value):
        errs.add(path, f"{value!r} does not match {PATTERNS[name]!r}")


def _const(errs: _Errors, path: str, value: Any, key: str) -> None:
    expected = CONSTS[key]
    if not (isinstance(value, str) and value == expected):
        errs.add(path, f"{expected!r} was expected")


def _enum(errs: _Errors, path: str, value: Any, key: str) -> None:
    if not (isinstance(value, str) and value in ENUMS[key]):
        errs.add(path, f"{value!r} is not one of {list(ENUMS[key])!r}")


def _date(errs: _Errors, path: str, value: Any) -> None:
    _pattern(errs, path, value, "date")
    if matches("date", value):
        try:
            date.fromisoformat(value)
        except ValueError:
            errs.add(path, f"{value!r} is not a 'date'")


def _int_min1(errs: _Errors, path: str, value: Any) -> None:
    if not _schema_int(value):
        errs.add(path, "is not of type 'integer'")
    elif value < 1:
        errs.add(path, "is less than the minimum of 1")


def _array(errs: _Errors, path: str, value: Any, *, min_items: int = 0,
           unique: bool = False) -> list[Any]:
    if not isinstance(value, list):
        errs.add(path, "is not an array")
        return []
    if len(value) < min_items:
        errs.add(path, f"should have at least {min_items} item(s)")
    if unique:
        seen: set[Any] = set()
        for item in value:
            frozen = _freeze(item)
            if frozen in seen:
                errs.add(path, "has non-unique elements")
                break
            seen.add(frozen)
    return value


def _evidence_ids(errs: _Errors, path: str, value: Any) -> None:
    for i, item in enumerate(_array(errs, path, value, min_items=1, unique=True)):
        _pattern(errs, f"{path}/{i}", item, "evidence_id")


def _license_fields(errs: _Errors, path: str, value: dict[str, Any]) -> None:
    if "license" in value:
        lic = value["license"]
        if lic is not None:
            _pattern(errs, f"{path}/license", lic, "license")
    if "license_ref" in value:
        ref = value["license_ref"]
        if ref is not None:
            _pattern(errs, f"{path}/license_ref", ref, "repo_path")


def _source_ref(errs: _Errors, path: str, value: Any) -> None:
    if not _object(errs, path, value, SOURCE_REVISION_REQUIRED):
        return
    if "repository" in value:
        _pattern(errs, f"{path}/repository", value["repository"], "repository")
    if "commit_sha" in value:
        _pattern(errs, f"{path}/commit_sha", value["commit_sha"], "commit_sha")
    _license_fields(errs, path, value)


def _decision(errs: _Errors, path: str, value: Any) -> None:
    if not _object(errs, path, value, DECISION_REQUIRED, DECISION_OPTIONAL):
        return
    v = value
    if "id" in v:
        _pattern(errs, f"{path}/id", v["id"], "decision_id")
    for key in ("title", "statement"):
        if key in v:
            _nonempty(errs, f"{path}/{key}", v[key])
    for key in ("rationale", "scope", "lifecycle"):
        if key in v:
            _nullable_nonempty(errs, f"{path}/{key}", v[key])
    if "interpretation" in v:
        _enum(errs, f"{path}/interpretation", v["interpretation"], "decision.interpretation")
    if "review_status" in v:
        _enum(errs, f"{path}/review_status", v["review_status"], "decision.review_status")
    if "maintainer_consent_ref" in v:
        _nonempty(errs, f"{path}/maintainer_consent_ref", v["maintainer_consent_ref"])
    if "evidence_ids" in v:
        _evidence_ids(errs, f"{path}/evidence_ids", v["evidence_ids"])
    if "limitations" in v:
        for i, item in enumerate(_array(errs, f"{path}/limitations", v["limitations"])):
            _nonempty(errs, f"{path}/limitations/{i}", item)
    # if/then/else: consent ref required iff review_status is maintainer_*.
    maintainer = _h(v.get("review_status")) in MAINTAINER_REVIEW_STATUSES
    has_consent = "maintainer_consent_ref" in v
    if maintainer and not has_consent:
        errs.add(path, "'maintainer_consent_ref' is a required property")
    if not maintainer and has_consent:
        errs.add(path, "'maintainer_consent_ref' should not be present")


def _component(errs: _Errors, path: str, value: Any) -> None:
    if not _object(errs, path, value, COMPONENT_REQUIRED):
        return
    if "id" in value:
        _pattern(errs, f"{path}/id", value["id"], "component_id")
    for key in ("name", "description"):
        if key in value:
            _nonempty(errs, f"{path}/{key}", value[key])
    if "evidence_ids" in value:
        _evidence_ids(errs, f"{path}/evidence_ids", value["evidence_ids"])


def _relationship(errs: _Errors, path: str, value: Any) -> None:
    if not _object(errs, path, value, RELATIONSHIP_REQUIRED):
        return
    for key in ("from", "to"):
        if key in value:
            _pattern(errs, f"{path}/{key}", value[key], "component_id")
    if "kind" in value:
        _pattern(errs, f"{path}/kind", value["kind"], "relationship_kind")
    if "evidence_ids" in value:
        _evidence_ids(errs, f"{path}/evidence_ids", value["evidence_ids"])


def _control(errs: _Errors, path: str, value: Any) -> None:
    if not _object(errs, path, value, CONTROL_REQUIRED):
        return
    if "id" in value:
        _pattern(errs, f"{path}/id", value["id"], "control_id")
    if "description" in value:
        _nonempty(errs, f"{path}/description", value["description"])
    if "status" in value:
        _enum(errs, f"{path}/status", value["status"], "control.status")
    if "evidence_ids" in value:
        _evidence_ids(errs, f"{path}/evidence_ids", value["evidence_ids"])


def _evidence(errs: _Errors, path: str, value: Any) -> None:
    if not _object(errs, path, value, EVIDENCE_REQUIRED):
        return
    v = value
    for key, name in (("id", "evidence_id"), ("repository", "repository"),
                      ("commit_sha", "commit_sha"), ("path", "repo_path"),
                      ("content_sha256", "sha256")):
        if key in v:
            _pattern(errs, f"{path}/{key}", v[key], name)
    for key in ("start_line", "end_line"):
        if key in v:
            _int_min1(errs, f"{path}/{key}", v[key])


def _profile_schema_errors_v0_1(profile: Any) -> list[str]:
    """Structural errors against oa-profile.v0 (oa-profile/0.1); empty means schema-valid."""
    errs = _Errors()
    if not _object(errs, "", profile, PROFILE_REQUIRED):
        return errs.items
    p = profile
    if "schema_version" in p:
        _const(errs, "schema_version", p["schema_version"], "profile.schema_version")
    if "project_slug" in p:
        _pattern(errs, "project_slug", p["project_slug"], "slug")
    for key in ("project_name", "summary", "methodology_version"):
        if key in p:
            _nonempty(errs, key, p[key])
    if "upstream_url" in p:
        _pattern(errs, "upstream_url", p["upstream_url"], "upstream_url")
    if "reviewed_at" in p:
        _date(errs, "reviewed_at", p["reviewed_at"])
    if "independent_validation" in p:
        _const(errs, "independent_validation", p["independent_validation"],
               "profile.independent_validation")
    for key, min_items, check in (
        ("source_revisions", 1, _source_ref),
        ("decisions", 1, _decision),
        ("components", 0, _component),
        ("relationships", 0, _relationship),
        ("controls", 0, _control),
        ("evidence", 1, _evidence),
    ):
        if key in p:
            for i, item in enumerate(_array(errs, key, p[key], min_items=min_items)):
                check(errs, f"{key}/{i}", item)
    if "limitations" in p:
        for i, item in enumerate(_array(errs, "limitations", p["limitations"], min_items=1)):
            _nonempty(errs, f"limitations/{i}", item)
    return errs.items


def _manifest_schema_errors_v0_1(manifest: Any) -> list[str]:
    """Structural errors against oa-snapshot-manifest.v0 (oa-snapshot-manifest/0.1); empty means schema-valid."""
    errs = _Errors()
    if not _object(errs, "", manifest, MANIFEST_REQUIRED):
        return errs.items
    m = manifest
    for key in ("schema_version", "publication_purpose", "cohort_declaration"):
        if key in m:
            _const(errs, key, m[key], f"manifest.{key}")
    if "snapshot_id" in m:
        _pattern(errs, "snapshot_id", m["snapshot_id"], "snapshot_id")
    if "profile_slug" in m:
        _pattern(errs, "profile_slug", m["profile_slug"], "slug")
    if "profile_version" in m:
        _int_min1(errs, "profile_version", m["profile_version"])
    for key in ("profile_sha256", "snapshot_digest"):
        if key in m:
            _pattern(errs, key, m[key], "sha256")
    if "parent_snapshot_digest" in m:
        parent = m["parent_snapshot_digest"]
        if parent is not None:
            _pattern(errs, "parent_snapshot_digest", parent, "sha256")
        # if/then/else: version 1 needs a null parent; otherwise a sha256 parent.
        version = m.get("profile_version")
        is_v1 = "profile_version" in m and _schema_int(version) and version == 1
        if is_v1 and parent is not None:
            errs.add("parent_snapshot_digest", "None was expected")
        if not is_v1 and parent is None:
            errs.add("parent_snapshot_digest", "None is not of type 'string'")
    if "approved_public_source_refs" in m:
        refs = _array(errs, "approved_public_source_refs", m["approved_public_source_refs"],
                      min_items=1, unique=True)
        for i, item in enumerate(refs):
            _source_ref(errs, f"approved_public_source_refs/{i}", item)
    if "exclusions" in m:
        for i, item in enumerate(_array(errs, "exclusions", m["exclusions"], unique=True)):
            _nonempty(errs, f"exclusions/{i}", item)
    if "license_attribution" in m:
        la = m["license_attribution"]
        if _object(errs, "license_attribution", la, LICENSE_ATTRIBUTION_REQUIRED):
            for key in LICENSE_ATTRIBUTION_REQUIRED:
                if key in la:
                    _nonempty(errs, f"license_attribution/{key}", la[key])
    if "approval" in m:
        ap = m["approval"]
        if _object(errs, "approval", ap, APPROVAL_REQUIRED):
            for key in ("approval_ref", "approved_by"):
                if key in ap:
                    _nonempty(errs, f"approval/{key}", ap[key])
            if "approval_date" in ap:
                _date(errs, "approval/approval_date", ap["approval_date"])
            if "approved_profile_sha256" in ap:
                _pattern(errs, "approval/approved_profile_sha256",
                         ap["approved_profile_sha256"], "sha256")
    if "synthetic" in m and not isinstance(m["synthetic"], bool):
        errs.add("synthetic", "is not of type 'boolean'")
    return errs.items


# -- Semantic validation (port of Core) --------------------------------------


def _list_of_dicts(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _str_list(value: Any) -> list[str]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, str)]


def _nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and value.strip() != ""


def _h(value: Any) -> Any:
    """``value`` itself if hashable, else a frozen stand-in.

    Core uses raw field values as set members and dict keys, so a schema-invalid
    bundle with an object where a string belongs raises TypeError there. The
    port keeps Core's codes for every hashable input and fails closed with
    reason codes (never an exception) for the rest.
    """
    try:
        hash(value)
    except TypeError:
        return ("<unhashable>", _freeze(value))
    return value


def _profile_semantic_reasons(profile: dict[str, Any]) -> tuple[set[str], list[str]]:
    reasons: set[str] = set()
    details: list[str] = []

    decisions = _list_of_dicts(profile.get("decisions"))
    components = _list_of_dicts(profile.get("components"))
    relationships = _list_of_dicts(profile.get("relationships"))
    controls = _list_of_dicts(profile.get("controls"))
    evidence = _list_of_dicts(profile.get("evidence"))
    revisions = _list_of_dicts(profile.get("source_revisions"))

    seen_ids: set[str] = set()
    for item in decisions + components + controls:
        item_id = item.get("id")
        if not isinstance(item_id, str):
            continue
        if item_id in seen_ids:
            reasons.add("duplicate_id")
            details.append(f"duplicate id {item_id!r}")
        seen_ids.add(item_id)

    evidence_ids: set[str] = set()
    for ev in evidence:
        ev_id = ev.get("id")
        if not isinstance(ev_id, str):
            continue
        if ev_id in evidence_ids:
            reasons.add("duplicate_evidence_id")
            details.append(f"duplicate evidence id {ev_id!r}")
        evidence_ids.add(ev_id)

    id_values: list[str] = []
    for item in decisions + components + controls + evidence:
        if isinstance(item.get("id"), str):
            id_values.append(item["id"])
    for item in decisions + components + relationships + controls:
        id_values.extend(_str_list(item.get("evidence_ids")))
    for rel in relationships:
        id_values.extend(v for v in (rel.get("from"), rel.get("to")) if isinstance(v, str))
    for value in id_values:
        if value.startswith(BANNED_ID_PREFIXES):
            reasons.add("banned_id_prefix")
            details.append(f"banned id prefix in {value!r}")

    component_ids = {c["id"] for c in components if isinstance(c.get("id"), str)}
    triples: set[tuple[Any, Any, Any]] = set()
    for rel in relationships:
        src, dst, kind = rel.get("from"), rel.get("to"), rel.get("kind")
        if src is not None and src == dst:
            reasons.add("self_relationship")
            details.append(f"self relationship on {src!r}")
        for end in (src, dst):
            if _h(end) not in component_ids:
                reasons.add("unknown_relationship_component")
                details.append(f"relationship endpoint {end!r} is not a component id")
        triple = (_h(src), _h(dst), _h(kind))
        if triple in triples:
            reasons.add("duplicate_relationship")
            details.append(f"duplicate relationship {triple!r}")
        triples.add(triple)

    referenced: set[str] = set()
    for collection, items in (
        ("decisions", decisions),
        ("components", components),
        ("relationships", relationships),
        ("controls", controls),
    ):
        for item in items:
            for ref in _str_list(item.get("evidence_ids")):
                referenced.add(ref)
                if ref not in evidence_ids:
                    reasons.add("dangling_evidence_ref")
                    details.append(f"{collection}: evidence id {ref!r} has no evidence entry")
    for ev_id in sorted(evidence_ids - referenced):
        reasons.add("orphan_evidence")
        details.append(f"evidence {ev_id!r} is not referenced")

    pinned: set[tuple[Any, Any]] = set()
    for rev in revisions:
        key = (_h(rev.get("repository")), _h(rev.get("commit_sha")))
        if key in pinned:
            reasons.add("duplicate_source_revision")
            details.append(f"duplicate source revision {key!r}")
        pinned.add(key)

    for ev in evidence:
        start, end = ev.get("start_line"), ev.get("end_line")
        if _is_int(start) and _is_int(end) and end < start:
            reasons.add("invalid_line_span")
            details.append(f"evidence {ev.get('id')!r}: end_line < start_line")
        if (_h(ev.get("repository")), _h(ev.get("commit_sha"))) not in pinned:
            reasons.add("evidence_revision_not_pinned")
            details.append(f"evidence {ev.get('id')!r} is not at a pinned source revision")

    for dec in decisions:
        maintainer = _h(dec.get("review_status")) in MAINTAINER_REVIEW_STATUSES
        has_consent = "maintainer_consent_ref" in dec
        if maintainer != has_consent:
            reasons.add("maintainer_consent_mismatch")
            details.append(f"decision {dec.get('id')!r}: consent ref does not match review status")

    return reasons, details


# -- Version registry --------------------------------------------------------
# One Contract per profile schema_version the site accepts. A bundle is
# validated under the version its profile declares; the manifest's
# schema_version must be the one that version pairs with. Adding a version is
# a new entry here plus its own tables, validators, pinned schema copies,
# renderer and golden page: see "Adding a schema version" in
# docs/site/open-architecture-generator.md.

_MISSING = object()


@dataclass(frozen=True)
class Contract:
    """Everything that is specific to one profile schema version."""

    profile_schema_version: str
    manifest_schema_version: str
    # Pinned copies of Core's schema files: fixture_root is repo-relative and
    # holds pin_file; the schema paths are relative to fixture_root and are
    # listed in pin_file.
    fixture_root: str
    pin_file: str
    profile_schema_file: str
    manifest_schema_file: str
    patterns: Mapping[str, str]
    consts: Mapping[str, str]
    enums: Mapping[str, tuple[str, ...]]
    profile_schema_errors: Callable[[dict[str, Any]], list[str]]
    manifest_schema_errors: Callable[[dict[str, Any]], list[str]]
    profile_semantic_reasons: Callable[[dict[str, Any]], tuple[set[str], list[str]]]


CONTRACT_V0_1 = Contract(
    profile_schema_version="oa-profile/0.1",
    manifest_schema_version="oa-snapshot-manifest/0.1",
    fixture_root="tests/open_architecture/contract",
    pin_file="PIN.json",
    profile_schema_file="schema/oa-profile.v0.schema.json",
    manifest_schema_file="schema/oa-snapshot-manifest.v0.schema.json",
    patterns=PATTERNS,
    consts=CONSTS,
    enums=ENUMS,
    profile_schema_errors=_profile_schema_errors_v0_1,
    manifest_schema_errors=_manifest_schema_errors_v0_1,
    profile_semantic_reasons=_profile_semantic_reasons,
)

CONTRACTS: dict[str, Contract] = {
    CONTRACT_V0_1.profile_schema_version: CONTRACT_V0_1,
}


def supported_profile_schema_versions() -> list[str]:
    return sorted(CONTRACTS)


def supported_manifest_schema_versions() -> list[str]:
    return sorted({entry.manifest_schema_version for entry in CONTRACTS.values()})


def _version_problem(kind: str, value: Any, supported: list[str]) -> str:
    if value is _MISSING:
        problem = "is missing"
    elif not isinstance(value, str):
        problem = f"must be a string, got {type(value).__name__} {value!r}"
    else:
        problem = f"{value!r} is not supported"
    return f"schema_version: {kind} schema_version {problem} (supported: {', '.join(supported)})"


def contract_for(schema_version: Any) -> Contract:
    """The Contract for a profile ``schema_version``.

    Fails closed with ``profile_schema_invalid`` and a detail naming the
    supported versions when the value is not a registered version string.
    """
    if isinstance(schema_version, str) and schema_version in CONTRACTS:
        return CONTRACTS[schema_version]
    raise PublicationContractError(
        ["profile_schema_invalid"],
        [_version_problem("profile", schema_version, supported_profile_schema_versions())],
    )


def contract_for_profile(profile: dict[str, Any]) -> Contract:
    """The Contract selected by ``profile["schema_version"]`` (missing fails closed)."""
    return contract_for(profile.get("schema_version", _MISSING))


def contract_for_manifest(manifest: dict[str, Any]) -> Contract:
    """The Contract whose manifest schema version ``manifest["schema_version"]`` names.

    Fails closed with ``manifest_schema_invalid`` naming the supported versions.
    """
    version = manifest.get("schema_version", _MISSING)
    if isinstance(version, str):
        for entry in CONTRACTS.values():
            if entry.manifest_schema_version == version:
                return entry
    raise PublicationContractError(
        ["manifest_schema_invalid"],
        [_version_problem("manifest", version, supported_manifest_schema_versions())],
    )


def profile_schema_errors(profile: Any) -> list[str]:
    """Structural errors under the contract the profile's schema_version selects; empty means schema-valid."""
    if not isinstance(profile, dict):
        return ["<root>: is not an object"]
    try:
        entry = contract_for_profile(profile)
    except PublicationContractError as exc:
        return list(exc.details)
    return entry.profile_schema_errors(profile)


def manifest_schema_errors(manifest: Any) -> list[str]:
    """Structural errors under the contract the manifest's schema_version selects; empty means schema-valid."""
    if not isinstance(manifest, dict):
        return ["<root>: is not an object"]
    try:
        entry = contract_for_manifest(manifest)
    except PublicationContractError as exc:
        return list(exc.details)
    return entry.manifest_schema_errors(manifest)


def profile_reasons(profile: Any) -> tuple[list[str], list[str]]:
    """(sorted reason codes, details) for a profile; empty codes means valid.

    An unsupported or missing schema_version stops at ``profile_schema_invalid``:
    no version's semantic rules are applied to it.
    """
    reasons: set[str] = set()
    details = profile_schema_errors(profile)
    if details:
        reasons.add("profile_schema_invalid")
    if isinstance(profile, dict):
        try:
            entry = contract_for_profile(profile)
        except PublicationContractError:
            entry = None
        if entry is not None:
            sem_reasons, sem_details = entry.profile_semantic_reasons(profile)
            reasons |= sem_reasons
            details.extend(sem_details)
    return sorted(reasons), details


def manifest_reasons(manifest: Any, profile: Any) -> tuple[list[str], list[str]]:
    """(sorted reason codes, details) for a manifest against its profile."""
    reasons: set[str] = set()
    details = manifest_schema_errors(manifest)
    if details:
        reasons.add("manifest_schema_invalid")
    if not isinstance(manifest, dict) or not isinstance(profile, dict):
        if not isinstance(manifest, dict):
            reasons.add("manifest_schema_invalid")
        return sorted(reasons), details

    # The manifest must use the manifest schema version that the profile's
    # contract pairs with. Unsupported versions are already reported above.
    try:
        profile_contract = contract_for_profile(profile)
        manifest_contract = contract_for_manifest(manifest)
    except PublicationContractError:
        pass
    else:
        if manifest_contract is not profile_contract:
            reasons.add("manifest_schema_invalid")
            details.append(
                f"schema_version: manifest schema_version {manifest.get('schema_version')!r} does not "
                f"pair with profile schema_version {profile_contract.profile_schema_version!r} "
                f"(expected {profile_contract.manifest_schema_version!r})"
            )

    try:
        recomputed_profile = profile_digest(profile)
    except (TypeError, ValueError):
        recomputed_profile = None
    if manifest.get("profile_sha256") != recomputed_profile:
        reasons.add("profile_digest_mismatch")
        details.append("profile_sha256 does not match the recomputed profile digest")

    approval = manifest.get("approval")
    approved = approval.get("approved_profile_sha256") if isinstance(approval, dict) else None
    if approved is None or approved != manifest.get("profile_sha256"):
        reasons.add("approval_digest_mismatch")
        details.append("approval.approved_profile_sha256 does not equal profile_sha256")

    try:
        recomputed_snapshot = manifest_digest(manifest)
    except (TypeError, ValueError):
        recomputed_snapshot = None
    if manifest.get("snapshot_digest") != recomputed_snapshot:
        reasons.add("snapshot_digest_mismatch")
        details.append("snapshot_digest does not match the recomputed manifest digest")

    slug = manifest.get("profile_slug")
    version = manifest.get("profile_version")
    if slug != profile.get("project_slug"):
        reasons.add("profile_slug_mismatch")
        details.append("manifest profile_slug differs from profile project_slug")
    if manifest.get("snapshot_id") != f"{slug}@v{version}":
        reasons.add("snapshot_id_mismatch")
        details.append("snapshot_id must be '<profile_slug>@v<profile_version>'")

    parent = manifest.get("parent_snapshot_digest")
    if _is_int(version):
        if version == 1 and parent is not None:
            reasons.add("parent_digest_rule_violation")
            details.append("version 1 requires a null parent_snapshot_digest")
        if version > 1 and not (isinstance(parent, str) and _SHA256_RE.fullmatch(parent)):
            reasons.add("parent_digest_rule_violation")
            details.append("version > 1 requires a sha256 parent_snapshot_digest")

    approved_refs = {
        (_h(ref.get("repository")), _h(ref.get("commit_sha"))): ref
        for ref in _list_of_dicts(manifest.get("approved_public_source_refs"))
    }
    for rev in _list_of_dicts(profile.get("source_revisions")):
        key = (_h(rev.get("repository")), _h(rev.get("commit_sha")))
        ref = approved_refs.get(key)
        if ref is None:
            reasons.add("source_revision_not_approved")
            details.append(f"source revision {key!r} is not in approved_public_source_refs")
        elif (ref.get("license"), ref.get("license_ref")) != (
            rev.get("license"),
            rev.get("license_ref"),
        ):
            reasons.add("approved_ref_license_mismatch")
            details.append(f"licence fields for {key!r} differ between profile and manifest")

    return sorted(reasons), details


# -- Source anchors ----------------------------------------------------------


def split_lines(raw: bytes) -> list[bytes]:
    """Split raw blob bytes on LF only. Each line keeps its terminator (and any CR)."""
    lines: list[bytes] = []
    pos = 0
    while pos < len(raw):
        idx = raw.find(b"\n", pos)
        if idx == -1:
            lines.append(raw[pos:])
            break
        lines.append(raw[pos : idx + 1])
        pos = idx + 1
    return lines


def span_sha256(raw: bytes, start: int, end: int) -> str:
    """SHA-256 of the raw bytes of lines start..end (1-indexed, inclusive)."""
    if not isinstance(raw, bytes):
        raise PublicationContractError(["anchor_source_unreadable"], ["blob must be bytes"])
    lines = split_lines(raw)
    if not (_is_int(start) and _is_int(end)) or start < 1 or end < start or end > len(lines):
        raise PublicationContractError(
            ["anchor_span_out_of_range"], [f"span {start}..{end} outside 1..{len(lines)}"]
        )
    return sha256_digest(b"".join(lines[start - 1 : end]))


def verify_anchor(evidence: dict[str, Any], raw_file_bytes: bytes) -> None:
    """Raise unless the evidence span of ``raw_file_bytes`` hashes to content_sha256."""
    actual = span_sha256(raw_file_bytes, evidence.get("start_line"), evidence.get("end_line"))
    if actual != evidence.get("content_sha256"):
        raise PublicationContractError(
            ["anchor_hash_mismatch"], [f"evidence {evidence.get('id')!r}: span hash differs"]
        )


def directory_source_reader(root: str | Path) -> SourceReader:
    """Offline reader for ``root/<owner>/<repo>/<commit_sha>/<path>``; never fetches.

    Refuses any path that resolves outside ``root`` (``..`` or a symlink);
    a missing or unreadable file raises ``anchor_source_unreadable``.
    """
    root_resolved = Path(root).resolve()

    def read(repository: str, commit_sha: str, path: str) -> bytes:
        if not (
            isinstance(repository, str)
            and _REPOSITORY_RE.fullmatch(repository)
            and isinstance(commit_sha, str)
            and _COMMIT_RE.fullmatch(commit_sha)
            and isinstance(path, str)
            and path
        ):
            raise PublicationContractError(["anchor_source_unreadable"], ["invalid anchor locator"])
        owner, repo = repository.split("/", 1)
        target = (root_resolved / owner / repo / commit_sha / path).resolve()
        if not target.is_relative_to(root_resolved):
            raise PublicationContractError(
                ["anchor_source_outside_root"], [f"{path!r} resolves outside the reader root"]
            )
        try:
            return target.read_bytes()
        except OSError as exc:
            raise PublicationContractError(["anchor_source_unreadable"], [str(exc)]) from None

    return read


def pinned_github_url(evidence: dict[str, Any]) -> str:
    """Derive (never store) the pinned blob link, percent-encoding the path as UTF-8."""
    repository = evidence.get("repository")
    commit_sha = evidence.get("commit_sha")
    path = evidence.get("path")
    start, end = evidence.get("start_line"), evidence.get("end_line")
    if not (
        isinstance(repository, str)
        and _REPOSITORY_RE.fullmatch(repository)
        and isinstance(commit_sha, str)
        and _COMMIT_RE.fullmatch(commit_sha)
        and isinstance(path, str)
        and _PATH_RE.fullmatch(path)
        and _is_int(start)
        and _is_int(end)
        and 1 <= start <= end
    ):
        raise PublicationContractError(["invalid_anchor"], ["cannot derive a pinned link"])
    return (
        f"https://github.com/{repository}/blob/{commit_sha}/"
        f"{quote(path, safe='/', encoding='utf-8')}#L{start}-L{end}"
    )


# -- Fail-closed public export gate ------------------------------------------


def _walk(value: Any) -> Iterable[tuple[str | None, Any]]:
    if isinstance(value, dict):
        for key, item in value.items():
            yield key, item
            yield from _walk(item)
    elif isinstance(value, list):
        for item in value:
            yield None, item
            yield from _walk(item)


def _denylisted_key(key: str) -> bool:
    normalised = key.lower().replace("-", "_")
    if any(compound in normalised for compound in DENYLIST_KEY_COMPOUNDS):
        return True
    for token in re.split(r"[^a-z0-9]+", normalised):
        if token in DENYLIST_KEY_TOKENS or token.rstrip("s") in DENYLIST_KEY_TOKENS:
            return True
    return False


def _unsafe_string(text: str) -> bool:
    if _UNSAFE_CONTROL_RE.search(text) or _UNSAFE_FORMAT_RE.search(text):
        return True
    if _SCRIPT_RE.search(text):
        return True
    return any(marker in text for marker in UNSAFE_SUBSTRINGS)


def _content_reasons(document: Any) -> set[str]:
    reasons: set[str] = set()
    for key, value in _walk(document):
        if isinstance(key, str):
            if _denylisted_key(key):
                reasons.add("denylisted_key")
            if _unsafe_string(key):
                reasons.add("unsafe_string_content")
        if isinstance(value, str) and _unsafe_string(value):
            reasons.add("unsafe_string_content")
    if isinstance(document, str) and _unsafe_string(document):
        reasons.add("unsafe_string_content")
    return reasons


def _anchor_reasons(profile: dict[str, Any], source_reader: SourceReader | None) -> set[str]:
    if source_reader is None:
        return {"anchor_verification_unavailable"}
    reasons: set[str] = set()
    for ev in _list_of_dicts(profile.get("evidence")):
        locator = (ev.get("repository"), ev.get("commit_sha"), ev.get("path"))
        if not all(isinstance(part, str) for part in locator):
            reasons.add("anchor_source_unreadable")
            continue
        try:
            raw = source_reader(*locator)
        except Exception:  # noqa: BLE001 - fail closed on any reader failure
            reasons.add("anchor_source_unreadable")
            continue
        if not isinstance(raw, bytes):
            reasons.add("anchor_source_unreadable")
            continue
        try:
            verify_anchor(ev, raw)
        except PublicationContractError as exc:
            reasons.update(exc.reasons)
    return reasons


def _approval_reasons(manifest: dict[str, Any]) -> set[str]:
    approval = manifest.get("approval")
    if not isinstance(approval, dict):
        return {"approval_missing"}
    if not all(_nonempty_str(approval.get(field)) for field in APPROVAL_REQUIRED):
        return {"approval_missing"}
    return set()


def _license_reasons(profile: dict[str, Any], manifest: dict[str, Any]) -> set[str]:
    refs = _list_of_dicts(profile.get("source_revisions")) + _list_of_dicts(
        manifest.get("approved_public_source_refs")
    )
    if not refs:
        return {"license_basis_missing"}
    for ref in refs:
        if not (_nonempty_str(ref.get("license")) and _nonempty_str(ref.get("license_ref"))):
            return {"license_basis_missing"}
    attribution = manifest.get("license_attribution")
    if not (
        isinstance(attribution, dict)
        and _nonempty_str(attribution.get("basis"))
        and _nonempty_str(attribution.get("attribution_text"))
    ):
        return {"license_basis_missing"}
    return set()


def _private_source_reasons(profile: dict[str, Any], manifest: dict[str, Any]) -> set[str]:
    approved = _list_of_dicts(manifest.get("approved_public_source_refs"))
    approved_pairs = {(_h(r.get("repository")), _h(r.get("commit_sha"))) for r in approved}
    approved_repos = {_h(r.get("repository")) for r in approved}
    reasons: set[str] = set()
    for rev in _list_of_dicts(profile.get("source_revisions")):
        if (_h(rev.get("repository")), _h(rev.get("commit_sha"))) not in approved_pairs:
            reasons.add("private_source")
    upstream = profile.get("upstream_url")
    if not isinstance(upstream, str):
        return reasons | {"private_source"}
    parts = urlsplit(upstream)
    repo_path = parts.path.strip("/")
    if (
        parts.scheme != "https"
        or parts.netloc != "github.com"
        or parts.query
        or parts.fragment
        or repo_path not in approved_repos
    ):
        reasons.add("private_source")
    return reasons


def _bundle_file_reasons(bundle_dir: Path) -> set[str]:
    if not bundle_dir.is_dir():
        return {"bundle_file_set_invalid"}
    entries = list(bundle_dir.iterdir())
    if {entry.name for entry in entries} != BUNDLE_FILES:
        return {"bundle_file_set_invalid"}
    if any(entry.is_symlink() or not entry.is_file() for entry in entries):
        return {"bundle_file_set_invalid"}
    return set()


def _load_bundle_file(path: Path, unparseable_code: str) -> tuple[Any, set[str]]:
    if path.is_symlink() or not path.is_file():
        return None, {unparseable_code}
    try:
        return load_json_file(path), set()
    except PublicationContractError as exc:
        return None, {unparseable_code, *exc.reasons}
    except OSError:
        return None, {unparseable_code}


def check_publishable(
    bundle_dir: str | Path,
    *,
    source_reader: SourceReader | None,
    allow_synthetic: bool = False,
) -> list[str]:
    """Return sorted reason codes; an empty list is the only pass.

    ``source_reader`` has no default: ``None`` fails with
    ``anchor_verification_unavailable``.
    """
    bundle = Path(bundle_dir)
    reasons: set[str] = set()

    reasons |= _bundle_file_reasons(bundle)

    profile, profile_load = _load_bundle_file(bundle / "profile.json", "profile_unparseable")
    manifest, manifest_load = _load_bundle_file(bundle / "manifest.json", "manifest_unparseable")
    reasons |= profile_load | manifest_load

    if profile_load == set():
        reasons.update(profile_reasons(profile)[0])
    if manifest_load == set():
        reasons.update(manifest_reasons(manifest, profile if profile_load == set() else None)[0])

    profile_dict = profile if isinstance(profile, dict) else {}
    manifest_dict = manifest if isinstance(manifest, dict) else {}

    if isinstance(profile, dict):
        reasons |= _anchor_reasons(profile, source_reader)
    elif source_reader is None:
        reasons.add("anchor_verification_unavailable")

    reasons |= _approval_reasons(manifest_dict)
    reasons |= _license_reasons(profile_dict, manifest_dict)
    if manifest_dict.get("cohort_declaration") != COHORT_DECLARATION:
        reasons.add("active_holdout_risk")

    reasons |= _private_source_reasons(profile_dict, manifest_dict)

    reasons |= _content_reasons(profile)
    reasons |= _content_reasons(manifest)

    if manifest_dict.get("synthetic") is not False and not allow_synthetic:
        reasons.add("synthetic_bundle")

    return sorted(reasons)
