"""Report-only check that every digest-pinned image in values.yaml matches its live upstream digest."""

import re

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC
from datetime import datetime
from pathlib import Path
from typing import Literal
from typing import NamedTuple
from typing import TypedDict
from urllib.error import HTTPError
from urllib.error import URLError

from lib.chart.chart_yaml import ChartDependency
from lib.chart.chart_yaml import chart_dir_dependencies
from lib.chart.pull_and_subchart_resolution import resolved_digest_pin
from lib.chart.registered_paths import split_version_fields
from lib.chart.repo_and_path_resolution import RepositoryResolver
from lib.chart.repo_and_path_resolution import repo_group_key_of
from lib.chart.repo_and_path_resolution import split_repository_keys
from lib.chart.values_tree_primitives import ValuesPath
from lib.chart.yaml_alias_groups import scalar_lines_in_text
from lib.cli import noun_for
from lib.registry import UNVERIFIABLE_HOSTS
from lib.registry import is_sliding_tag
from lib.registry import parse_repo
from lib.registry import registry_tag_exists
from lib.repo_access_cache import cache_entry_is_fresh as repo_access_entry_is_fresh
from lib.repo_access_cache import cache_key as repo_access_cache_key
from lib.repo_access_cache import load_cache as load_repo_access_cache
from lib.repo_access_cache import save_cache as save_repo_access_cache
from lib.settings import DigestPinningException
from lib.settings import digest_pinning_exceptions
from lib.settings import repo_access_cache_ttl_minutes
from lib.upgradedoc.app_version_and_image_paths import chart_image_paths
from lib.yaml_types import parse_yaml_mapping

# One "tag:" pin, quoted or bare, optionally with an "&anchor"; digest None for a bare
# tag ("tag: <version>[@sha256:<digest>]"). scan_digest_pins keeps the pins with a digest.
# An alias ("tag: *anchor") has no value to read and doesn't match. This line scan serves
# lib.image.version (update-image-version, the release table); the image checks use
# scan_image_pins, which also sees sibling digests and version fields without "tag:".
VERSION_PIN_RE = re.compile(
    r'^(?P<indent>\s*)tag:\s*(?:&\S+\s+)?"?(?P<version>[\w][\w.\-]*)(?:@sha256:(?P<digest>[0-9a-f]{64}))?"?\s*(?:#.*)?$'
)
# The same pin under any key, for the registered split fields (see split_version_fields).
KEYED_VERSION_PIN_RE = re.compile(
    r'^(?P<indent>\s*)(?P<key>\w+):\s*(?:&\S+\s+)?"?'
    r'(?P<version>[\w][\w.\-]*)(?:@sha256:(?P<digest>[0-9a-f]{64}))?"?\s*(?:#.*)?$'
)
# An active sibling "repository:" key, "&anchor" tolerated.
ACTIVE_REPO_RE = re.compile(
    r'^(?P<indent>\s*)repository:\s*(?:&\S+\s+)?"?(?P<repo>[\w][\w.\-]*(?:/[\w.\-]+)*)"?\s*(?:#.*)?$'
)
# An active sibling "registry:" key (split host style, e.g. redis-ha's opstree/redis).
# podiumd.image renders both styles the same, so resolve_pin_repo must honour it.
ACTIVE_REGISTRY_RE = re.compile(r'^(?P<indent>\s*)registry:\s*(?:&\S+\s+)?"?(?P<registry>[\w][\w.\-]*)"?\s*(?:#.*)?$')
# A commented-out "#repository: <value>" key, left as a hint for components
# whose real repository is overridden at the gemeente/deployment level.
COMMENTED_REPO_RE = re.compile(r'^\s*#\s*repository:\s*"?(?P<repo>[\w][\w.\-]*(?:/[\w.\-]+)*)"?\s*$')
# A one-line "# host/repo:tag[@sha256:...]" reference comment, placed above
# the "image:" block for the same override components. Tolerates a stray
# "@" right after the colon, seen on one existing comment in values.yaml.
REF_COMMENT_RE = re.compile(
    r"^(?P<indent>\s*)#\s*(?P<repo>[a-zA-Z0-9][\w.\-]*(?:/[\w.\-]+)*):@?(?P<version>[\w][\w.\-]*)"
    r"(?:@sha256:(?P<digest>[0-9a-f]{64}))?\s*$"
)
# How far above its pin resolve_pin_repo looks for a reference comment or "#repository:".
_COMMENT_LOOKBACK = 6


class DigestPin(TypedDict):
    """One "tag: <version>@sha256:<digest>" line of values.yaml; line is 1-based."""

    line: int
    version: str
    digest: str
    repository: str | None


class VersionPin(TypedDict):
    """One "tag:" line of values.yaml; digest is None for a bare tag."""

    line: int
    version: str
    digest: str | None
    repository: str | None


