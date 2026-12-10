"""Resolve a component's app version and find every image-tag/version path pinned in a values tree."""

import re

from collections.abc import Collection
from collections.abc import Iterator
from collections.abc import Mapping
from pathlib import Path
from typing import Literal
from typing import overload

from lib.chart.chart_yaml import ChartDependency
from lib.chart.pull_and_subchart_resolution import global_image_paths
from lib.chart.pull_and_subchart_resolution import subchart_app_version
from lib.chart.registered_paths import PinPath
from lib.chart.registered_paths import component_image_paths
from lib.chart.registered_paths import image_references
from lib.chart.registered_paths import pin_paths_for
from lib.chart.registered_paths import registered_image_reference
from lib.chart.registered_paths import version_paths_for
from lib.chart.repo_and_path_resolution import RepoGroupKey
from lib.chart.repo_and_path_resolution import group_repositories
from lib.chart.values_tree_primitives import ValuesPath
from lib.chart.values_tree_primitives import get_path
from lib.chart.values_tree_primitives import text_at
from lib.chart.values_tree_primitives import values_key_of
from lib.chart.values_tree_primitives import version_of
from lib.images_manifest import ManifestEntry
from lib.upgradedoc.string_and_parsing_basics import words_of
from lib.yaml_types import YamlMapping
from lib.yaml_types import YamlValue
from lib.yaml_types import scalar_text


def _first_pin(
    values: YamlMapping | None, values_key: str, component: str, chart_dir: Path | None
) -> tuple[PinPath, str] | None:
    """The first pin of pin_paths_for(component) with a non-empty version under `values_key`, and that version."""
    for pin in pin_paths_for(component, chart_dir):
        version = text_at(values, f"{values_key}.{pin.version_key}")
        if version:
            return pin, version
    return None


def pinned_app_path(
    values: YamlMapping | None, values_key: str, component: str, chart_dir: Path | None
) -> ValuesPath | None:
    """The path (as chart_image_paths keys it) of _first_pin; None if none."""
    first = _first_pin(values, values_key, component, chart_dir)
    return None if first is None else (values_key, *first[0].path.split("."))


def _pinned_app_version(
    values: YamlMapping | None, values_key: str, component: str, chart_dir: Path | None
) -> str | None:
    """The version of _first_pin, digest dropped; None if none."""
    first = _first_pin(values, values_key, component, chart_dir)
    return None if first is None else version_of(first[1])


def actual_app_version(
    values: YamlMapping | None,
    values_key: str,
    component: str | None = None,
    chart_dir: Path | None = None,
    dep: ChartDependency | None = None,
) -> str | None:
    """The app version pinned for a component, or None.

    Tries, in order:
    1. pin_paths_for(component): the image blocks' ".tag", then the bare
       version fields (e.g. eck-stack's "eck-elasticsearch.version"); the
       first non-empty one wins for multi-image components;
    2. with `chart_dir` and `dep` (needs "version"), the vendored subchart's
       appVersion — only for components registered in component_image_paths(),
       where a blank tag deliberately defers to appVersion; on an unregistered
       component it may mean the image isn't used at all.

    `component` is the Chart.yaml dependency name (registries are keyed by name,
    not alias); defaults to `values_key`."""
    resolved_component = component or values_key
    pinned = _pinned_app_version(values, values_key, resolved_component, chart_dir)
    if pinned:
        return pinned
    if chart_dir is not None and dep is not None and resolved_component in component_image_paths(chart_dir):
        return subchart_app_version(chart_dir, dep)
    return None


def running_app_version(values: YamlMapping | None, chart_dir: Path, dep: ChartDependency) -> str | None:
    """What a dependency runs, for a report: its pin as in actual_app_version, else the
    vendored chart's appVersion, also for an unregistered component (the best answer left)."""
    key = values_key_of(dep)
    return _pinned_app_version(values, key, dep["name"], chart_dir) or subchart_app_version(chart_dir, dep)


# A path into a values tree, one key (or list index, as a string) per level.


@overload
def find_image_tag_paths(
    node: YamlValue, path: ValuesPath = (), *, include_null_tags: Literal[False] = False
) -> Iterator[tuple[ValuesPath, str]]: ...


@overload
def find_image_tag_paths(
    node: YamlValue, path: ValuesPath = (), *, include_null_tags: bool
) -> Iterator[tuple[ValuesPath, str | None]]: ...


