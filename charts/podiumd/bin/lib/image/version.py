"""Find and update values.yaml image pins by repository basename within a top-level key (or MULTIPLE).

Covers one image pinned in several places; update-component-version uses it
too, as a component's images may be named differently (zgw-office-addin).
"""

import sys

from collections.abc import Iterable
from pathlib import Path
from typing import TypedDict

from lib.chart.chart_yaml import ChartDependency
from lib.chart.chart_yaml import chart_dir_dependencies
from lib.chart.registered_paths import registered_image_reference
from lib.chart.values_tree_primitives import dotted_key_path
from lib.chart.values_tree_primitives import find_dependency
from lib.chart.values_tree_primitives import is_same_name
from lib.chart.values_tree_primitives import replace_scalar_value
from lib.chart.values_tree_primitives import values_key_of
from lib.image.digests import DigestPin
from lib.image.digests import ImagePin
from lib.image.digests import VersionPin
from lib.image.digests import image_pins
from lib.image.digests import pin_text
from lib.image.digests import scan_digest_pins
from lib.image.digests import scan_version_pins
from lib.image.digests import sync_reference_comments
from lib.registry import TagCheck
from lib.registry import check_repositories_at
from lib.settings import digest_pinning_exceptions
from lib.yaml_types import parse_yaml_mapping


class PinUpdate(TypedDict):
    """One values.yaml pin update_image_version rewrote.

    `reference` is the repository part of a registered image reference string
    (registered_image_reference), kept as written; None for a "tag:" pin.
    """

    line: int
    repository: str
    old_version: str
    old_digest: str
    new_version: str
    new_digest: str
    reference: str | None


def image_basename(repository: str) -> str:
    """The last "/" segment of `repository`, e.g. "curl" for "curlimages/curl"."""
    return repository.rstrip("/").rsplit("/", 1)[-1]


def find_matches(lines: list[str], basename: str) -> list[DigestPin]:
    """Every scan_digest_pins() pin whose resolved repository has this basename.

    Pins relying on a subchart-default repository never match.
    """
    return _with_basename(scan_digest_pins(lines), basename)


def find_matches_any_tag(lines: list[str], basename: str) -> list[VersionPin]:
    """find_matches over scan_version_pins, so bare tags match too.

    Only for release-table comparisons (the CSV has no digests); writers and
    digest checks must use find_matches.
    """
    return _with_basename(scan_version_pins(lines), basename)


def _with_basename[PinT: (DigestPin, VersionPin)](pins: list[PinT], basename: str) -> list[PinT]:
    """The `pins` whose resolved repository has this basename."""
    return [pin for pin in pins if pin["repository"] and is_same_name(image_basename(pin["repository"]), basename)]


def basenames_under_scope(lines: list[str], scope_key: str) -> dict[str, list[DigestPin]]:
    """{basename: [pin, ...]} for every digest pin under top-level `scope_key` ending in "...tag"."""
    return _group_by_basename_in_scope(lines, scan_digest_pins(lines), scope_key)


def basenames_under_scope_any_tag(lines: list[str], scope_key: str) -> dict[str, list[VersionPin]]:
    """basenames_under_scope over scan_version_pins, so bare tags count too.

    For release-table comparisons, and as the export's fallback when a scope
    has no digest pin at all (e.g. omc, whose subchart can't take a digest).
    """
    return _group_by_basename_in_scope(lines, scan_version_pins(lines), scope_key)


def _group_by_basename_in_scope[PinT: (DigestPin, VersionPin)](
    lines: list[str], pins: list[PinT], scope_key: str
) -> dict[str, list[PinT]]:
    """{basename: [pin, ...]} for the `pins` whose values.yaml path is
    under top-level `scope_key` (ignoring case, like find_matches_in_
    scope) and ends in "...tag"."""
    result: dict[str, list[PinT]] = {}
    for pin in pins:
        if not pin["repository"]:
            continue
        path = dotted_key_path(lines, pin["line"] - 1).split(".")
        if not is_same_name(path[0], scope_key) or path[-1] != "tag":
            continue
        result.setdefault(image_basename(pin["repository"]), []).append(pin)
    return result


