"""The operator's rules of 2026-12-29 for the website hand-off (handoff_oa_profile.py).

An export is handed off only with the engine's record of a kept run and of the selection rule the
attempt started under. A version the site never published counts only through its sealed
manifest.json; one source repository is listed under one name; and each exception needs a file the
operator wrote that names the digests. The two editorial files are drafted as far as no judgement is
needed. Nothing here changes a bundle, and only a manifest of an unpublished version is ever read.

The files and what each rule compares: docs/site/open-architecture-generator.md, "Website hand-off
script".
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import build_oa_profile as builder
import oa_profile_contract as contract

HANDOFF_RECORD_VERSION = "oa-handoff-record/0.1"
APPROVAL_VERSION = "oa-handoff-approval/0.1"
RULE_REL = "docs/site/open-architecture-selection-rule.md"
UNPUBLISHED_PARENT = "unpublished_parent"
SHARED_REPOSITORY = "shared_source_repository"

_RECORD_KEYS = {"handoff_record_version", "snapshot_digest", "run", "selection_rule"}
_APPROVAL_KEYS = {"approval_version", "exception", "approval_ref", "approved_by", "approval_date", "slug"}
_EXCEPTION_KEYS = {
    UNPUBLISHED_PARENT: {"snapshot_digests"},
    SHARED_REPOSITORY: {"snapshot_digest", "repository", "other_slugs"},
}
_RULE_VERSION_RE = re.compile(rb"^Rule version: `([^`\r\n]+)`", re.MULTILINE)
# A [project, decision] item of adr-examples.json, which keeps each one on its own line.
_PAIR_RE = re.compile(r'\[\n\s*("(?:[^"\\]|\\.)*"),\n\s*("(?:[^"\\]|\\.)*")\n\s*\]')


class Refused(Exception):
    pass


def _load(path: Path, what: str) -> Any:
    try:
        return contract.load_json_file(path)
    except (contract.PublicationContractError, OSError, ValueError) as exc:
        raise Refused(f"the {what} {path} cannot be read: {exc}") from None


# -- kept run and selection rule -------------------------------------------------


def check_handoff_record(path: Path | None, snapshot_digest: str, rule: bytes) -> None:
    """Refuse an export that the engine's hand-off record does not show to be from a kept run."""
    if path is None:
        raise Refused("--handoff-record is required: without it nothing shows that this export is from a "
                      "kept run")
    record = _load(path, "hand-off record")
    if not isinstance(record, dict) or record.get("run") != "kept":
        raise Refused(f'the hand-off record {path} does not mark this export as from a kept run ("run": "kept")')
    if set(record) != _RECORD_KEYS or record["handoff_record_version"] != HANDOFF_RECORD_VERSION:
        raise Refused(f"the hand-off record {path} is not an {HANDOFF_RECORD_VERSION} record with exactly "
                      f"{', '.join(sorted(_RECORD_KEYS))}")
    if record["snapshot_digest"] != snapshot_digest:
        raise Refused(f"the hand-off record {path} is for snapshot {record['snapshot_digest']}, not this "
                      f"export's {snapshot_digest}")
    found = _RULE_VERSION_RE.search(rule)
    if found is None:
        raise Refused(f"{RULE_REL} names no selection rule version")
    site = {"version": found[1].decode("utf-8", "replace"), "sha256": contract.sha256_digest(rule)}
    if record["selection_rule"] != site:
        raise Refused(f"the selection rule the attempt recorded at start is not the site's: it recorded "
                      f"{record['selection_rule']}, and {RULE_REL} as committed here is {site}. The rule has "
                      "changed since, or the record was taken from another file")


# -- versions the site never published -------------------------------------------


def _sealed_manifest(path: Path, what: str) -> dict[str, Any]:
    """A manifest.json that holds together by itself: shape, its own digest and its approval."""
    manifest = _load(path, what)
    problems = contract.manifest_schema_errors(manifest)
    if problems:
        raise Refused(f"{path} is not a sealed manifest: {problems[0]}")
    if manifest["snapshot_digest"] != contract.manifest_digest(manifest):
        raise Refused(f"{path}: snapshot_digest is not the digest of this manifest")
    if manifest["approval"]["approved_profile_sha256"] != manifest["profile_sha256"]:
        raise Refused(f"{path}: the approval does not name its profile")
    if manifest["synthetic"] is not False:
        raise Refused(f"{path} is a synthetic manifest")
    if manifest["snapshot_id"] != f"{manifest['profile_slug']}@v{manifest['profile_version']}":
        raise Refused(f"{path}: snapshot_id does not match its project and version")
    return manifest


