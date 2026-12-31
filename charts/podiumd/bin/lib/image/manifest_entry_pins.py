"""The version/digest an images-<target>.yaml entry must state, shared by the checker and the fixer."""

import re

from collections.abc import Mapping

from lib.chart.pull_and_subchart_resolution import resolved_digest_pin
from lib.chart.repo_and_path_resolution import RepoGroupKey
from lib.chart.values_tree_primitives import replace_scalar_value
from lib.images_manifest import ManifestEntry
from lib.images_manifest import entry_block_end
from lib.images_manifest import parse_manifest_lines
from lib.settings import DigestPinningException
from lib.upgradedoc.app_version_and_image_paths import resolve_entry_image_path
from lib.upgradedoc.chart_image_index import ChartImageIndex
from lib.yaml_types import YamlMapping


def entry_pin(
    entry: ManifestEntry,
    values: YamlMapping,
    paths: Mapping[tuple[str, ...], str | None],
    repo_map: dict[RepoGroupKey, tuple[str, ...]],
    sibling_fields: dict[tuple[str, ...], DigestPinningException],
) -> tuple[tuple[str, ...] | None, str | None]:
    """(path, tag) pinned for an images-manifest entry, digest from a sibling field if needed.

    tag None when the path has no tag; (None, None) when no path matches.
    """
    path = resolve_entry_image_path(entry, paths, repo_map)
    if not path:
        return None, None
    tag = paths[path]
    if not tag:
        return path, tag
    return path, resolved_digest_pin(values, path, tag, sibling_fields) or tag


def _rewrite_entry_pin(lines: list[str], start: int, tag: str) -> None:
    """Sets the version:/digest: lines of the entry starting at
    lines[start] to `tag` ("<version>@<digest>")."""
    version, digest = tag.split("@", 1)
    for line_index in range(start, entry_block_end(lines, start)):
        field_match = re.match(r"^\s*(version|digest):", lines[line_index])
        if field_match:
            lines[line_index] = replace_scalar_value(
                lines[line_index], version if field_match.group(1) == "version" else digest
            )


def sync_entry_pins(
    text: str, index: ChartImageIndex, sibling_fields: dict[tuple[str, ...], DigestPinningException]
) -> tuple[str, list[str]]:
    """Rewrite version:/digest: of entries whose pin differs from `index`'s; digest-less pins are left alone.

    Returns (new_text, [entry name, ...]).
    """
    parsed = parse_manifest_lines(text)
    if parsed is None:
        return text, []
    lines = parsed.lines
    synced: list[str] = []
    for start, entry in zip(parsed.entry_line_indices, parsed.entries, strict=True):
        _path, tag = entry_pin(entry, index.values, index.paths, index.repo_map, sibling_fields)
        written = f"{entry.get('version')}@{entry.get('digest')}"
        if tag is None or "@" not in tag or tag == written:
            continue
        _rewrite_entry_pin(lines, start, tag)
        synced.append(entry["name"])
    return "".join(lines), synced