def scoped_basename_repository(lines: list[str], scope_key: str, basename: str) -> str | None:
    """The one repository <scope_key>.<image-basename> resolves to in `lines`, or None.

    Scoped match first, else the unscoped find_matches_any_tag (e.g.
    keycloak-config-cli lives under "keycloak", not "keycloak-operator").
    None if several distinct repositories match: basenames can collide
    ("redis" is both global.images.redis and quay.io/opstree/redis), and
    callers use this as a trusted anchor across chart states.
    """
    scoped = basenames_under_scope_any_tag(lines, scope_key).get(basename)
    pins = scoped or find_matches_any_tag(lines, basename)
    if not pins:
        return None
    repos = {pin["repository"] for pin in pins if pin["repository"]}
    return next(iter(repos)) if len(repos) == 1 else None


# release-table.csv's key for a base image shared via global.images rather than owned by one component.
MULTIPLE_KEY = "MULTIPLE"
GLOBAL_IMAGES_SCOPE = "global"


def resolve_key_scope(key: str, deps: list[ChartDependency]) -> str:
    """The top-level values.yaml key for CLI <key>, mapping a dependency's name or alias to it.

    MULTIPLE_KEY and keys matching no dependency (components defined in
    podiumd itself, typos) pass through; resolve_scoped_matches reports a bad one.
    """
    if is_same_name(key, MULTIPLE_KEY):
        return MULTIPLE_KEY
    dep = find_dependency(deps, key)
    return key if dep is None else values_key_of(dep)


def _is_in_scope(top_key: str, repository: str | None, scope_key: str, basename: str) -> bool:
    """Whether a pin under top-level `top_key` with `repository` is <scope_key> <basename> (ignoring case)."""
    return bool(repository) and is_same_name(image_basename(repository), basename) and is_same_name(top_key, scope_key)


def _scope_key(key: str) -> str:
    """The top-level values.yaml key CLI <key> searches: global for MULTIPLE_KEY."""
    return GLOBAL_IMAGES_SCOPE if is_same_name(key, MULTIPLE_KEY) else key


def _require_one_repository(matches: list[ImagePin], key: str, basename: str) -> list[ImagePin]:
    """`matches`, or SystemExit if it is empty or holds more than one distinct repository."""
    if not matches:
        msg = f"error: no image pin with image basename '{basename}' found under '{key}'"
        sys.exit(msg)
    repositories = {str(match["repository"]) for match in matches}
    if len(repositories) > 1:
        msg = (
            f"error: '{basename}' under '{key}' is not unique — "
            f"{len(repositories)} distinct repositories match: "
            f"{', '.join(sorted(repositories))}"
        )
        sys.exit(msg)
    return matches


def version_digest_pins(chart_dir: Path, text: str, deps: list[ChartDependency]) -> list[ImagePin]:
    """image_pins of values.yaml `text` whose version field holds the digest ("<version>@sha256:<digest>").

    The pins <key> <image-basename> names and write_pin_updates rewrites; a
    digest in a registered sibling field (keycloak's "sha:") is fix-image-digests' to write.
    """
    sibling_digests = {
        path for path, exception in digest_pinning_exceptions(chart_dir).items() if exception.get("sibling_field")
    }
    return [pin for pin in image_pins(chart_dir, text, deps) if pin["digest"] and pin["path"] not in sibling_digests]


def resolve_scoped_matches(pins: list[ImagePin], key: str, basename: str) -> list[ImagePin]:
    """The `pins` <key> <image-basename> identify; <key> is a top-level key or "MULTIPLE" (global.images).

    Raises SystemExit if nothing matches or more than one distinct
    repository does.
    """
    scope_key = _scope_key(key)
    matches = [pin for pin in pins if _is_in_scope(pin["path"][0], pin["repository"], scope_key, basename)]
    return _require_one_repository(matches, key, basename)