def find_image_tag_paths(
    node: YamlValue, path: ValuesPath = (), *, include_null_tags: bool = False
) -> Iterator[tuple[ValuesPath, str | None]]:
    """Yield (path, tag) for every "<key>: {tag: ...}" block where <key> is "image" or ends in "Image".

    The path includes that key (e.g. ("zac", "opa", "image")), so callers must use
    path[-1] rather than assume ".image.tag". Structural, so sidecars are found too.
    The "...Image" suffix rule excludes global.images.* templates (only used via
    YAML anchors), which would otherwise count as extra usages.

    include_null_tags=True also yields (path, None) for a block with a missing or
    null tag but a repository (Helm's `.tag | default .Chart.AppVersion`); callers
    resolve it via lib.chart.resolve_subchart_default. A blank-string tag is never
    yielded: that case is resolved through actual_app_version."""
    if isinstance(node, dict):
        yield from _mapping_image_tag_paths(node, path, include_null_tags=include_null_tags)
    elif isinstance(node, list):
        for item_index, item in enumerate(node):
            yield from find_image_tag_paths(item, (*path, str(item_index)), include_null_tags=include_null_tags)


def _is_image_key(key: str) -> bool:
    return key == "image" or key.endswith("Image")


def _mapping_image_tag_paths(
    node: YamlMapping, path: ValuesPath, *, include_null_tags: bool
) -> Iterator[tuple[ValuesPath, str | None]]:
    """find_image_tag_paths for a mapping: its own image blocks first, then those under its other keys."""
    for key, value in node.items():
        if _is_image_key(key) and isinstance(value, dict):
            yield from _image_block_tag_paths(value, (*path, key), include_null_tags=include_null_tags)
    for key, value in node.items():
        if not _is_image_key(key):
            yield from find_image_tag_paths(value, (*path, str(key)), include_null_tags=include_null_tags)


def _image_block_tag_paths(
    block: YamlMapping, path: ValuesPath, *, include_null_tags: bool
) -> Iterator[tuple[ValuesPath, str | None]]:
    """The image block at `path` with its tag; a null tag only when asked for and the block has a repository."""
    tag = block.get("tag")
    tag_text = scalar_text(tag)
    if tag_text:
        yield path, tag_text
    elif include_null_tags and tag is None and block.get("repository"):
        yield path, None


def find_component_version_tags(values: YamlMapping, deps: list[ChartDependency]) -> Iterator[tuple[ValuesPath, str]]:
    """(path, value) for every registered bare version field pinned in `values`.

    Covers flat scalar fields find_image_tag_paths can't see (e.g.
    "redisOperator.imageTag")."""
    for dep in deps:
        values_key = values_key_of(dep)
        for rel in version_paths_for(dep["name"]):
            value = get_path(values, f"{values_key}.{rel}")
            if isinstance(value, str) and value:
                yield tuple(values_key.split(".")) + tuple(rel.split(".")), value


def find_image_reference_tags(values: YamlMapping, chart_dir: Path | None = None) -> Iterator[tuple[ValuesPath, str]]:
    """(path, "<tag>[@sha256:<digest>]") for every registered image reference string (image_references).

    find_image_tag_paths can't see these whole "<repository>:<tag>@sha256:<digest>"
    strings; the repository is own_full_repository's. Without the string the
    chart runs its registered version, so a tree that predates the string (a
    baseline) gives that version at the same path."""
    for path, version_path in image_references(chart_dir).items():
        reference = registered_image_reference(values, path, chart_dir)
        tag = text_at(values, ".".join(version_path)) if reference is None else reference.pinned_tag
        if tag:
            yield path, tag


def find_image_and_version_paths(
    values: YamlMapping, deps: list[ChartDependency], chart_dir: Path | None = None
) -> list[tuple[ValuesPath, str]]:
    """find_image_tag_paths, find_component_version_tags and find_image_reference_tags: every pinned
    image tag and bare version.

    Use this wherever the complete set matters, e.g. detecting image changes vs baseline."""
    return [
        *find_image_tag_paths(values),
        *find_component_version_tags(values, deps),
        *find_image_reference_tags(values, chart_dir),
    ]


def chart_image_paths(
    values: YamlMapping | None, deps: list[ChartDependency], chart_dir: Path | None = None
) -> dict[ValuesPath, str]:
    """{path: tag} for every pinned image tag, bare version field and global.images anchor; {} without values.

    The one complete path set: every writer, the checker and the name/repository
    maps derived from them must start from it.
    """
    if not values:
        return {}
    return {**dict(find_image_and_version_paths(values, deps, chart_dir)), **dict(global_image_paths(values))}