def _supplied(paths: list[Path], slug: str, version: int) -> dict[int, dict[str, Any]]:
    out: dict[int, dict[str, Any]] = {}
    for path in paths:
        manifest = _sealed_manifest(path, "earlier manifest")
        found = manifest["profile_version"]
        if manifest["profile_slug"] != slug or found >= version:
            raise Refused(f"{path} is {manifest['snapshot_id']}, not an earlier version of {slug}@v{version}")
        if found in out:
            raise Refused(f"version {found} of {slug} is given more than once")
        out[found] = manifest
    return out


def folder_manifest(folder: Path, slug: str, number: int) -> dict[str, Any]:
    """The manifest of one published version folder, which must hold that version and nothing else."""
    where = "/".join([*builder.DATA_SUBDIR, "bundles", slug, f"v{number}"])
    names = sorted(path.name for path in folder.iterdir())
    if names != ["manifest.json", "profile.json"]:
        raise Refused(f"{where} must hold manifest.json and profile.json only, and holds {', '.join(names)}")
    manifest = _sealed_manifest(folder / "manifest.json", "published manifest")
    if (manifest["profile_slug"], manifest["profile_version"]) != (slug, number):
        raise Refused(f"the manifest of {slug} version {number} is {manifest['snapshot_id']}")
    try:
        digest = contract.profile_digest(contract.load_json_file(folder / "profile.json"))
    except (contract.PublicationContractError, OSError, ValueError) as exc:
        raise Refused(f"{where}/profile.json cannot be read: {exc}") from None
    if digest != manifest["profile_sha256"]:
        raise Refused(f"{where}/profile.json is not the profile its manifest names")
    return manifest


def published_state(slug: str, listed: dict[str, Any] | None,
                    folders: dict[int, dict[str, Any]]) -> dict[str, Any] | None:
    """What is already published: the listing on origin/main, or without one its newest version folder.

    The folders must form one chain and agree with the listing.
    """
    for number in sorted(folders):
        lower = folders.get(number - 1)
        if lower and folders[number]["parent_snapshot_digest"] != lower["snapshot_digest"]:
            raise Refused(f"the version folders of {slug} are not one chain: parent_snapshot_digest of version "
                          f"{number} is not the digest of version {number - 1}")
    top = max(folders, default=None)
    if listed is None:
        if top is None:
            return None
        return {"slug": slug, "profile_version": top, "snapshot_digest": folders[top]["snapshot_digest"],
                "snapshot_id": folders[top]["snapshot_id"]}
    if top != listed["profile_version"] or folders[top]["snapshot_digest"] != listed["snapshot_digest"]:
        raise Refused(f"the version folders of {slug} on origin/main do not match its listing there: the newest "
                      f"one (v{top}) is not the published {listed['snapshot_id']}. Change the listing or the folders "
                      "in a pull request to main so that they agree, then run again")
    return listed


def check_chain(manifest: dict[str, Any], folders: dict[int, dict[str, Any]], paths: list[Path]) -> list[str]:
    """The snapshot digests of versions 1 to this one, each naming the one before it as its parent.

    A version with a published folder is taken from it; any other, from --earlier-manifest.
    """
    slug, version = manifest["profile_slug"], manifest["profile_version"]
    supplied = _supplied(paths, slug, version)
    chain: list[str] = []
    for number in range(1, version):
        if number in folders:
            earlier = folders[number]
            if supplied.get(number, earlier) != earlier:
                raise Refused(f"--earlier-manifest for version {number} differs from the one on the site")
        elif number in supplied:
            earlier = supplied[number]
        else:
            raise Refused(f"version {number} of {slug} is not on the site: pass its sealed manifest.json with "
                          "--earlier-manifest")
        if chain and earlier["parent_snapshot_digest"] != chain[-1]:
            raise Refused(f"parent_snapshot_digest of version {number} is not the digest of version {number - 1}")
        chain.append(earlier["snapshot_digest"])
    if chain and manifest["parent_snapshot_digest"] != chain[-1]:
        raise Refused(f"parent_snapshot_digest of {manifest['snapshot_id']} is not the digest of version "
                      f"{version - 1}")
    return [*chain, manifest["snapshot_digest"]]