class ImagePin(TypedDict):
    """One pinned image of values.yaml (see scan_image_pins).

    `line` (1-based) is where the pin is written: the digest's own field
    when it is a registered sibling (keycloak's "sha:"), else the version's;
    an alias reports its anchor's line, 0 means inside a sequence. `digest` is bare hex, None
    without one; `repository` is host-qualified, None when unresolvable.
    """

    path: ValuesPath
    line: int
    version: str
    digest: str | None
    repository: str | None


# An image to look up once: (repository, version).
ImageTarget = tuple[str, str]
# (version, digest) of one literal pin.
type VersionDigest = tuple[str, str]
# The values.yaml lines that pin one (version, digest).
type VersionDigestLines = tuple[VersionDigest, list[int]]
# (digest or None, values.yaml line) of an ImageTarget's first pin.
type DigestLine = tuple[str | None, int]
# An ImageTarget with its first pin's DigestLine (unique_image_targets).
type ImageTargetPin = tuple[ImageTarget, DigestLine]
# (digest, values.yaml lines) of one ImageTarget.
type DigestLines = tuple[str, list[int]]
# registry_tag_exists' (exists, digest).
type TagExists = tuple[bool, str | None]


class RepeatedPin(TypedDict):
    """A repository pinned literally in more than one place (see
    find_inconsistent_version_pins): "duplicate" when every pin agrees,
    "drift" when they differ; pins groups the lines by (version, digest)."""

    kind: Literal["duplicate", "drift"]
    pins: list[VersionDigestLines]


def _sibling_field(lines: list[str], tag_line_index: int, tag_indent: int, field_re: re.Pattern[str]) -> str | None:
    """The value (group 2, after the indent) of the nearest line above the pin that `field_re` matches.

    Only lines at the pin's own indent count, and the search stops at the end of its block."""
    for line_index in range(tag_line_index - 1, max(tag_line_index - 15, -1), -1):
        raw = lines[line_index]
        indent = len(raw) - len(raw.lstrip(" "))
        # A blank line never ends the block, and field_re never matches one.
        if raw.strip() and indent < tag_indent:
            break
        field_match = field_re.match(raw)
        if field_match and indent == tag_indent:
            return field_match.group(2)
    return None


def find_sibling_registry(lines: list[str], tag_line_index: int, tag_indent: int):
    """The sibling "registry:" value at the pin's indent (split host style), or None."""
    return _sibling_field(lines, tag_line_index, tag_indent, ACTIVE_REGISTRY_RE)


def find_inconsistent_version_pins(pins: list[ImagePin], split_keys: frozenset[str]) -> dict[str, RepeatedPin]:
    """Repositories pinned as a literal (non-alias) "tag:" in more than one place; always a problem.

    "duplicate": all pins agree, but one should alias the other's anchor or
    they will drift on the next bump. "drift": versions or digests differ
    (a deliberate variant would also have to fail here).

    Grouped as paths_by_repository groups them (repo_group_key_of, `split_keys`:
    split_repository_keys), keyed by the group's str ("<repository>" or
    "<repository> in <component>"). Paths sharing one line are one literal pin
    (aliases of an anchor). Returns {group: {"kind": ..., "pins":
    [((version, digest), [line, ...]), ...]}}; single pins omitted.
    """
    by_repo: dict[str, dict[int, VersionDigest]] = {}
    for pin in pins:
        # line 0 (inside a sequence) can't tell pins apart; never collapse those.
        if pin["repository"] and pin["digest"] and pin["line"]:
            group = repo_group_key_of(pin["repository"], pin["path"], split_keys)
            repo_pins = by_repo.setdefault(str(group), {})
            repo_pins[pin["line"]] = (pin["version"], pin["digest"])
    return {repo: _repeated_pin(entries) for repo, entries in by_repo.items() if len(entries) > 1}


def _repeated_pin(entries: dict[int, VersionDigest]) -> RepeatedPin:
    """One repository's {line: (version, digest)} pins grouped by (version, digest)."""
    pairs: dict[VersionDigest, list[int]] = {}
    for line, version_digest in sorted(entries.items()):
        pairs.setdefault(version_digest, []).append(line)
    return {"kind": "duplicate" if len(pairs) == 1 else "drift", "pins": list(pairs.items())}


