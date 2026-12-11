"""Images-manifest entry grouping, canonical ordering and out-of-order detection.

Entries sharing one dependency/sidecar group move and stay together."""

import re

from collections.abc import Iterable
from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property

from lib.chart.chart_yaml import ChartDependency
from lib.chart.registered_paths import is_primary_image_path
from lib.chart.repo_and_path_resolution import RepoGroupKey
from lib.chart.values_tree_primitives import ValuesPath
from lib.component_docs.doc_lines import remove_lines
from lib.images_manifest import ENTRY_START_RE
from lib.images_manifest import ManifestEntry
from lib.images_manifest import ParsedManifest
from lib.images_manifest import entry_block_end
from lib.images_manifest import entry_line_indices
from lib.images_manifest import parse_manifest_lines
from lib.line_spans import consecutive_spans
from lib.upgradedoc.app_version_and_image_paths import chart_image_paths
from lib.upgradedoc.app_version_and_image_paths import entry_group
from lib.upgradedoc.app_version_and_image_paths import resolve_entry_image_path
from lib.upgradedoc.grouped_comments import comment_lines_above
from lib.upgradedoc.grouped_comments import find_grouped_comment_line
from lib.upgradedoc.grouped_comments import find_preceding_comment_line
from lib.upgradedoc.grouped_comments import path_display_name
from lib.upgradedoc.sorting_and_ordering import MovedItem
from lib.upgradedoc.sorting_and_ordering import moved_items
from lib.upgradedoc.sorting_and_ordering import path_order_key
from lib.upgradedoc.sorting_and_ordering import values_key_order
from lib.upgradedoc.string_and_parsing_basics import is_named_by_changes_item
from lib.upgradedoc.string_and_parsing_basics import normalize_name
from lib.upgradedoc.version_cells import VERSION_PAIR_RE
from lib.yaml_types import YamlMapping

SIDECAR_HEADER_RE = re.compile(r"^#\s{2,}sidecar:\s*(?P<text>.*)$", re.IGNORECASE)

# One _images_manifest_groups group: (entry indices, the first entry's
# values-tree path or None, its display name).
ManifestGroup = tuple[list[int], ValuesPath | None, str]


@dataclass
class EntryResolution:
    """How to resolve a manifest entry to its values-tree path and display name.

    current_paths is precomputed by the caller (ManifestSortContext carries
    values instead)."""

    deps: list[ChartDependency]
    current_paths: dict[tuple[str, ...], str]
    repo_map: dict[RepoGroupKey, tuple[str, ...]]
    canonical_names: dict[str, tuple[str, ...]]

    def entry_group(self, entry: ManifestEntry) -> RepoGroupKey | None:
        """The repository group a manifest entry lists (app_version_and_image_paths.entry_group), or None."""
        return entry_group(entry, self.repo_map)

    def entry_path(self, entry: ManifestEntry) -> ValuesPath | None:
        """The image path a manifest entry resolves to (resolve_entry_image_path), or None."""
        return resolve_entry_image_path(entry, self.current_paths, self.repo_map)

    def display_name(self, path: ValuesPath) -> str:
        """path_display_name of `path`: the name "# Changes:" items and entry comments use."""
        return path_display_name(path, self.deps, self.canonical_names)

    def entry_display_name(self, entry: ManifestEntry) -> tuple[ValuesPath, str] | None:
        """(image path, display name) of a manifest entry, or None when it resolves to no path."""
        path = self.entry_path(entry)
        return None if path is None else (path, self.display_name(path))


@dataclass
class ManifestSortContext:
    """Shared inputs of the manifest sort/position functions.

    Carries values rather than current_paths because these functions derive
    current_paths from values + deps themselves, including global image paths."""

    deps: list[ChartDependency]
    values: YamlMapping
    repo_map: dict[RepoGroupKey, tuple[str, ...]]
    canonical_names: dict[str, tuple[str, ...]]

    @cached_property
    def entry_resolution(self) -> EntryResolution:
        """build_entry_resolution of this context."""
        return build_entry_resolution(self.deps, self.values, self.repo_map, self.canonical_names)