# -- the operator's approvals ----------------------------------------------------


def _is_date(value: Any) -> bool:
    if not (isinstance(value, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def load_approvals(paths: list[Path], slug: str, snapshot_digest: str) -> list[dict[str, Any]]:
    """Approval files, each of which must be complete and name this very snapshot."""
    approvals = []
    for path in paths:
        approval = _load(path, "approval")
        kind = approval.get("exception") if isinstance(approval, dict) else None
        keys = _EXCEPTION_KEYS.get(kind) if isinstance(kind, str) else None
        if keys is None or set(approval) != _APPROVAL_KEYS | keys or approval["approval_version"] != APPROVAL_VERSION:
            raise Refused(f"the approval {path} is not an {APPROVAL_VERSION} file for "
                          f"{' or '.join(sorted(_EXCEPTION_KEYS))} with exactly its fields")
        if not all(isinstance(approval[k], str) and approval[k].strip() for k in ("approval_ref", "approved_by")) \
                or not _is_date(approval["approval_date"]):
            raise Refused(f"the approval {path} needs approval_ref, approved_by and an approval_date "
                          "(YYYY-MM-DD)")
        # One day of slack, as for the run date: a date written in UTC can be a day ahead.
        if date.fromisoformat(approval["approval_date"]) > date.today() + timedelta(days=1):
            raise Refused(f"the approval {path} is dated {approval['approval_date']}, which is in the future")
        if kind == UNPUBLISHED_PARENT:
            digests = approval["snapshot_digests"]
            named = digests[-1] if isinstance(digests, list) and digests else None
        else:
            named = approval["snapshot_digest"]
        if approval["slug"] != slug or named != snapshot_digest:
            raise Refused(f"the approval {path} is not for this export ({slug}, {snapshot_digest})")
        approvals.append(approval)
    return approvals


def parent_approval(approvals: list[dict[str, Any]], chain: list[str]) -> dict[str, Any] | None:
    return next((a for a in approvals
                 if a["exception"] == UNPUBLISHED_PARENT and a["snapshot_digests"] == chain), None)


# -- one source repository, one name ---------------------------------------------


def repository_key(name: str) -> str:
    """One key for every spelling of a repository: case and a trailing .git do not count."""
    key = name.casefold()
    while key.endswith(".git"):
        key = key.removesuffix(".git")
    return key


def shared_repositories(manifest: dict[str, Any], cited: dict[str, set[Path]]) -> dict[str, list[str]]:
    """Source repositories of this export that another project cites, under any spelling.

    ``cited`` holds, for each project that is listed or has version folders, its manifests.
    """
    wanted = {repository_key(ref["repository"]): ref["repository"] for ref in manifest["approved_public_source_refs"]}
    shared: dict[str, list[str]] = {}
    for slug, paths in sorted(cited.items()):
        if slug == manifest["profile_slug"]:
            continue
        theirs: set[str] = set()
        for path in sorted(paths):
            try:
                refs = contract.load_json_file(path)["approved_public_source_refs"]
                theirs |= {repository_key(ref["repository"]) for ref in refs}
            except (contract.PublicationContractError, OSError, ValueError, KeyError, TypeError,
                    AttributeError) as exc:
                raise Refused(f"the source repositories of the project {slug} cannot be read, so they cannot be "
                              f"compared: {exc}") from None
        for key in sorted(wanted.keys() & theirs):
            shared.setdefault(wanted[key], []).append(slug)
    return shared


def shared_approvals(shared: dict[str, list[str]], approvals: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The approval that covers each shared repository, or a refusal."""
    used = []
    for repository, slugs in sorted(shared.items()):
        match = next((
            a for a in approvals
            if a["exception"] == SHARED_REPOSITORY
            and isinstance(a["repository"], str) and repository_key(a["repository"]) == repository_key(repository)
            and isinstance(a["other_slugs"], list) and all(isinstance(s, str) for s in a["other_slugs"])
            and sorted(a["other_slugs"]) == sorted(slugs)
        ), None)
        if match is None:
            raise Refused(f"{repository} is already listed as {', '.join(slugs)}. Listing it again needs an "
                          f"operator-written {SHARED_REPOSITORY} approval (--approval) naming this snapshot, "
                          "the repository and those names")
        used.append(match)
    return used


# -- editorial drafts ------------------------------------------------------------


@dataclass
class Drafts:
    """What the two editorial files become, and what a writer still has to look at."""

    files: dict[Path, bytes] = field(default_factory=dict)
    dropped: list[str] = field(default_factory=list)  # presentation fields written for the previous version
    removed: list[str] = field(default_factory=list)  # ADR placements the new version no longer supports
    removed_groups: list[str] = field(default_factory=list)  # ADR groups that this left empty
    carried: list[str] = field(default_factory=list)  # ADR placements kept from the previous version


def dump_presentation(data: Any) -> bytes:
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def dump_adr_examples(data: Any) -> bytes:
    text = json.dumps(data, indent=2, ensure_ascii=False)
    return (_PAIR_RE.sub(r"[\1, \2]", text) + "\n").encode("utf-8")


def _editorial(path: Path, key: str) -> dict[str, Any] | None:
    """An editorial file of the expected shape, or None: the builder then says what is wrong with it."""
    try:
        data = contract.load_json_file(path)
    except (contract.PublicationContractError, OSError, ValueError):
        return None
    items = data.get(key) if isinstance(data, dict) else None
    return data if isinstance(items, list) and all(isinstance(x, dict) for x in items) else None


def _committed_record(data: bytes | None, slug: str) -> Any:
    try:
        records = contract.load_json_strict(data or b"")["profiles"]
        return next((record for record in records if record.get("slug") == slug), None)
    except (contract.PublicationContractError, KeyError, TypeError, AttributeError):
        return None


def _draft_presentation(drafts: Drafts, entry: dict[str, Any], previous: dict[str, Any] | None,
                        committed: bytes | None) -> None:
    """An empty record for a new snapshot. Its wording and choices are a writer's to make."""
    data = _editorial(builder.PRESENTATION_PATH, "profiles")
    if data is None:
        return
    records = data["profiles"]
    empty = {"slug": entry["slug"], "snapshot_digest": entry["snapshot_digest"]}
    found = [i for i, record in enumerate(records) if record.get("slug") == entry["slug"]]
    if not found:
        records.append(empty)
    elif len(found) == 1 and previous and previous["snapshot_digest"] != entry["snapshot_digest"] \
            and records[found[0]].get("snapshot_digest") == previous["snapshot_digest"]:
        # Only the record of the version being replaced; any other digest may be somebody's draft.
        if records[found[0]] != _committed_record(committed, entry["slug"]):
            raise Refused(f"the record of {entry['slug']} in data/open-architecture/presentation.json is not as "
                          "committed and would be replaced: commit or discard the change first")
        drafts.dropped = sorted(set(records[found[0]]) - set(empty))
        records[found[0]] = empty
    else:
        return
    drafts.files[builder.PRESENTATION_PATH] = dump_presentation(data)


def _draft_adr_examples(drafts: Drafts, profile: dict[str, Any], slug: str) -> None:
    """Take out placements the new version cannot keep. Placing a decision takes judgement, so none is added."""
    data = _editorial(builder.ADR_EXAMPLES_PATH, "groups")
    if data is None or not all(isinstance(g.get("items"), list) for g in data["groups"]):
        return
    evidence = {item["id"]: item for item in profile["evidence"]}
    eligible = {d["id"] for d in profile["decisions"] if builder.adr_example_eligible(d, evidence)}
    groups = []
    for group in data["groups"]:
        stay = []
        for item in group["items"]:
            # A malformed item is left for the builder to refuse.
            ours = isinstance(item, list) and len(item) == 2 and item[0] == slug and isinstance(item[1], str)
            if not ours:
                stay.append(item)
            elif item[1] in eligible:
                drafts.carried.append(item[1])
                stay.append(item)
            else:
                drafts.removed.append(item[1])
        if stay or not group["items"]:
            groups.append({**group, "items": stay})
        else:
            drafts.removed_groups.append(str(group.get("id")))
    if drafts.removed:
        data["groups"] = groups
        drafts.files[builder.ADR_EXAMPLES_PATH] = dump_adr_examples(data)


def draft_editorial(profile: dict[str, Any], entry: dict[str, Any], previous: dict[str, Any] | None,
                    committed_presentation: bytes | None) -> Drafts:
    drafts = Drafts()
    _draft_presentation(drafts, entry, previous, committed_presentation)
    if previous and previous["snapshot_digest"] != entry["snapshot_digest"]:
        _draft_adr_examples(drafts, profile, entry["slug"])
    return drafts