def check_basename_version(pins: list[ImagePin], key: str, basename: str, new_version: str) -> list[TagCheck]:
    """Read-only registry check of new_version for <key> <image-basename>'s single repository in `pins`.

    Raises SystemExit if <key> <image-basename> doesn't resolve uniquely.
    """
    matches = resolve_scoped_matches(pins, key, basename)
    return list(check_repositories_at((str(match["repository"]) for match in matches), new_version).values())


def _resolve_pending_digests(pending: list[ImagePin], new_version: str, known: Iterable[TagCheck]) -> dict[str, str]:
    """{repository: digest} at new_version for each distinct repository in `pending` (check_repositories_at).

    Raises SystemExit if new_version is missing upstream, before anything is written.
    """
    repositories = (str(match["repository"]) for match in pending)
    digests: dict[str, str] = {}
    for repository, check in check_repositories_at(repositories, new_version, known).items():
        digest = check["digest"]
        if not check["exists"] or not digest:
            msg = f"error: {check['host']}/{check['repo_path']}:{new_version} not found upstream"
            sys.exit(msg)
        digests[repository] = digest
    return digests


def plan_image_version_update(
    values_path: Path, key: str, basename: str, new_version: str, *, known: Iterable[TagCheck] = ()
) -> list[PinUpdate]:
    """The pin updates update_image_version would write, resolved but not written.

    Returns one dict per line to change, in file order ([] if all current).
    `known`: registry checks already made, reused by check_repositories_at at the same tag.
    Raises SystemExit if <key> <image-basename> doesn't resolve uniquely or
    new_version doesn't exist upstream.
    """
    chart_dir = values_path.parent
    text = values_path.read_text(encoding="utf-8")
    pins = version_digest_pins(chart_dir, text, chart_dir_dependencies(chart_dir))
    pending = [match for match in resolve_scoped_matches(pins, key, basename) if match["version"] != new_version]
    if not pending:
        return []
    digests = _resolve_pending_digests(pending, new_version, known)
    values = parse_yaml_mapping(text, "values.yaml")
    updates: list[PinUpdate] = []
    for match in pending:
        repository = str(match["repository"])
        reference = registered_image_reference(values, match["path"], chart_dir)
        updates.append(
            {
                "line": match["line"],
                "repository": repository,
                "old_version": match["version"],
                "old_digest": f"sha256:{match['digest']}",
                "new_version": new_version,
                "new_digest": digests[repository],
                "reference": None if reference is None else reference.repository,
            }
        )
    return updates


def print_pin_updates(updates: list[PinUpdate]) -> None:
    """Print each planned pin update: its values.yaml line, repository and old and new pin."""
    for update in updates:
        print(f"  values.yaml:{update['line']}  ({update['repository']})")
        print(f"    {pin_text(update['old_version'], update['old_digest'])}")
        print(f"    {pin_text(update['new_version'], update['new_digest'])}")


def write_pin_updates(values_path: Path, updates: list[PinUpdate]) -> None:
    """Write `updates` (from plan_image_version_update) into values_path."""
    if not updates:
        return
    lines = values_path.read_text(encoding="utf-8").splitlines(keepends=True)
    for update in updates:
        line_index = update["line"] - 1
        value = pin_text(update["new_version"], update["new_digest"])
        if update["reference"] is not None:
            value = f"{update['reference']}:{value}"
        lines[line_index] = replace_scalar_value(lines[line_index], value)
    # The "# host/repo:tag[@sha256:...]" reference comment above a bumped pin names the same pin.
    text, _ = sync_reference_comments("".join(lines), {update["line"] for update in updates})
    values_path.write_text(text, encoding="utf-8")


def update_image_version(values_path: Path, key: str, basename: str, new_version: str) -> list[PinUpdate]:
    """Update every pin <key> <image-basename> resolves to to new_version, resolving digests before writing.

    Resolving first means a bad version never leaves values.yaml half-updated.
    Returns one dict per changed line, in file order ([] if all current):
        {"line", "repository", "old_version", "old_digest",
         "new_version", "new_digest"}

    Raises SystemExit if <key> <image-basename> doesn't resolve uniquely or
    new_version doesn't exist upstream.
    """
    changes = plan_image_version_update(values_path, key, basename, new_version)
    write_pin_updates(values_path, changes)
    return changes