def resolve_pin_repo(lines: list[str], tag_line_index: int, tag_indent: int) -> str | None:
    """The upstream repository of the "tag:" pin at tag_line_index, or None.

    Usually the sibling "repository:". Components that comment it out for
    gemeente ACR-mirror overrides (office_converter, opa, solr-operator)
    fall back to a "# host/repo:tag" comment above "image:" or a
    "#repository:" line. A sibling "registry:" is prefixed when present.
    """
    repo = _sibling_field(lines, tag_line_index, tag_indent, ACTIVE_REPO_RE)
    if repo is not None:
        registry = find_sibling_registry(lines, tag_line_index, tag_indent)
        return f"{registry}/{repo}" if registry else repo
    found = _reference_comment_above(lines, tag_line_index)
    if found is not None:
        return found[1].group("repo")
    for line_index in range(tag_line_index - 1, max(tag_line_index - _COMMENT_LOOKBACK, -1), -1):
        raw = lines[line_index]
        repo_match = COMMENTED_REPO_RE.match(raw)
        if repo_match and len(raw) - len(raw.lstrip(" ")) == tag_indent:
            return repo_match.group("repo")
    return None


def _reference_comment_above(lines: list[str], tag_line_index: int) -> tuple[int, re.Match[str]] | None:
    """(index, match) of the nearest reference comment above the pin, within the lookback, or None."""
    for line_index in range(tag_line_index - 1, max(tag_line_index - _COMMENT_LOOKBACK, -1), -1):
        comment_match = REF_COMMENT_RE.match(lines[line_index])
        if comment_match:
            return line_index, comment_match
    return None


def _reference_comment(lines: list[str], tag_line_index: int, tag_indent: int) -> tuple[int, re.Match[str]] | None:
    """(index, match) of the "# host/repo:tag[@sha256:...]" comment resolve_pin_repo reads for this pin, or None.

    None when the pin has an active sibling "repository:" (the comment, if any, is then
    only decoration) or no reference comment within the lines resolve_pin_repo looks at.
    """
    if _sibling_field(lines, tag_line_index, tag_indent, ACTIVE_REPO_RE) is not None:
        return None
    return _reference_comment_above(lines, tag_line_index)


def pin_text(version: str, digest: str | None) -> str:
    """A pin as values.yaml writes it: "<version>@<digest>", or the version alone without a digest."""
    return f"{version}@{digest}" if digest else version


def reference_comment_text(comment_line: str, version: str, digest: str | None) -> str:
    """comment_line with its tag and digest replaced by version and digest ("sha256:<hex>" or None)."""
    comment_match = REF_COMMENT_RE.match(comment_line.rstrip("\r\n"))
    if comment_match is None:
        return comment_line
    ending = comment_line[len(comment_line.rstrip("\r\n")) :]
    prefix = f"{comment_match.group('indent')}# {comment_match.group('repo')}"
    return f"{prefix}:{pin_text(version, digest)}{ending}"


class StaleReferenceComment(NamedTuple):
    """A reference comment that disagrees with the pin below it; lines are 1-based."""

    line: int
    pin_line: int
    written: str
    expected: str


def find_stale_reference_comments(lines: list[str]) -> list[StaleReferenceComment]:
    """Reference comments whose tag or digest differs from the pin below them.

    `expected` is the comment as it should read. A comment without a digest is only
    compared on its tag, and stays without one.
    """
    stale: list[StaleReferenceComment] = []
    for line_index, raw in enumerate(lines):
        pin = VERSION_PIN_RE.match(raw)
        comment = None if pin is None else _stale_reference_comment(lines, line_index, pin)
        if comment is not None:
            stale.append(comment)
    return stale


def _stale_reference_comment(lines: list[str], line_index: int, pin: re.Match[str]) -> StaleReferenceComment | None:
    """The reference comment of the digest pin `pin` on line `line_index` when it disagrees with it, else None."""
    if pin.group("digest") is None:
        return None
    found = _reference_comment(lines, line_index, len(pin.group("indent")))
    if found is None:
        return None
    idx, ref = found
    same_version = ref.group("version") == pin.group("version")
    if same_version and ref.group("digest") in {None, pin.group("digest")}:
        return None
    digest = f"sha256:{pin.group('digest')}" if ref.group("digest") else None
    written = lines[idx].rstrip("\r\n")
    expected = reference_comment_text(lines[idx], pin.group("version"), digest).rstrip("\r\n")
    return StaleReferenceComment(idx + 1, line_index + 1, written, expected)


def sync_reference_comments(text: str, pin_lines: set[int] | None = None) -> tuple[str, list[StaleReferenceComment]]:
    """`text` with every stale reference comment rewritten to its pin, and the comments it rewrote.

    `pin_lines` (1-based) limits it to the comments of those pins. The writers
    (update-image-version, fix-image-digests) use this, the Digest pinning check
    uses find_stale_reference_comments: the same detection.
    """
    lines = text.splitlines(keepends=True)
    found = find_stale_reference_comments([line.rstrip("\r\n") for line in lines])
    stale = [comment for comment in found if pin_lines is None or comment.pin_line in pin_lines]
    for comment in stale:
        raw = lines[comment.line - 1]
        ending = raw[len(raw.rstrip("\r\n")) :]
        lines[comment.line - 1] = comment.expected + ending
    return "".join(lines), stale


