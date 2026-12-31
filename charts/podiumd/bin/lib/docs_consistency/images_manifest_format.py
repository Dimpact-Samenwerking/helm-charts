"""Check docs/images/images-<version>.yaml is consistent with the chart and itself.

Entries must match Chart.yaml/values.yaml; the "# Changes:" items must name a
component or image as its table row does, cover every entry and state the right
versions. Ordering and numbering are fix-doc-consistency's (see its dry-run).
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import yaml

from lib.chart.chart_yaml import ChartDependency
from lib.chart.registered_paths import native_components
from lib.chart.repo_and_path_resolution import RepoGroupKey
from lib.chart.repo_and_path_resolution import RepoGroups
from lib.chart.repo_and_path_resolution import group_repositories
from lib.chart.repo_and_path_resolution import repository_group_key
from lib.chart.values_tree_primitives import ValuesPath
from lib.chart.values_tree_primitives import dep_for_values_key
from lib.chart.values_tree_primitives import values_key_of
from lib.component_docs.images_manifest_changes_header import uncovered_manifest_entries
from lib.fix_doc_consistency import manifest_entries_core
from lib.image.repository_check import find_images_without_repository
from lib.images_manifest import ManifestEntry
from lib.images_manifest import ParsedManifest
from lib.images_manifest import entry_line_indices
from lib.images_manifest import images_manifest_problem
from lib.images_manifest import is_images_manifest
from lib.images_manifest import with_own_comments
from lib.settings import DigestPinningException
from lib.upgradedoc.app_version_and_image_paths import actual_app_version
from lib.upgradedoc.app_version_and_image_paths import entry_group_path
from lib.upgradedoc.app_version_and_image_paths import is_unprefixed_split_entry
from lib.upgradedoc.chart_image_index import StateImageIndexes
from lib.upgradedoc.chart_image_index import entry_resolution_of
from lib.upgradedoc.consistency_checks import find_wrong_dependency_claims
from lib.upgradedoc.consistency_checks import resolve_component_identity
from lib.upgradedoc.grouped_comments import find_grouped_comment_line
from lib.upgradedoc.grouped_comments import find_grouped_preceding_comment
from lib.upgradedoc.grouped_comments import parse_changes_block
from lib.upgradedoc.grouped_comments import path_display_name
from lib.upgradedoc.images_manifest_list_diff import ManifestDiffContext
from lib.upgradedoc.images_manifest_list_diff import ManifestDiffInputs
from lib.upgradedoc.images_manifest_list_diff import find_images_manifest_list_diff
from lib.upgradedoc.images_manifest_ordering import MIN_SORTABLE_ENTRIES
from lib.upgradedoc.images_manifest_ordering import EntryResolution
from lib.upgradedoc.images_manifest_ordering import are_manifest_entries_grouped
from lib.upgradedoc.images_manifest_ordering import build_entry_resolution
from lib.upgradedoc.images_manifest_ordering import find_faulty_manifest_headers
from lib.upgradedoc.string_and_parsing_basics import VersionRow
from lib.upgradedoc.string_and_parsing_basics import extract_source_version
from lib.upgradedoc.string_and_parsing_basics import extract_target_version
from lib.upgradedoc.string_and_parsing_basics import normalize_version
from lib.yaml_types import YamlMapping
from lib.yaml_types import YamlShapeError
from lib.yaml_types import parse_yaml


@dataclass
class ManifestCheckContext:
    """check_images_manifest_format's raw inputs; chart_dir=None skips chart_dir-gated checks."""

    upgrade_docs_baseline: str | None
    podiumd_version: str
    deps: list[ChartDependency]
    values: YamlMapping
    baseline_values: YamlMapping | None
    chart_dir: Path | None = None
    baseline_deps: list[ChartDependency] | None = None


@dataclass
class ResolvedManifest:
    """A manifest's parsed entries and how to resolve each to its values-tree path/display name."""

    entries: list[ManifestEntry]
    resolution: EntryResolution
    repo_groups: RepoGroups
    sibling_fields: dict[ValuesPath, DigestPinningException]


@dataclass
class ListDiffInputs:
    """find_images_manifest_list_diff's caller-varying inputs (manifest, baseline_paths)."""

    manifest: ResolvedManifest
    baseline_paths: dict[ValuesPath, str]