def build_entry_resolution(
    deps: list[ChartDependency],
    values: YamlMapping,
    repo_map: dict[RepoGroupKey, ValuesPath],
    canonical_names: dict[str, ValuesPath],
    paths: dict[ValuesPath, str] | None = None,
) -> EntryResolution:
    """The EntryResolution over chart_image_paths(values, deps); every caller builds it here.

    `paths` is that same chart_image_paths when the caller already has it
    (ChartImageIndex.paths). It includes the global.images anchors; without
    them a shared base image entry (e.g. "curlimages/curl") can't resolve and
    sorts last instead of under "global".
    """
    current_paths = chart_image_paths(values, deps) if paths is None else paths
    return EntryResolution(deps, current_paths, repo_map, canonical_names)


def entry_component(
    entry: ManifestEntry,
    current_paths: Mapping[tuple[str, ...], str | None],
    repo_map: Mapping[RepoGroupKey, tuple[str, ...]] | None,
) -> str | None:
    """The top-level values-tree key an entry resolves to, or None if unresolved."""
    path = resolve_entry_image_path(entry, current_paths, repo_map)
    return path[0] if path else None


def are_manifest_entries_grouped(
    entry_a: ManifestEntry,
    entry_b: ManifestEntry,
    current_paths: Mapping[tuple[str, ...], str | None],
    repo_map: Mapping[RepoGroupKey, tuple[str, ...]] | None,
) -> bool:
    """True when two entries form one shared-comment group: same component and same version.

    Same version is only a proxy for a lockstep bump. Shared by the checker, the
    fixer and the sorter so they agree on grouping."""
    component_a = entry_component(entry_a, current_paths, repo_map)
    return (
        component_a is not None
        and component_a == entry_component(entry_b, current_paths, repo_map)
        and entry_a.get("version") == entry_b.get("version")
    )


def _own_header_top_line(lines: list[str], entry_line_index: int) -> str | None:
    """The raw topmost line of the comment block directly above the entry, or None if none.

    Unlike find_preceding_comment(_line), no version pair is required."""
    above = comment_lines_above(lines, entry_line_index)
    return lines[above[-1]] if above else None


def images_manifest_block_start(lines: list[str], entry_line_idx: int) -> int:
    """Index where the entry's physical block starts: its preceding comment block, or the entry line.

    For a comment shared with an earlier entry this lands on that comment, so
    inserting there never splits a group and a sort moves the group as one unit."""
    above = comment_lines_above(lines, entry_line_idx)
    return above[-1] if above else entry_line_idx


def delete_images_manifest_entry(lines: list[str], entry_line_idx: int) -> None:
    """Deletes the entry block starting at entry_line_idx (its "- name:"
    line up to the next entry, comment or blank line) from `lines`, with
    its own version comment (see find_preceding_comment_line) and any
    comment lines between that and the entry. Comment lines above the
    version comment, e.g. a "# Applicaties" group divider, stay. The
    comment also stays when the next entry directly follows with no
    comment of its own, since that entry shares it. A blank line left
    doubled by the deletion is dropped too, and so is a blank line left
    right below a kept comment, so a divider stays on top of the next
    entry. Deleting the last entry leaves the stub's bare "[]", so the file
    stays a YAML list."""
    block_end = entry_block_end(lines, entry_line_idx, stop_at_comment=True)
    shares_comment = block_end < len(lines) and ENTRY_START_RE.match(lines[block_end]) is not None
    comment_idx = None if shares_comment else find_preceding_comment_line(lines, entry_line_idx)
    start = entry_line_idx if comment_idx is None else comment_idx
    remove_lines(lines, start, block_end)
    _drop_blank_left_at(lines, start)
    if not entry_line_indices(lines):
        _append_empty_list(lines)


def _drop_blank_left_at(lines: list[str], start: int) -> None:
    """Drop the blank line a deletion at `start` left doubled, below a comment, or at the end."""
    if 0 < start < len(lines) and not lines[start].strip():
        above = lines[start - 1]
        if not above.strip() or above.lstrip().startswith("#"):
            lines.pop(start)
    elif start == len(lines) and start > 0 and not lines[start - 1].strip():
        lines.pop(start - 1)


