"""Diff against the git baseline: which top-level components changed, and
which images the images-manifest "changes:" list should contain."""

from collections.abc import Mapping
from dataclasses import dataclass
from dataclasses import field
from pathlib import Path

from lib.chart.chart_yaml import ChartDependency
from lib.chart.historical_baselines import historical_path_app_version
from lib.chart.historical_baselines import historical_repo_app_version
from lib.chart.pull_and_subchart_resolution import PinSides
from lib.chart.pull_and_subchart_resolution import global_image_paths
from lib.chart.pull_and_subchart_resolution import path_digest_change
from lib.chart.registered_paths import native_components
from lib.chart.repo_and_path_resolution import RepoGroupKey
from lib.chart.repo_and_path_resolution import RepoGroups
from lib.chart.repo_and_path_resolution import paths_to_groups
from lib.chart.values_tree_primitives import ValuesPath
from lib.chart.values_tree_primitives import is_image_version_changed
from lib.chart.values_tree_primitives import values_key_of
from lib.chart.values_tree_primitives import version_of
from lib.images_manifest import ManifestEntry
from lib.settings import DigestPinningException
from lib.upgradedoc.app_version_and_image_paths import find_image_and_version_paths
from lib.upgradedoc.app_version_and_image_paths import resolve_entry_image_path
from lib.upgradedoc.string_and_parsing_basics import normalize_version
from lib.yaml_types import YamlMapping


def compute_changed_components(
    deps: list[ChartDependency],
    baseline_deps: list[ChartDependency],
    values: YamlMapping,
    baseline_values: YamlMapping | None,
    *,
    chart_dir: Path | None = None,
) -> set[str]:
    """Top-level component keys (alias or name) that differ from the
    baseline: dependency added/removed, chart version bumped, or an image
    VERSION (digest ignored) under the key's values subtree changed. Ground
    truth for the docs, so it also catches components no doc mentions.

    Native components (no Chart.yaml dependency) are compared on subtree
    image versions only. Paths whose tag equals a global_image_paths tag
    are excluded: a shared global image is reported once on its own, not
    as a change in every component aliasing it."""
    current_by_key = {values_key_of(dep): dep for dep in deps}
    baseline_by_key = {values_key_of(dep): dep for dep in baseline_deps}

    current_paths = dict(find_image_and_version_paths(values, deps))
    # Baseline pins as the baseline's own dependencies registered them (a chart's bare version fields).
    baseline_paths = dict(find_image_and_version_paths(baseline_values, baseline_deps)) if baseline_values else {}

    global_tags = {tag for _, tag in global_image_paths(values)}
    if baseline_values:
        global_tags |= {tag for _, tag in global_image_paths(baseline_values)}

    def subtree_paths(key: str, paths: dict[ValuesPath, str]):
        in_subtree = {path: tag for path, tag in paths.items() if path[0] == key}
        owned = {path: tag for path, tag in in_subtree.items() if tag not in global_tags}
        return {path: version_of(tag) for path, tag in owned.items()}

    natives = native_components(chart_dir)

    def is_different(key: str) -> bool:
        if subtree_paths(key, current_paths) != subtree_paths(key, baseline_paths):
            return True
        if key in natives:
            return False
        cur_dep, base_dep = current_by_key.get(key), baseline_by_key.get(key)
        return (
            cur_dep is None
            or base_dep is None
            or normalize_version(cur_dep["version"]) != normalize_version(base_dep["version"])
        )

    return {key for key in set(current_by_key) | set(baseline_by_key) | set(natives) if is_different(key)}


@dataclass
class ManifestDiffContext:
    """Optional context for the digest and historical-manifest checks; see
    find_images_manifest_list_diff. Real callers pass all fields."""

    chart_dir: Path | None = None
    deps: list[ChartDependency] | None = None
    upgrade_docs_baseline: str | None = None
    values: YamlMapping | None = None
    baseline_values: YamlMapping | None = None
    # ChartImageIndex.sibling_fields of the chart.
    sibling_fields: Mapping[ValuesPath, DigestPinningException] = field(
        default_factory=dict[ValuesPath, DigestPinningException]
    )


@dataclass
class ManifestDiffInputs:
    """Inputs of find_images_manifest_list_diff (see there for each
    field)."""

    entries: list[ManifestEntry]
    current_paths: dict[tuple[str, ...], str]
    baseline_paths: dict[ValuesPath, str]
    repo_map: dict[RepoGroupKey, tuple[str, ...]]
    repo_groups: RepoGroups
    unresolvable_paths: set[ValuesPath]
    context: ManifestDiffContext = field(default_factory=ManifestDiffContext)