def entries_without_mention(text: str, entries: list[ManifestEntry], resolution: EntryResolution) -> list[str]:
    """Display names of every entry group with no "# Changes:" item resolving to it.

    The check counterpart of add_missing_manifest_entries' backfill pass,
    through the same uncovered_manifest_entries: list-diff only catches
    changed images without an entry, not entries missing from the header.
    `entries` are text's parsed entries; [] for fewer than 2.
    """
    if len(entries) < MIN_SORTABLE_ENTRIES:
        return []
    lines = text.splitlines(keepends=True)
    return sorted({name for _idx, name in uncovered_manifest_entries(lines, resolution)})


def _manifest_resolution_context(context: ManifestCheckContext) -> tuple[StateImageIndexes, EntryResolution]:
    """(StateImageIndexes, the target's EntryResolution) derived from `context`, computed once up front.

    Needed early: canonical "<key> - <image-basename>" Changes items resolve via their known
    values-tree path, which text-only matching can't do. Empty chart_dir-gated parts
    when context.chart_dir is None.
    """
    indexes = StateImageIndexes.build(context.chart_dir, context.deps, context.values, context.baseline_values)
    index = indexes.target
    if context.chart_dir is None:
        return indexes, build_entry_resolution(context.deps, index.values, {}, {}, index.paths)
    return indexes, entry_resolution_of(index)


def _item_version_mismatches(
    name: str, item: VersionRow, actual_app: str | None, actual_chart: str | None, baseline_app: str | None
):
    """One issue per version cell an item claims that disagrees with a known actual value."""
    issues: list[str] = []
    if item["app"] and actual_app and normalize_version(item["app"]) != normalize_version(actual_app):
        issues.append(f'{name}: Changes item "{item["name"]}" target app "{item["app"]}" != values.yaml "{actual_app}"')
    if item["chart"] and actual_chart and normalize_version(item["chart"]) != normalize_version(actual_chart):
        issues.append(
            f'{name}: Changes item "{item["name"]}" target chart "{item["chart"]}" != Chart.yaml "{actual_chart}"'
        )
    if item["app_source"] and baseline_app and normalize_version(item["app_source"]) != normalize_version(baseline_app):
        issues.append(
            f'{name}: Changes item "{item["name"]}" source app '
            f'"{item["app_source"]}" != upgrade_docs_baseline "{baseline_app}"'
        )
    return issues


def _entries_by_path(resolved: ResolvedManifest) -> dict[ValuesPath, ManifestEntry]:
    """{values path: entry} for every path of every entry's repository (one entry covers all its paths)."""
    resolution = resolved.resolution
    by_path: dict[ValuesPath, ManifestEntry] = {}
    for entry in resolved.entries:
        group = resolution.entry_group(entry)
        path = entry_group_path(entry, group, resolution.current_paths, resolution.repo_map)
        fallback = [] if path is None else [path]
        for group_path in fallback if group is None else resolved.repo_groups.get(group, fallback):
            by_path.setdefault(group_path, entry)
    return by_path


def _changes_item_issues(
    name: str, item: VersionRow, resolved: ResolvedManifest, context: ManifestCheckContext
) -> list[str]:
    """Issues for one "# Changes:" item: naming nothing it can be checked against, or a version mismatch.

    The item resolves as its table row does (resolve_component_identity): a canonical
    sidecar/shared-image name to its entry, a dependency to its versions, a native
    component to its primary pin's version. Never by a word it merely mentions.
    """
    identity = resolve_component_identity(item["name"], context.deps, resolved.resolution.canonical_names)
    dep = dep_for_values_key(context.deps, identity[1]) if identity and identity[0] == "dep" else None
    if dep is not None:
        values_key = values_key_of(dep)
        actual_app = actual_app_version(context.values, values_key, dep["name"], chart_dir=context.chart_dir, dep=dep)
        baseline_app = (
            actual_app_version(context.baseline_values, values_key, dep["name"]) if context.baseline_values else None
        )
        return _item_version_mismatches(name, item, actual_app, str(dep["version"]), baseline_app)
    if identity is not None and identity[0] != "sidecar" and identity[1] in native_components(context.chart_dir):
        # A native component resolves as its table row does (resolve_component_row):
        # by its primary pin, never by whichever manifest entry under its key comes
        # first (frankgateway's nginx-unprivileged shim can precede its own image).
        actual_app = actual_app_version(context.values, identity[1], identity[1], chart_dir=context.chart_dir)
        return _item_version_mismatches(name, item, actual_app, None, None)
    entries = _entries_by_path(resolved)
    entry = None
    if identity is not None and identity[0] == "sidecar":
        entry = entries.get(identity[1])
    elif identity is not None:
        component_key = identity[1]
        entry = next((manifest_entry for path, manifest_entry in entries.items() if path[0] == component_key), None)
    if entry is None:
        return [
            (
                f'{name}: Changes item "{item["name"]}" — no matching Chart.yaml dependency or images-manifest entry; '
                "start it with the row name, as fix-doc-consistency writes it"
            )
        ]
    # A sidecar, shared or native image: its entry has the version, and there is no chart.
    return _item_version_mismatches(name, item, entry.get("version"), None, None)