def scan_digest_pins(lines: list[str]) -> list[DigestPin]:
    """One record per "tag: <version>@sha256:<digest>" pin, with its resolved repository."""
    return [
        {"line": pin["line"], "version": pin["version"], "digest": digest, "repository": pin["repository"]}
        for pin in scan_version_pins(lines)
        if (digest := pin["digest"]) is not None
    ]


def scan_version_pins(lines: list[str]) -> list[VersionPin]:
    """Every "tag:" pin, and every registered split-field pin (redis-operator's
    "imageTag:" next to "imageName:"), with its resolved repository; digest None for a bare tag.

    scan_digest_pins keeps the pins that have a digest.
    """
    split_fields = split_version_fields()
    pins: list[VersionPin] = []
    for line_index, _ in enumerate(lines):
        resolved = _resolved_version_pin(lines, line_index, split_fields)
        if resolved is None:
            continue
        pin_match, repository = resolved
        pins.append(
            {
                "line": line_index + 1,
                "version": pin_match.group("version"),
                "digest": pin_match.group("digest"),
                "repository": repository,
            }
        )
    return pins


def _resolved_version_pin(
    lines: list[str], line_index: int, split_fields: dict[str, str]
) -> tuple[re.Match[str], str | None] | None:
    """(pin match, repository) of a "tag:" or registered split-field pin on line `line_index`, else None.

    A split-field pin without its sibling repository field is no pin."""
    raw = lines[line_index]
    pin_match = VERSION_PIN_RE.match(raw)
    if pin_match:
        return pin_match, resolve_pin_repo(lines, line_index, len(pin_match.group("indent")))
    pin_match = KEYED_VERSION_PIN_RE.match(raw)
    repository_field = split_fields.get(pin_match.group("key")) if pin_match else None
    if pin_match is None or repository_field is None:
        return None
    field_re = _active_field_re(repository_field)
    repository = _sibling_field(lines, line_index, len(pin_match.group("indent")), field_re)
    return None if repository is None else (pin_match, repository)


def _active_field_re(field: str) -> re.Pattern[str]:
    """ACTIVE_REPO_RE for a repository held under another key, e.g. redis-operator's "imageName:"."""
    return re.compile(ACTIVE_REPO_RE.pattern.replace("repository:", f"{re.escape(field)}:", 1))


def _pin_line(
    lines: dict[tuple[str, ...], int], path: ValuesPath, digest_sibling: DigestPinningException | None
) -> int:
    """ImagePin.line: the sibling digest field's line when the digest comes from one, else the version's."""
    version_line = lines.get((*path, "tag"), lines.get(path, 0))
    field = None if digest_sibling is None else digest_sibling["sibling_field"]
    return lines.get((*path, field), version_line) if field else version_line


def scan_image_pins(chart_dir: Path, *, allow_pull: bool = False) -> list[ImagePin]:
    """image_pins of chart_dir's values.yaml; Chart.yaml supplies the dependencies."""
    text = (chart_dir / "values.yaml").read_text(encoding="utf-8")
    return image_pins(chart_dir, text, chart_dir_dependencies(chart_dir), allow_pull=allow_pull)


def image_pins(chart_dir: Path, text: str, deps: list[ChartDependency], *, allow_pull: bool = False) -> list[ImagePin]:
    """Every pinned image of values.yaml `text`, in line order; chart_dir gives the settings and vendored charts.

    The paths are chart_image_paths (image tag blocks, registered version
    fields such as eck-stack's, registered image reference strings,
    global.images); the digest is the tag's own "@sha256:" or its registered
    sibling field (resolved_digest_pin, e.g. keycloak's "sha:"); the
    repository comes from RepositoryResolver.
    """
    values = parse_yaml_mapping(text, "values.yaml")
    resolver = RepositoryResolver(chart_dir, deps, values, allow_pull=allow_pull)
    sibling_fields = digest_pinning_exceptions(chart_dir)
    lines = scalar_lines_in_text(text)

    pins: list[ImagePin] = []
    for path, tag in chart_image_paths(values, deps, chart_dir).items():
        version, _, digest = (resolved_digest_pin(values, path, tag, sibling_fields) or tag).partition("@sha256:")
        pins.append(
            {
                "path": path,
                "line": _pin_line(lines, path, sibling_fields.get(path) if digest and "@" not in tag else None),
                "version": version,
                "digest": digest or None,
                "repository": resolver.full_repository(path),
            }
        )
    return sorted(pins, key=lambda pin: (pin["line"], pin["path"]))


def image_targets(pins: list[ImagePin]) -> dict[ImageTarget, list[ImagePin]]:
    """Pins with a repository, grouped by (repository, version) so each image is looked up once."""
    targets: dict[ImageTarget, list[ImagePin]] = {}
    for pin in pins:
        if pin["repository"]:
            targets.setdefault((pin["repository"], pin["version"]), []).append(pin)
    return targets