def _append_empty_list(lines: list[str]) -> None:
    """Append the stub's bare "[]" so a manifest without entries stays a YAML list."""
    if lines and not lines[-1].endswith("\n"):
        lines[-1] = f"{lines[-1]}\n"
    lines.append("\n[]\n" if lines and lines[-1].strip() else "[]\n")


def header_name_segment(text: str) -> str:
    """A header's component-name part: the text before its version pair, with trailing dashes stripped.

    Also used for "### ..." Changes headings. Compare the result for exact
    equality, not startswith: "redis-operator - redis" is a prefix of
    "redis-operator - redis-exporter".

    Without a version pair (e.g. "<name> 3.14.7-slim (digest changed)") trailing
    "(...)" asides are stripped from the end, repeatedly, then a bare trailing
    version token. That token is only stripped when an aside was present, so a
    bare-name header never loses its last word. Asides are never cut at the
    first "(": names like "mi-data (MI-data exports)" contain one."""
    version_pair = VERSION_PAIR_RE.search(text)
    if version_pair:
        return text[: version_pair.start()].rstrip(" \t—-")
    without_trailing_asides = re.sub(r"(\s*\([^)]*\))+$", "", text)
    if without_trailing_asides == text:
        return text.rstrip(" \t—-")
    bare_version = re.search(r"\s[A-Za-z0-9][\w.\-]*$", without_trailing_asides)
    name = without_trailing_asides[: bare_version.start()] if bare_version else text
    return name.rstrip(" \t—-")


def find_faulty_manifest_headers(manifest: ParsedManifest, resolution: EntryResolution) -> list[tuple[str, str, str]]:
    """[(entry_name, expected_display_name, problem), ...] for sidecar entries with a bad own header.

    problem is:
    - "missing": no own indented "#   sidecar: ..." header directly above; the
      entry may be silently sharing a preceding entry's header, since
      is_same_group's same-version test is only a proxy for a lockstep bump.
    - "wrong_name": the header's name segment (see header_name_segment) isn't
      exactly "<parent> - <image-basename>" (see path_display_name). Exact equality,
      because one sidecar name can be a prefix of another.

    Primary images (see is_primary_image_path) are exempt. Unresolvable entries
    are skipped (reported elsewhere), as are paths with no owning dependency
    (e.g. "keycloak", "global"): with no parent, the sidecar shape doesn't apply."""
    problems: list[tuple[str, str, str]] = []
    for entry, line_idx in zip(manifest.entries, manifest.entry_line_indices, strict=True):
        resolved = resolution.entry_display_name(entry)
        if resolved is None or is_primary_image_path(resolved[0], resolution.deps):
            continue
        display_name = resolved[1]
        problem = _sidecar_header_problem(_own_header_top_line(manifest.lines, line_idx), display_name)
        if problem is not None:
            problems.append((entry["name"], display_name, problem))
    return problems


def _sidecar_header_problem(top_line: str | None, display_name: str) -> str | None:
    """find_faulty_manifest_headers' problem for one entry's own header line, None when it is right."""
    match = None if top_line is None else SIDECAR_HEADER_RE.match(top_line)
    if match is None:
        return "missing"
    if normalize_name(header_name_segment(match.group("text"))) != normalize_name(display_name):
        return "wrong_name"
    return None


def _images_manifest_groups(manifest: ParsedManifest, resolution: EntryResolution) -> list[ManifestGroup]:
    """[(indices, path, display_name), ...] per group of consecutive entries sharing one comment.

    In current manifest order; path/display_name come from the group's first
    entry (raw name if unresolvable). Shared by the sorter and the out-of-order
    check so both agree on what a group is."""
    entry_count = len(manifest.entries)

    def is_same_group(entry_a: ManifestEntry, entry_b: ManifestEntry) -> bool:
        return are_manifest_entries_grouped(entry_a, entry_b, resolution.current_paths, resolution.repo_map)

    comment_idx_for = [
        find_grouped_comment_line(
            manifest.lines, manifest.entries, manifest.entry_line_indices, entry_index, is_same_group
        )
        for entry_index in range(entry_count)
    ]
    index_groups: list[list[int]] = []
    for entry_index in range(entry_count):
        if (
            entry_index > 0
            and comment_idx_for[entry_index] is not None
            and comment_idx_for[entry_index] == comment_idx_for[entry_index - 1]
        ):
            index_groups[-1].append(entry_index)
        else:
            index_groups.append([entry_index])

    groups: list[ManifestGroup] = []
    for indices in index_groups:
        entry = manifest.entries[indices[0]]
        resolved = resolution.entry_display_name(entry)
        groups.append((indices, None, entry["name"]) if resolved is None else (indices, *resolved))
    return groups