def _is_pin_changed(inputs: ManifestDiffInputs, pins: PinSides | None, path: tuple[str, ...], tag: str) -> bool:
    """Whether the pin at `path` changed vs the baseline: its version, its digest (path_digest_change, only
    with `pins`), or, for a path new to the baseline, its version vs past manifests."""
    baseline_tag = inputs.baseline_paths.get(path)
    if baseline_tag is not None:
        return is_image_version_changed(baseline_tag, tag) or (
            pins is not None and path_digest_change(pins, path) is not None
        )
    context = inputs.context
    if context.deps is None:
        group = paths_to_groups(inputs.repo_groups).get(path)
        historical_version = (
            None
            if group is None
            else historical_repo_app_version(context.chart_dir, group.repository, context.upgrade_docs_baseline)
        )
    else:
        historical_version = historical_path_app_version(
            context.chart_dir, context.deps, context.values or {}, path, context.upgrade_docs_baseline
        )
    if historical_version is None:
        return True
    return is_image_version_changed(historical_version, tag)


def _match_entries(
    inputs: ManifestDiffInputs, representative_of: dict[ValuesPath, ValuesPath], changed_paths: set[ValuesPath]
) -> tuple[set[ValuesPath], list[ManifestEntry], list[ManifestEntry]]:
    """(matched_paths, stale_entries, unmatched_entries): each entry
    resolved to its (group-representative) values path and classified
    against changed_paths."""
    matched_paths: set[ValuesPath] = set()
    stale_entries: list[ManifestEntry] = []
    unmatched_entries: list[ManifestEntry] = []
    for entry in inputs.entries:
        path = resolve_entry_image_path(entry, inputs.current_paths, inputs.repo_map)
        # The fuzzy fallback can land on any member of a shared-repository
        # group; collapse to the representative like changed_paths.
        path = None if path is None else representative_of.get(path, path)
        if path is None:
            unmatched_entries.append(entry)
            continue
        matched_paths.add(path)
        if path not in changed_paths:
            stale_entries.append(entry)
    return matched_paths, stale_entries, unmatched_entries


def find_images_manifest_list_diff(
    inputs: ManifestDiffInputs,
) -> tuple[list[ValuesPath], list[ManifestEntry], list[ManifestEntry]]:
    """(missing_paths, stale_entries, unmatched_entries): the
    manifest's entries checked against every image pin whose version, or
    digest, differs between current_paths and baseline_paths. All empty
    means the manifest lists exactly the changed images.

    A digest change counts when the target has a resolvable digest
    (embedded "@sha256:" or a digest_pinning.exceptions sibling field) and the
    baseline has another one or none (path_digest_change). Bare tags have
    nothing stored to diff; flagging them would report every image on every
    run. Without context.values/baseline_values the comparison is
    version-only.

    Entries resolve via resolve_entry_image_path (their repository group by
    name and version, then fuzzy name words). repo_groups: paths in one repository group are one
    image, represented and decided solely by repo_map's representative
    path, so a new alias of an unchanged shared image is not a change.

    unresolvable_paths (no resolvable repository) never need an entry;
    another check reports them.

    A path absent from the baseline is checked against past
    images-<version>.yaml manifests before counting as changed. With
    context.deps the match also requires the full repository URL;
    without, it matches on name alone, which can collide (e.g.
    global.images.redis vs. a legacy "name: redis" entry).

    missing_paths: changed, but no entry. stale_entries: entry resolves
    but the image didn't change (drop it). unmatched_entries: entry
    resolves to no values path (fix its name/repository or registries)."""
    representative_of = {
        path: inputs.repo_map[group]
        for group, paths in inputs.repo_groups.items()
        for path in paths
        if group in inputs.repo_map
    }
    values, baseline_values = inputs.context.values, inputs.context.baseline_values
    pins = (
        None
        if values is None or baseline_values is None
        else PinSides(
            values, baseline_values, inputs.current_paths, inputs.baseline_paths, inputs.context.sibling_fields
        )
    )

    changed_paths = {
        path
        for path, tag in inputs.current_paths.items()
        if representative_of.get(path, path) == path
        and path not in inputs.unresolvable_paths
        and _is_pin_changed(inputs, pins, path, tag)
    }

    matched_paths, stale_entries, unmatched_entries = _match_entries(inputs, representative_of, changed_paths)

    missing_paths = sorted(changed_paths - matched_paths)
    return missing_paths, stale_entries, unmatched_entries