def distinct_lines(group: list[ImagePin]) -> list[int]:
    """The distinct values.yaml lines of `group`, ascending; aliases share their anchor's line."""
    return sorted({pin["line"] for pin in group})


def unique_image_targets(chart_dir: Path) -> dict[ImageTarget, DigestLine]:
    """{(repository, version): (digest, line)} of the first pin per image, digest or not."""
    return {
        target: (group[0]["digest"], group[0]["line"])
        for target, group in image_targets(scan_image_pins(chart_dir)).items()
    }


def digest_pin_targets(chart_dir: Path) -> tuple[list[ImagePin], dict[ImageTarget, DigestLines]]:
    """(digest pins, {(repository, version): (digest, lines)}) for the checks and writers of pinned digests."""
    pins = [pin for pin in scan_image_pins(chart_dir) if pin["digest"]]
    targets = {
        target: (digest, distinct_lines(group))
        for target, group in image_targets(pins).items()
        if (digest := group[0]["digest"])
    }
    return pins, targets


_tag_exists_cache: dict[tuple[str, str], tuple[bool, str | None]] = {}


def clear_tag_exists_cache() -> None:
    """Empty cached_tag_exists' in-process tier; the disk cache stays."""
    _tag_exists_cache.clear()


def cached_tag_exists(
    chart_dir: Path, repository: str, version: str, timeout: float | None = None
) -> tuple[bool, str | None]:
    """registry_tag_exists keyed on (repository, version), cached so steps in one run share lookups.

    Tiers: an in-process dict, then the disk store of lib.repo_access_cache
    (same entry format, extended with "digest", so repo-access and
    image-digests share it). Only found tags are persisted: a 404 may be
    transient. Exceptions are never cached, so callers' retries really
    retry. `timeout` is passed through on a miss.
    """
    host, repo_path = parse_repo(repository)
    key = (repository, version)
    if key in _tag_exists_cache:
        return _tag_exists_cache[key]

    disk_key = repo_access_cache_key("registry", (host, repo_path, version))
    disk_cache = load_repo_access_cache(chart_dir)
    disk_entry = disk_cache.get(disk_key)
    ttl_minutes = repo_access_cache_ttl_minutes(chart_dir)
    if disk_entry and repo_access_entry_is_fresh(disk_entry, ttl_minutes) and "digest" in disk_entry:
        result = (True, disk_entry["digest"])
        _tag_exists_cache[key] = result
        return result

    # Only pass timeout= when given: test mocks take (host, repo, tag) only.
    result = (
        registry_tag_exists(host, repo_path, version)
        if timeout is None
        else registry_tag_exists(host, repo_path, version, timeout=timeout)
    )
    _tag_exists_cache[key] = result

    exists, digest = result
    if exists:
        disk_cache[disk_key] = {
            "checked_at": datetime.now(UTC).isoformat(),
            "digest": digest,
        }
        save_repo_access_cache(chart_dir, disk_cache)

    return result


def find_sliding_pins(chart_dir: Path) -> list[tuple[str, str, str, str]]:
    """[(repository, version, pinned_digest, digest)] for every pin whose upstream digest has slid.

    Mismatches that aren't sliding, fetch errors and unverifiable pins are
    left to check_image_digests. Shares cached_tag_exists with it. Silent:
    check_image_digests already announces each pin.
    """
    _pins, targets = digest_pin_targets(chart_dir)
    sliding: list[tuple[str, str, str, str]] = []
    for (repository, version), (pinned_digest, _lines) in sorted(targets.items()):
        digest = _slid_digest(chart_dir, repository, version, pinned_digest)
        if digest is not None:
            sliding.append((repository, version, pinned_digest, digest))
    return sliding


def _slid_digest(chart_dir: Path, repository: str, version: str, pinned_digest: str) -> str | None:
    """The upstream digest of `repository:version` when it differs from the pin and the tag slides, else None."""
    # One attempt: a lookup error is silent by design, see find_sliding_pins.
    result = pin_drift(
        lambda: cached_tag_exists(chart_dir, repository, version),
        chart_dir / "values.yaml",
        (repository, version),
        pinned_digest,
        attempts=1,
    )
    return result.digest if result.drift == "sliding" else None


@dataclass
class PinLocation:
    """One pin's repository, parsed once into host/repo_path, and version."""

    repository: str
    host: str
    repo_path: str
    version: str


@dataclass
class PinCheckContext:
    """One pin's per-iteration state, built by _build_pin_context."""

    chart_dir: Path
    values_path: Path
    pinned_digest: str
    lines_str: str
    loc: PinLocation


