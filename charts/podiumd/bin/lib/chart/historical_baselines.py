"""Past-release images-manifest lookups and the shared two-tier baseline-tag resolution."""

from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Protocol

from lib.chart.chart_yaml import ChartDependency
from lib.chart.repo_and_path_resolution import RepoGroupKey
from lib.chart.repo_and_path_resolution import full_repository_for_path
from lib.chart.repo_and_path_resolution import paths_by_repository
from lib.chart.repo_and_path_resolution import repo_group_representative
from lib.chart.repo_and_path_resolution import repository_group_key
from lib.chart.values_tree_primitives import ValuesPath
from lib.chart.values_tree_primitives import is_image_version_changed
from lib.chart.values_tree_primitives import version_of
from lib.images_manifest import ManifestEntry
from lib.images_manifest import try_parse_images_manifest
from lib.upgradedoc.chart_image_index import ChartImageIndex
from lib.upgradedoc.doc_names import IMAGES_MANIFEST_NAME_RE
from lib.upgradedoc.sorting_and_ordering import path_order_key
from lib.upgradedoc.sorting_and_ordering import values_key_order
from lib.version_numbers import dotted_numbers
from lib.version_numbers import stable_semver_key
from lib.yaml_types import YamlMapping


def historical_manifest_paths(chart_dir: Path | None, at_or_before: str | None = None) -> list[Path]:
    """This chart's docs/images/images-X.Y.Z.yaml files, most recent first.

    Each lists only that release's changes. `at_or_before` excludes later
    versions, including the in-progress target's own manifest (feeding it
    back in would be circular). Non-release names such as
    images-baseline.yaml are skipped.
    """
    if chart_dir is None:
        return []
    images_dir = chart_dir / "docs" / "images"
    if not images_dir.is_dir():
        return []
    limit = stable_semver_key(at_or_before) if at_or_before else None
    versions: dict[Path, tuple[int, ...]] = {}
    for path in images_dir.glob("images-*.yaml"):
        version_tuple = _release_manifest_version(path, limit)
        if version_tuple is not None:
            versions[path] = version_tuple
    return sorted(versions, key=versions.__getitem__, reverse=True)


def _release_manifest_version(path: Path, limit: tuple[int, ...] | None) -> tuple[int, ...] | None:
    """The release version in manifest `path`'s name; None for a non-release name or one past `limit`."""
    name_match = IMAGES_MANIFEST_NAME_RE.fullmatch(path.name)
    if not name_match:
        return None
    version_tuple = dotted_numbers(name_match.group(1))
    if limit is not None and version_tuple > limit:
        return None
    return version_tuple


def historical_repo_app_version(
    chart_dir: Path | None, repo: str, at_or_before: str | None = None, expected_url: str | None = None
) -> str | None:
    """The most recent version `repo` (a group key) was pinned to in a past manifest, or None.

    An entry matches on its "name:" or on its "url:"'s group key, so an older
    "python" entry matches "library/python". Matching on repository alone
    lets an image that is new to Chart.yaml/values.yaml but was used in an
    earlier release render a real "X -> Y" transition.

    expected_url, when given, must equal the entry's "url:": different
    images can strip to the same name (bare "redis" vs quay.io/opstree/redis).
    An entry without "url:" then never matches.
    """
    for path in historical_manifest_paths(chart_dir, at_or_before):
        for entry in try_parse_images_manifest(path.read_text(encoding="utf-8")) or []:
            if _is_manifest_entry_for(entry, repo, expected_url):
                return str(entry.get("version"))
    return None


def _is_manifest_entry_for(entry: ManifestEntry, repo: str, expected_url: str | None) -> bool:
    """Whether a past manifest `entry` is `repo` (by name or url group key) and, when given, at `expected_url`."""
    url = entry.get("url")
    if entry["name"] != repo and not (isinstance(url, str) and repository_group_key(url) == repo):
        return False
    return expected_url is None or url == expected_url


def historical_path_app_version(
    chart_dir: Path | None,
    deps: list[ChartDependency],
    values: YamlMapping,
    path: ValuesPath,
    at_or_before: str | None = None,
) -> str | None:
    """historical_repo_app_version for `path`'s resolved repository.

    Cross-checks against `path`'s current fully-qualified repository; None
    (no name-only fallback) when that can't be resolved. None for a
    split_repositories repository too: a past entry doesn't say which
    component it was.
    """
    repo_groups = paths_by_repository(chart_dir, deps, values, [path])
    group = next(iter(repo_groups), None)
    if group is None or group.component:
        return None
    expected_url = full_repository_for_path(chart_dir, deps, values, path)
    if expected_url is None:
        return None
    return historical_repo_app_version(chart_dir, group.repository, at_or_before, expected_url=expected_url)


# Read-only properties so a dict attribute matches; pylint counts a Protocol
# as a class and wants docstrings on the stubs.
class BaselineSetup(Protocol):  # pylint: disable=too-few-public-methods
    """What baseline_lookup reads from a caller's baseline bundle."""

    @property
    def baseline_paths(self) -> Mapping[ValuesPath, str | None]: ...  # pylint: disable=missing-function-docstring

    @property
    def baseline_repo_groups(self) -> Mapping[RepoGroupKey, list[ValuesPath]]: ...  # pylint: disable=missing-function-docstring