def _changes_block_item_issues(name: str, text: str, resolved: ResolvedManifest, context: ManifestCheckContext):
    """One issue per "# Changes:" item whose versions disagree with reality or that names nothing.

    Also flags free-form items word-matching a dependency another item already claims
    exactly (e.g. "Kiss's ECK-managed Elasticsearch ..." matching "kiss").
    """
    items = list(parse_changes_block(text))
    duplicate_names, wrong_fuzzy_names = find_wrong_dependency_claims([item["name"] for item in items], context.deps)
    issues: list[str] = []
    for item in items:
        if item["name"] in duplicate_names | wrong_fuzzy_names:
            issues.append(
                f'{name}: Changes item "{item["name"]}" is wrong or stale — not found in Chart.yaml or values.yaml'
            )
        else:
            issues.extend(_changes_item_issues(name, item, resolved, context))
    return issues


def _comment_version_mismatches(
    name: str, entry: ManifestEntry, comment: str, resolution: EntryResolution, baseline_paths: dict[ValuesPath, str]
):
    """Issues for one entry's preceding comment: target vs actual, source vs baseline."""
    issues: list[str] = []
    target = extract_target_version(comment)
    version = entry.get("version", "")  # present: check_images_manifest_format checked completeness first
    if target and normalize_version(target) != normalize_version(version):
        issues.append(f'{name}: entry "{entry["name"]}" comment says target "{target}", entry version is "{version}"')

    if baseline_paths:
        path = resolution.entry_path(entry)
        baseline_tag = baseline_paths.get(path) if path else None
        baseline_version = baseline_tag.split("@")[0] if baseline_tag else None
        source = extract_source_version(comment)
        if source and baseline_version and normalize_version(source) != normalize_version(baseline_version):
            issues.append(
                f'{name}: entry "{entry["name"]}" comment says source '
                f'"{source}", upgrade_docs_baseline actually has "{baseline_version}"'
            )
    return issues


def _entry_comment_issues(
    name: str,
    lines: list[str],
    resolved: ResolvedManifest,
    entry_starts: list[int],
    comments: "_CommentExpectation",
):
    """One issue per entry whose preceding comment is missing or disagrees on versions or status word.

    A single issue instead when parsed entries and "- name:" lines differ in count, since
    they can't then be paired.
    """

    if len(resolved.entries) != len(entry_starts):
        return [
            (
                f"{name}: found {len(resolved.entries)} manifest entries but "
                f'{len(entry_starts)} lines matched by "^-\\s*name:" -- cannot '
                f"reliably match entries to their preceding comments"
            )
        ]

    def is_same_group(entry_a: ManifestEntry, entry_b: ManifestEntry) -> bool:
        return are_manifest_entries_grouped(
            entry_a, entry_b, resolved.resolution.current_paths, resolved.resolution.repo_map
        )

    issues: list[str] = []
    for index, (entry, _line_idx) in enumerate(zip(resolved.entries, entry_starts, strict=True)):
        comment = find_grouped_preceding_comment(lines, resolved.entries, entry_starts, index, is_same_group)
        if not comment:
            issues.append(f'{name}: entry "{entry["name"]}" has no preceding comment')
            continue
        mismatches = _comment_version_mismatches(name, entry, comment, resolved.resolution, comments.baseline_paths)
        if not mismatches:
            comment_idx = find_grouped_comment_line(lines, resolved.entries, entry_starts, index, is_same_group)
            mismatches = _comment_status_mismatch(name, entry, comment_idx, lines, comments.written_lines)
        issues.extend(mismatches)
    return issues