# (repository, version, pinned_digest, upstream_digest, lines) of a pin
# whose upstream digest differs.
DigestMismatch = tuple[str, str, str, str, str]
# (repository, version, error, lines) of a pin whose lookup failed.
PinFailure = tuple[str, str, str | None, str]
# (repository, version, pinned_digest, lines) of a pin whose digest is
# gone upstream.
GonePin = tuple[str, str, str, str]


@dataclass
class DigestCheckAccumulator:
    """Matched count and one list per outcome, filled by _process_pin."""

    matched: int
    mismatches: list[DigestMismatch]
    sliding_mismatches: list[DigestMismatch]
    fetch_errors: list[PinFailure]
    unverifiable: list[PinFailure]
    digest_gone: list[GonePin]
    digest_check_errors: list[PinFailure]


# (result, error) of a call that may fail with a network error.
type Attempted[AttemptT] = tuple[AttemptT | None, str | None]


def _call_with_retry[ResultT](fn: Callable[[], ResultT], attempts: int = 2) -> Attempted[ResultT]:
    """Call fn() up to `attempts` times while it raises a network error.

    Returns (result, error); result is None only when every attempt raised.
    """
    error = None
    for _ in range(attempts):
        try:
            result = fn()
        except (URLError, OSError) as exc:
            # An HTTPError's reason drops its status code.
            error = str(exc) if isinstance(exc, HTTPError) else str(getattr(exc, "reason", exc))
        else:
            return result, None
    return None, error


def tag_digest_lookup(lookup: Callable[[], TagExists], attempts: int = 2) -> tuple[str | None, str | None]:
    """(digest, error) of a registry_tag_exists `lookup` (_call_with_retry); error "tag not found upstream" on a 404."""
    result, error = _call_with_retry(lookup, attempts)
    if result is None:
        return None, error
    exists, digest = result
    return digest, (None if exists else "tag not found upstream")


def digest_drift(
    values_path: Path, target: ImageTarget, pinned_digest: str, live_digest: str | None
) -> Literal["sliding", "mismatch"] | None:
    """How `live_digest` differs from the pin: None when equal or unknown, "sliding" when the tag drifts by design."""
    if not live_digest or live_digest == f"sha256:{pinned_digest}":
        return None
    repository, version = target
    host, repo_path = parse_repo(repository)
    return "sliding" if is_sliding_tag(values_path, host, repo_path, version, live_digest) else "mismatch"


class PinDrift(NamedTuple):
    """pin_drift's result: the live digest, a lookup error, and how the digest differs from the pin."""

    digest: str | None
    error: str | None
    drift: Literal["sliding", "mismatch"] | None


def pin_drift(
    lookup: Callable[[], TagExists], values_path: Path, target: ImageTarget, pinned_digest: str, attempts: int = 2
) -> PinDrift:
    """tag_digest_lookup of `lookup`, then digest_drift of its digest against the pin (None after an error)."""
    digest, error = tag_digest_lookup(lookup, attempts)
    drift = None if error else digest_drift(values_path, target, pinned_digest, digest)
    return PinDrift(digest, error, drift)


def _build_pin_context(
    chart_dir: Path, values_path: Path, target: ImageTarget, pinned_digest: str, lines: list[int]
) -> PinCheckContext:
    """The PinCheckContext of one (repository, version) target."""
    repository, version = target
    host, repo_path = parse_repo(repository)
    lines_str = ", ".join(str(line) for line in lines)
    loc = PinLocation(repository, host, repo_path, version)
    return PinCheckContext(chart_dir, values_path, pinned_digest, lines_str, loc)


def _classify_pin_tag_result(ctx: PinCheckContext, result: PinDrift, acc: DigestCheckAccumulator):
    """Print and record one pin's pin_drift outcome; whether the digest-still-resolvable check is warranted."""
    host, repo_path, version = ctx.loc.host, ctx.loc.repo_path, ctx.loc.version
    repository = ctx.loc.repository
    digest, error, drift = result

    if error and host in UNVERIFIABLE_HOSTS:
        _record_unverifiable(ctx, error, acc)
        return False
    if error:
        acc.fetch_errors.append((repository, version, error, ctx.lines_str))
        print(f"  [FETCH-ERR] {host}/{repo_path}:{version}  {error}  (values.yaml:{ctx.lines_str})")
        return True
    if digest is not None and drift is not None:
        _record_mismatch(ctx, digest, drift, acc)
        return True
    if not digest:
        # No Docker-Content-Digest header (some registries/proxies strip it): can't confirm the
        # pin, so count it as unverifiable, not matched.
        _record_unverifiable(ctx, "registry returned no digest header", acc)
        return True
    acc.matched += 1
    return False