def _group_order_keys(
    groups: list[ManifestGroup], deps: list[ChartDependency], key_order: list[str], values: YamlMapping | None
) -> list[tuple[int, ...]]:
    """path_order_key of each group's path, the key sort_images_manifest_entries orders by."""
    return [path_order_key(path, deps, key_order, values) for _indices, path, _name in groups]


def _collapse_group_blank_lines(group_text: str) -> str:
    """Drop blank lines between entries in group_text, keeping its trailing blank line(s)."""
    lines = group_text.splitlines(keepends=True)
    last_content = len(lines)
    while last_content > 0 and lines[last_content - 1].strip() == "":
        last_content -= 1
    body = [line for line in lines[:last_content] if line.strip() != ""]
    return "".join(body + lines[last_content:])


def _images_manifest_sorted_groups(
    manifest: ParsedManifest, context: ManifestSortContext
) -> tuple[list[ManifestGroup], list[int]]:
    """(groups, order): the groups and the permutation sort_images_manifest_entries applies."""
    groups = _images_manifest_groups(manifest, context.entry_resolution)
    keys = _group_order_keys(groups, context.deps, values_key_order(context.values), context.values)
    return groups, sorted(range(len(groups)), key=lambda gi: keys[gi])


# A single entry has no order to fix, and no Changes coverage to check.
MIN_SORTABLE_ENTRIES = 2


def _parsed_manifest_from_text(text: str) -> tuple[ParsedManifest | None, bool]:
    """(ParsedManifest, True), or (None, False) if text isn't a valid manifest list or has < 2 entries."""
    parsed = parse_manifest_lines(text)
    if parsed is None or len(parsed.entries) < MIN_SORTABLE_ENTRIES:
        return None, False
    return parsed, True


# A group and its 0-based position after sorting.
type PositionedGroup = tuple[ManifestGroup, int]


def _positioned_groups(text: str, context: ManifestSortContext) -> tuple[ParsedManifest, list[PositionedGroup]]:
    """(manifest, [(group, 0-based position after sorting)]) in manifest order; no groups if invalid or < 2 entries."""
    manifest, ok = _parsed_manifest_from_text(text)
    if not ok or manifest is None:
        return ParsedManifest([], [], []), []
    groups, order = _images_manifest_sorted_groups(manifest, context)
    position_of_group = {orig_i: slot for slot, orig_i in enumerate(order)}
    return manifest, [(group, position_of_group[group_index]) for group_index, group in enumerate(groups)]


def manifest_name_positions(text: str, context: ManifestSortContext) -> dict[str, int]:
    """{display_name: 0-based final position} of each entry group after sort_images_manifest_entries' reordering.

    For exact-prefix matching of "# Changes:" items, which the tooling writes
    as f"{name} {old} -> {new}." with this display name; fuzzy basename matching
    fails where alias and image basename differ (e.g. "kiss" vs "kiss-frontend").
    Groups sharing a display name are adjacent; the lowest position wins.
    {} if invalid or fewer than 2 entries."""
    positions: dict[str, int] = {}
    for (_indices, _path, name), position in _positioned_groups(text, context)[1]:
        positions[name] = min(position, positions.get(name, position))
    return positions


def match_item_display_name(rest: str, names: Iterable[str]) -> str | None:
    """The longest of `names` that rest names (see is_named_by_changes_item), or None.

    Exact: a hand-written item that names no display name first matches
    nothing. Longest wins so a sidecar ("keycloak-operator - postgres") beats
    its primary's shorter prefix. Shared by fixer and checker, for both
    manifest display names and upgrade-doc row names."""
    best: str | None = None
    for name in names:
        if is_named_by_changes_item(rest, name) and (best is None or len(name) > len(best)):
            best = name
    return best