def resolve_entry_path(entry_name: str, paths: Collection[tuple[str, ...]]):
    """Match an images-manifest entry name to a values-tree path by word-split path segments.

    The innermost segment must match the entry's last word, otherwise siblings
    with a shared prefix (zac.solr-operator.solr vs ...zookeeper-operator.zookeeper)
    are indistinguishable. A trailing "image"/"...Image" segment is ignored for
    matching but kept in the returned path."""
    entry_words = words_of(entry_name)
    if not entry_words:
        return None
    norm_entry = "".join(entry_words)

    best_path, best_diff = None, None
    for path in paths:
        diff = _containment_length_diff(path, entry_words, norm_entry)
        if diff == 0:
            return path
        if diff is not None and (best_diff is None or diff < best_diff):
            best_path, best_diff = path, diff
    return best_path


def _containment_length_diff(path: tuple[str, ...], entry_words: list[str], norm_entry: str) -> int | None:
    """Length difference of a containment match of `path` (0: exact), None when it doesn't match.

    Closest length = least unrelated extra text pulled in by the containment match.
    """
    path_words = _descriptive_words(path)
    if not path_words or path_words[-1] != entry_words[-1]:
        return None
    norm_path = "".join(path_words)
    if norm_path in norm_entry or norm_entry in norm_path:
        return abs(len(norm_path) - len(norm_entry))
    return None


def _descriptive_words(path: tuple[str, ...]) -> list[str]:
    """The words of `path`'s segments, a trailing image key left out."""
    descriptive = path[:-1] if path and _is_image_key(path[-1]) else path
    return [word for segment in descriptive for word in words_of(segment)]


# A split entry's comment starts with its component: the top-level values key, then a
# space, " - <image>" or ".<path>"; a sidecar header has "sidecar:" first.
_ENTRY_COMPONENT_RE = re.compile(r"^(?:sidecar:\s*)?(?P<component>[\w-]+)(?=[\s.]|$)", re.IGNORECASE)


def entry_component_prefix(entry: ManifestEntry) -> str | None:
    """The component an entry's own comment starts with (ManifestEntry.comment), or None without one."""
    match = _ENTRY_COMPONENT_RE.match(entry.get("comment", ""))
    return None if match is None else match.group("component")


def entry_group(entry: ManifestEntry, repo_map: Mapping[RepoGroupKey, ValuesPath]) -> RepoGroupKey | None:
    """The repository group an images-manifest entry lists: its "name:" is the group's repository.

    A split_repositories repository has a group per component, all with the
    same name; the component the entry's own comment starts with
    (entry_component_prefix) picks one, by exact match. None when no group, or
    not exactly one, matches."""
    groups = [group for group in repo_map if group.repository == entry["name"]]
    if any(group.component for group in groups):
        component = entry_component_prefix(entry)
        groups = [group for group in groups if group.component == component]
    return groups[0] if len(groups) == 1 else None


def is_unprefixed_split_entry(entry: ManifestEntry, repo_map: Mapping[RepoGroupKey, ValuesPath]) -> bool:
    """Whether `entry` lists a split_repositories repository but its comment names none of its components.

    The checker reports it; fix-doc-consistency removes it and adds the entry again with the prefix."""
    split = any(group.component and group.repository == entry["name"] for group in repo_map)
    return split and entry_group(entry, repo_map) is None


def resolve_entry_image_path(
    entry: ManifestEntry,
    paths: Mapping[ValuesPath, str | None],
    repo_map: Mapping[RepoGroupKey, ValuesPath] | None = None,
) -> ValuesPath | None:
    """Match an images-manifest entry to a values-tree path in `paths`.

    Its repository group first (entry_group); falls back to resolve_entry_path's
    fuzzy matching only for an entry whose "name:" is no group's repository
    (legacy slugs, sidecars without their own dependency)."""
    group = entry_group(entry, repo_map) if repo_map else None
    return entry_group_path(entry, group, paths, repo_map)


def entry_group_path(
    entry: ManifestEntry,
    group: RepoGroupKey | None,
    paths: Mapping[ValuesPath, str | None],
    repo_map: Mapping[RepoGroupKey, ValuesPath] | None,
) -> ValuesPath | None:
    """resolve_entry_image_path with the entry's group (entry_group) already known."""
    path = None if group is None or repo_map is None else repo_map[group]
    if path is not None and path in paths:
        return path
    if repo_map and entry["name"] in group_repositories(repo_map):
        return None
    return resolve_entry_path(entry["name"], paths.keys())