def _record_unverifiable(ctx: PinCheckContext, reason: str, acc: DigestCheckAccumulator) -> None:
    """Print and record a pin whose tag lookup can not confirm it."""
    loc = ctx.loc
    acc.unverifiable.append((loc.repository, loc.version, reason, ctx.lines_str))
    print(f"  [UNVERIFIABLE] {loc.host}/{loc.repo_path}:{loc.version}  {reason}  (values.yaml:{ctx.lines_str})")


def _record_mismatch(
    ctx: PinCheckContext, digest: str, drift: Literal["sliding", "mismatch"], acc: DigestCheckAccumulator
) -> None:
    """Print and record a pin whose upstream digest differs, by its digest_drift."""
    loc = ctx.loc
    entry = (loc.repository, loc.version, ctx.pinned_digest, digest, ctx.lines_str)
    if drift == "sliding":
        acc.sliding_mismatches.append(entry)
        print(
            f"  [SLIDING  ] {loc.host}/{loc.repo_path}:{loc.version}  (known to drift — refresh with fix-image-digests)"
        )
    else:
        acc.mismatches.append(entry)
        print(f"  [MISMATCH ] {loc.host}/{loc.repo_path}:{loc.version}")
    print(f"      pinned:   sha256:{ctx.pinned_digest}")
    print(f"      upstream: {digest}")
    print(f"      lines:    values.yaml:{ctx.lines_str}")


def _confirm_pinned_digest(ctx: PinCheckContext, acc: DigestCheckAccumulator):
    """Report [DIGEST-GONE] when the pinned digest itself no longer resolves upstream.

    Then `helm install` would fail now, even if the tag finding was only a
    warning.
    """
    host, repo_path = ctx.loc.host, ctx.loc.repo_path
    repository, version = ctx.loc.repository, ctx.loc.version
    digest_ref = f"sha256:{ctx.pinned_digest}"
    result, digest_error = _call_with_retry(lambda: registry_tag_exists(host, repo_path, digest_ref))

    if result is None:
        acc.digest_check_errors.append((repository, version, digest_error, ctx.lines_str))
        print(
            f"  [FETCH-ERR] {host}/{repo_path}@{digest_ref}  {digest_error}  (while "
            f"confirming the currently-pinned digest is still pullable, "
            f"values.yaml:{ctx.lines_str})"
        )
        return

    digest_exists, _ = result
    if not digest_exists:
        acc.digest_gone.append((repository, version, ctx.pinned_digest, ctx.lines_str))
        print(
            f"  [DIGEST-GONE] {host}/{repo_path}@{digest_ref}  the EXACT digest "
            f"values.yaml pins TODAY is no longer resolvable upstream at all — "
            f"helm install/upgrade would fail outright right now "
            f"(values.yaml:{ctx.lines_str})"
        )


def _process_pin(ctx: PinCheckContext, position: int, total: int, acc: DigestCheckAccumulator):
    """Announce and check one pin; every pin is announced since each is a real registry call."""
    image = f"{ctx.loc.host}/{ctx.loc.repo_path}:{ctx.loc.version}"
    print(f"  [{position}/{total}] checking {image}...", flush=True)
    loc = ctx.loc
    result = pin_drift(
        lambda: cached_tag_exists(ctx.chart_dir, loc.repository, loc.version),
        ctx.values_path,
        (loc.repository, loc.version),
        ctx.pinned_digest,
    )
    needs_digest_check = _classify_pin_tag_result(ctx, result, acc)
    if needs_digest_check and ctx.loc.host not in UNVERIFIABLE_HOSTS:
        _confirm_pinned_digest(ctx, acc)


def _print_unresolved_pins(unresolved: list[ImagePin]):
    """Print pins without a resolvable repository; skipped, not a failure."""
    if not unresolved:
        return
    print(f"{len(unresolved)} pin(s) could not be resolved to a repository (skipped):")
    for pin in unresolved:
        print(f"  values.yaml:{pin['line']}: {pin['version']}")
    print()


def _print_unverifiable_pins(unverifiable: list[PinFailure]) -> None:
    """Print pins on an UNVERIFIABLE_HOSTS host or without a digest header; not a failure."""
    if not unverifiable:
        return
    print(
        f"{len(unverifiable)} image(s) on a registry this environment can't reach anonymously "
        f"(not counted as a failure — see lib.registry.UNVERIFIABLE_HOSTS):"
    )
    for repository, version, error, lines_str in unverifiable:
        print(f"  {repository}:{version}  {error}  (values.yaml:{lines_str})")
    print()


def _print_warning_and_stale_notes(acc: DigestCheckAccumulator):
    """Print the follow-up notes for sliding, stale and gone pins."""
    if acc.sliding_mismatches:
        print(
            f"{len(acc.sliding_mismatches)} sliding digest(s) above are routine, expected drift "
            f"(not counted as a failure) — still worth running fix-image-digests to refresh them."
        )
    if acc.mismatches:
        print(f"Run fix-image-digests to refresh the {len(acc.mismatches)} stale pinned digest(s) above.")
    if acc.digest_gone:
        print(
            f"{len(acc.digest_gone)} pinned digest(s) above are no longer resolvable upstream at all — "
            f"run fix-image-digests to re-pin against a digest that still exists."
        )