@dataclass
class BaselineLookup:
    """The per-run inputs of baseline_tag_for_sidecar_path, computed once rather than per path."""

    chart_dir: Path | None
    deps: list[ChartDependency]
    target_values: YamlMapping
    baseline_values: YamlMapping | None
    baseline_paths: Mapping[ValuesPath, str | None]
    baseline_repo_groups: Mapping[RepoGroupKey, list[ValuesPath]]

    @cached_property
    def target_index(self) -> ChartImageIndex:
        """The target's image paths and repository groups, for the paths using a global.images anchor."""
        return ChartImageIndex(self.chart_dir, self.deps, self.target_values)


def baseline_lookup(
    chart_dir: Path | None,
    deps: list[ChartDependency],
    target_values: YamlMapping,
    baseline_values: YamlMapping | None,
    baseline_setup: BaselineSetup,
) -> BaselineLookup:
    """A BaselineLookup from the chart context plus a caller's baseline_paths/baseline_repo_groups bundle."""
    return BaselineLookup(
        chart_dir,
        deps,
        target_values,
        baseline_values,
        baseline_setup.baseline_paths,
        baseline_setup.baseline_repo_groups,
    )


def baseline_tag_for_sidecar_path(lookup: BaselineLookup, path: ValuesPath) -> str | None:
    """The baseline (pre-upgrade) tag for a sidecar/shared-image or bare-version values-tree `path`.

    Shared by the "Component versions" table, the upgrade doc's Changes
    headings and the images-manifest entry comments so they cannot disagree.

    1. Exact path: `baseline_paths` pins `path` itself. Uses the caller's
       {path: tag} map rather than get_path, so it also works for bare
       version fields that have no ".tag" key.
    2. Same repository, different path: `path`'s current repository is
       pinned elsewhere in baseline_values (e.g. two postgres pins merged
       into one global.images.postgres anchor). The fully-qualified
       repository must match; several candidates are resolved with
       repo_group_representative. A split_repositories repository
       only matches within the same component (RepoGroupKey).

    None when neither tier matches; the past-manifest fallback
    (historical_path_app_version) is the caller's separate next step.
    """
    if not lookup.baseline_values:
        return None
    exact_tag = lookup.baseline_paths.get(path)
    if isinstance(exact_tag, str) and exact_tag:
        return exact_tag.split("@", 1)[0]
    repo_groups = paths_by_repository(lookup.chart_dir, lookup.deps, lookup.target_values, [path])
    group = next(iter(repo_groups), None)
    candidates = None if group is None else lookup.baseline_repo_groups.get(group)
    if not candidates:
        return None
    # Compare fully-qualified repositories: stripped names can collide.
    expected_url = full_repository_for_path(lookup.chart_dir, lookup.deps, lookup.target_values, path)
    matching = [
        candidate
        for candidate in candidates
        if expected_url is not None
        and full_repository_for_path(lookup.chart_dir, lookup.deps, lookup.baseline_values, candidate) == expected_url
    ]
    if not matching:
        return None
    representative = repo_group_representative(matching, lookup.deps)
    representative_tag = lookup.baseline_paths.get(representative)
    return representative_tag.split("@", 1)[0] if representative_tag else None


def sidecar_baseline_version(lookup: BaselineLookup, path: ValuesPath, at_or_before: str | None) -> str | None:
    """A sidecar/shared image's baseline version: baseline_tag_for_sidecar_path, then
    this chart's past images-<version>.yaml manifests up to `at_or_before`.

    For a global.images `path` whose version that way is unchanged or unknown, a
    path in its repository group that was on another version gives it instead
    (_switched_consumer_tag): a sidecar that left its own image for the
    shared one changes the shared image's row. Shared by the "Component versions"
    row resolver (checker and table writer) and the sidecar-row writer, so they
    agree on whether a row is needed."""
    version = baseline_tag_for_sidecar_path(lookup, path)
    if version is None and lookup.baseline_values:
        version = historical_path_app_version(lookup.chart_dir, lookup.deps, lookup.target_values, path, at_or_before)
    if path[0] == "global" and (
        version is None or not is_image_version_changed(version, lookup.target_index.paths.get(path))
    ):
        return _switched_consumer_tag(lookup, path) or version
    return version


def _switched_consumer_tag(lookup: BaselineLookup, path: ValuesPath) -> str | None:
    """The baseline version of the first path (values.yaml order) in global.images
    `path`'s repository group whose baseline version differs from `path`'s current
    one; None when no such path exists."""
    index = lookup.target_index
    current_tag = index.paths.get(path)
    group_key = index.group_of_path.get(path)
    if group_key is None:
        return None
    group = index.repo_groups[group_key]
    key_order = values_key_order(lookup.target_values)
    consumers = sorted(
        (other_path for other_path in group if other_path != path),
        key=lambda other_path: path_order_key(other_path, lookup.deps, key_order, lookup.target_values),
    )
    for consumer in consumers:
        baseline_tag = lookup.baseline_paths.get(consumer)
        if baseline_tag and is_image_version_changed(baseline_tag, current_tag):
            return version_of(baseline_tag)
    return None