def changes_item_order_keys(rests: Iterable[str], display_name_positions: Mapping[str, int]) -> list[int]:
    """Each "# Changes:" item's sort key: the entry position of the display name it names.

    An item naming no display name (hand-written prose) sorts after every
    real one; there is no fuzzy fallback, which can misplace an item by a
    word it merely mentions.
    """
    last = max(display_name_positions.values(), default=-1) + 1
    return [
        display_name_positions[name] if (name := match_item_display_name(rest, display_name_positions)) else last
        for rest in rests
    ]


def _group_texts_and_components(
    lines: list[str], groups: list[ManifestGroup], starts: list[int]
) -> tuple[list[str], list[str | None]]:
    """(per_group_texts, components): each group's text span and its top-level component.

    A multi-entry group's internal blank lines are collapsed here."""
    spans = consecutive_spans(starts, len(lines))
    original_texts = ["".join(lines[start:end]) for start, end in spans]
    # The cross-group merge only sees whole groups, so collapse within a group here.
    per_group_texts = [
        _collapse_group_blank_lines(group_text) if len(indices) > 1 else group_text
        for (indices, _, _), group_text in zip(groups, original_texts, strict=True)
    ]
    components = [path[0] if path else None for _, path, _ in groups]
    return per_group_texts, components


def _merge_ordered_groups(per_group_texts: list[str], components: list[str | None], order: list[int]) -> list[str]:
    """Merge runs of consecutive same-component groups in order into one text block each.

    Blank lines within a run are collapsed; exactly one separates runs. Groups
    with an unresolved (None) component never merge."""
    ordered_texts = [per_group_texts[position] for position in order]
    ordered_components = [components[position] for position in order]

    merged_texts: list[str] = []
    run_start = 0
    for position in range(1, len(ordered_texts) + 1):
        at_end = position == len(ordered_texts)
        if (
            at_end
            or ordered_components[position] is None
            or ordered_components[position] != ordered_components[run_start]
        ):
            run_text = "".join(ordered_texts[run_start:position])
            run_text = _collapse_group_blank_lines(run_text) if position - run_start > 1 else run_text
            # Exactly one blank line between runs: spans never include a leading
            # one, so a missing separator must be added here. The last run ends
            # the file: a group moved there keeps the separator that followed it.
            ending = "\n" if at_end else "\n\n"
            run_text = f"{run_text.rstrip('\n')}{ending}"
            merged_texts.append(run_text)
            run_start = position
    return merged_texts


def _sorted_manifest_text(
    lines: list[str], entry_starts: list[int], groups: list[ManifestGroup], order: list[int]
) -> str:
    """The manifest text with order applied to groups, keeping the leading prefix."""
    starts = [images_manifest_block_start(lines, entry_starts[indices[0]]) for indices, _, _ in groups]
    per_group_texts, components = _group_texts_and_components(lines, groups, starts)
    merged_texts = _merge_ordered_groups(per_group_texts, components, order)
    prefix = "".join(lines[: starts[0]])
    return prefix + "".join(merged_texts)


def sort_images_manifest_entries(text: str, context: ManifestSortContext) -> tuple[str, list[MovedItem]]:
    """Reorder manifest entry groups into values.yaml order, moving each group as one unit.

    Also formats, whether or not anything moved: blank lines between groups of
    the same top-level component are collapsed (a component and its sidecars
    read as one block), and exactly one blank line separates different
    components. A group's span never includes a leading blank line, so a missing
    separator must be inserted, not just excess collapsed. The file ends right
    after the last entry, with no trailing blank line.

    Returns (new_text, moved), moved being [(display_name, old_pos, new_pos)]
    (1-based) for groups that moved; new_text may differ with moved empty when
    only blank lines changed. (text, []) if nothing changed, the text isn't a
    valid manifest or has fewer than 2 entries."""
    manifest, ok = _parsed_manifest_from_text(text)
    if not ok or manifest is None:
        return text, []

    groups, order = _images_manifest_sorted_groups(manifest, context)
    moved = moved_items([display_name for _, _, display_name in groups], order)

    new_text = _sorted_manifest_text(manifest.lines, manifest.entry_line_indices, groups, order)
    if new_text == text:
        return text, []
    return new_text, moved