def _print_duplicate_pins(duplicates: dict[str, RepeatedPin]):
    """Print [DUPLICATE-PIN]: identical literal pins that should share a YAML anchor."""
    for repository, finding in duplicates.items():
        (version, _digest), pin_lines = finding["pins"][0]
        lines_str = ", ".join(str(line) for line in sorted(pin_lines))
        copies = len(pin_lines) - 1
        print(
            f"  [DUPLICATE-PIN] {repository}:{version}  hand-duplicated identically at "
            f"{len(pin_lines)} places (values.yaml:{lines_str}) instead of a shared YAML anchor "
            f'("&name" once, "*name" everywhere else) — the un-aliased {noun_for(copies, "copy", "copies")} '
            f"can silently drift the next time this image is bumped elsewhere"
        )


def _print_drifted_pins(drifted: dict[str, RepeatedPin]):
    """Print [VERSION-DRIFT]: one repository pinned at different versions/digests."""
    for repository, finding in drifted.items():
        print(
            f"  [VERSION-DRIFT] {repository} pinned at {len(finding['pins'])} different versions/digests "
            f"across values.yaml:"
        )
        for (version, digest), pin_lines in finding["pins"]:
            lines_str = ", ".join(str(line) for line in pin_lines)
            print(f"      {version}@sha256:{digest}  (values.yaml:{lines_str})")


def _build_digest_check_result(
    acc: DigestCheckAccumulator,
    targets: dict[ImageTarget, DigestLines],
    duplicates: dict[str, RepeatedPin],
    drifted: dict[str, RepeatedPin],
    inconsistent: dict[str, RepeatedPin],
):
    """check_image_digests' (ok, detail); split out to limit its local-variable count."""
    detail = (
        f"{acc.matched}/{len(targets)} matched, {len(acc.sliding_mismatches)} sliding (warning), "
        f"{len(acc.mismatches)} stale, {len(acc.fetch_errors)} fetch error(s), "
        f"{len(acc.unverifiable)} unverifiable, "
        f"{len(acc.digest_gone)} pinned digest(s) gone, {len(acc.digest_check_errors)} digest fetch error(s), "
        f"{len(duplicates)} duplicate pin(s), {len(drifted)} version-drift finding(s)"
    )
    failures = (acc.mismatches, acc.fetch_errors, acc.digest_gone, acc.digest_check_errors, inconsistent)
    ok = not any(failures)
    return ok, detail


def check_image_digests(chart_dir: Path):
    """Report-only: compare every digest pin with its live upstream digest; fix with fix-image-digests.

    One request per unique (repository, version). A mismatch is "sliding"
    (warning) when git history shows the tag changed digest before, or else
    a more specific sibling tag has that digest (is_sliding_tag); otherwise
    it fails, since a release tag shouldn't change.

    Pins come from digest_pin_targets; those without a repository are
    skipped. Fetch errors on UNVERIFIABLE_HOSTS never fail the check.
    Flagged pins are also checked for a gone digest. A repository pinned
    literally more than once fails as [DUPLICATE-PIN] or [VERSION-DRIFT].
    """
    values_path = chart_dir / "values.yaml"
    pins, targets = digest_pin_targets(chart_dir)
    unresolved = [pin for pin in pins if not pin["repository"]]

    print(
        f"Found {len(pins)} digest-pinned image(s), {len(targets)} unique image:tag to check "
        f"({len(unresolved)} unresolved, skipped)"
    )

    acc = DigestCheckAccumulator(0, [], [], [], [], [], [])
    sorted_targets = sorted(targets.items())
    for position, (target, digest_lines) in enumerate(sorted_targets, 1):
        pinned_digest, lines = digest_lines
        ctx = _build_pin_context(chart_dir, values_path, target, pinned_digest, lines)
        _process_pin(ctx, position, len(sorted_targets), acc)

    print()
    _print_unresolved_pins(unresolved)
    _print_unverifiable_pins(acc.unverifiable)
    _print_warning_and_stale_notes(acc)

    inconsistent = find_inconsistent_version_pins(pins, split_repository_keys(chart_dir))
    duplicates = {repository: finding for repository, finding in inconsistent.items() if finding["kind"] == "duplicate"}
    drifted = {repository: finding for repository, finding in inconsistent.items() if finding["kind"] == "drift"}
    _print_duplicate_pins(duplicates)
    _print_drifted_pins(drifted)

    return _build_digest_check_result(acc, targets, duplicates, drifted, inconsistent)