@dataclass(frozen=True)
class _CommentExpectation:
    """The baseline paths, and the manifest's lines as fix_images_manifest_entries writes them (None
    without a baseline): what an entry comment is checked against."""

    baseline_paths: dict[ValuesPath, str]
    written_lines: list[str] | None


def _written_comment_lines(text: str, resolved: ResolvedManifest, context: ManifestCheckContext) -> list[str] | None:
    """`text`'s lines after fix_images_manifest_entries, the writer of the entry comments; None without a baseline."""
    if not context.baseline_values or context.chart_dir is None:
        return None
    written, _changed, _unresolved = manifest_entries_core.fix_images_manifest_entries(
        text,
        manifest_entries_core.ManifestEntriesContext(
            context.chart_dir,
            context.deps,
            context.values,
            context.baseline_values,
            resolved.resolution.repo_map,
            baseline_release=manifest_entries_core.BaselineRelease(
                context.upgrade_docs_baseline, context.baseline_deps
            ),
        ),
    )
    return written.splitlines()


def _comment_status_mismatch(
    name: str, entry: ManifestEntry, comment_idx: int | None, lines: list[str], written_lines: list[str] | None
) -> list[str]:
    """An issue when the writer would rewrite this entry's comment line, e.g. its status word."""
    if comment_idx is None or written_lines is None or len(written_lines) != len(lines):
        return []
    current, written = lines[comment_idx].strip(), written_lines[comment_idx].strip()
    if current == written:
        return []
    return [f'{name}: entry "{entry["name"]}" comment "{current}" should be "{written}"']


def _sidecar_header_issues(name: str, parsed: ParsedManifest, resolution: EntryResolution):
    """One issue per sidecar entry lacking its own "# sidecar: <parent> - <image-basename> ..." header.

    Borrowing a preceding entry's header via is_same_group is wrong when versions merely
    coincide (kiss-elastic-sync 0.3.3 -> 3.0.0 under "# KISS — 2.2.4 -> 3.0.0").
    """
    issues: list[str] = []
    for entry_name, expected, problem in find_faulty_manifest_headers(parsed, resolution):
        if problem == "missing":
            issues.append(
                f'{name}: entry "{entry_name}" is a sidecar of "{expected.split(" - ")[0]}" '
                f'but has no own "#   sidecar: {expected} ..." header — it may be sharing a '
                f"preceding entry's header, which only describes THAT entry's own version bump"
            )
        else:
            issues.append(f'{name}: entry "{entry_name}" has its own sidecar header, but it does not name "{expected}"')
    return issues


def _missing_mention_issues(name: str, text: str, parsed: ParsedManifest, resolution: EntryResolution):
    """One issue per entry with no "# Changes:" mention at all (see
    entries_without_mention)."""
    return [
        f'{name}: image "{entry_name}" has an entry but no mention in the "# Changes:" list'
        for entry_name in entries_without_mention(text, parsed.entries, resolution)
    ]


def _structural_issues(name: str, text: str, parsed: ParsedManifest, resolution: EntryResolution):
    """chart_dir-gated structural checks: sidecar headers and Changes coverage.

    fix-doc-consistency orders the entries and "# Changes:" items and numbers the items.
    """
    issues = _sidecar_header_issues(name, parsed, resolution)
    issues.extend(_missing_mention_issues(name, text, parsed, resolution))
    return issues


def expected_entry_name(entry: ManifestEntry) -> str | None:
    """The expected "name:" for `entry`: its "url:" minus the registry host (the ACR mirror
    name), or None without a "url:". Same key fix_manifest_entry_names uses."""
    url = entry.get("url")
    return repository_group_key(url) if isinstance(url, str) else None


def _renamable_entry_names(entries: list[ManifestEntry], repo_map: Mapping[RepoGroupKey, ValuesPath]) -> set[str]:
    """Names that differ from expected_entry_name but are known repositories.

    Renaming would make them resolve, so _entry_name_issues already reports them.
    """
    return {
        str(entry["name"])
        for entry in entries
        if (expected := expected_entry_name(entry)) is not None
        and str(entry["name"]) != expected
        and expected in group_repositories(repo_map)
    }


def _entry_name_issues(name: str, entries: list[ManifestEntry]) -> list[str]:
    """One issue per entry whose "name:" is not its expected_entry_name."""
    return [
        f'{name}: entry "{entry["name"]}" should be named "{expected}" (its url minus the registry host)'
        for entry in entries
        if (expected := expected_entry_name(entry)) is not None and str(entry["name"]) != expected
    ]


def _list_diff_issues(name: str, inputs: ListDiffInputs, context: ManifestCheckContext) -> list[str]:
    """The list-diff check: every changed image needs an entry and every entry a real change.

    Only called with non-empty baseline_paths and a chart_dir.
    """
    if context.chart_dir is None:
        return []
    unresolvable_paths = set(find_images_without_repository(context.chart_dir))
    missing_paths, stale_entries, unmatched_entries = find_images_manifest_list_diff(
        ManifestDiffInputs(
            inputs.manifest.entries,
            inputs.manifest.resolution.current_paths,
            inputs.baseline_paths,
            inputs.manifest.resolution.repo_map,
            inputs.manifest.repo_groups,
            unresolvable_paths,
            context=ManifestDiffContext(
                chart_dir=context.chart_dir,
                deps=context.deps,
                upgrade_docs_baseline=context.upgrade_docs_baseline,
                values=context.values,
                baseline_values=context.baseline_values,
                sibling_fields=inputs.manifest.sibling_fields,
            ),
        )
    )
    resolution = inputs.manifest.resolution
    issues = [
        f'{name}: image "{path_display_name(path, resolution.deps, resolution.canonical_names)}" '
        f"changed vs {context.upgrade_docs_baseline} but has no entry"
        for path in missing_paths
    ]
    issues.extend(
        f'{name}: entry "{entry["name"]}" is listed but its image did not change vs {context.upgrade_docs_baseline}'
        for entry in stale_entries
    )
    repo_map = inputs.manifest.resolution.repo_map
    renamable = _renamable_entry_names(inputs.manifest.entries, repo_map)
    for entry in unmatched_entries:
        if is_unprefixed_split_entry(entry, repo_map):
            issues.append(
                f'{name}: entry "{entry["name"]}" (one group per component, split_repositories) needs a comment '
                f'starting with its component, e.g. "<component> - <image> <version>"'
            )
        elif entry["name"] not in renamable:
            issues.append(f'{name}: entry "{entry["name"]}" is wrong or stale — not found in Chart.yaml or values.yaml')
    return issues


def check_images_manifest_format(images_path: Path, context: ManifestCheckContext) -> list[str]:
    """Existence, YAML, header, entry-name and list-diff checks for the images manifest.

    The manifest counterpart of check_baseline_doc_set. `context` is a ManifestCheckContext.
    """
    if not images_path.is_file():
        return [f'expected "{images_path.name}" does not exist']

    text = images_path.read_text(encoding="utf-8")
    try:
        entries = parse_yaml(text, images_path.name)
    except yaml.YAMLError as error:
        return [f"{images_path.name} is not valid YAML: {error}"]
    except YamlShapeError as error:
        return [str(error)]
    problem = images_manifest_problem(entries)
    if problem is not None or not is_images_manifest(entries):
        return [f"{images_path.name} {problem}"]
    entries = with_own_comments(entries, text)

    # fix-doc-consistency writes the "Baseline:" and "... vs ..." header lines.
    issues = _entry_name_issues(images_path.name, entries)

    indexes, resolution = _manifest_resolution_context(context)
    repo_groups = {} if context.chart_dir is None else indexes.target.repo_groups
    resolved = ResolvedManifest(entries, resolution, repo_groups, indexes.target.sibling_fields)
    issues.extend(_changes_block_item_issues(images_path.name, text, resolved, context))

    lines = text.splitlines()
    line_indices = entry_line_indices(lines)
    baseline_paths = indexes.baseline_values.paths
    comments = _CommentExpectation(baseline_paths, _written_comment_lines(text, resolved, context))
    issues.extend(_entry_comment_issues(images_path.name, lines, resolved, line_indices, comments))

    if context.chart_dir is not None:
        parsed = ParsedManifest(entries, line_indices, lines)
        issues.extend(_structural_issues(images_path.name, text, parsed, resolution))

    # baseline_paths is empty without a resolvable baseline, so "changed" can't be computed.
    if baseline_paths and context.chart_dir is not None:
        list_diff_inputs = ListDiffInputs(resolved, baseline_paths)
        issues.extend(_list_diff_issues(images_path.name, list_diff_inputs, context))

    return issues
