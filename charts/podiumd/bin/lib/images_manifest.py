"""docs/images/images-*.yaml: the ManifestEntry type and checked parsing.
A finished manifest has all four fields on every entry (every committed
one does; images_manifest_problem enforces it). A manifest being written
or repaired may still lack url/version/digest on an entry, which the
fixers handle, so only "name" is required by the type."""

import re

from dataclasses import dataclass
from typing import NotRequired
from typing import TypedDict
from typing import TypeGuard

import yaml

from lib.yaml_types import YamlMapping
from lib.yaml_types import YamlShapeError
from lib.yaml_types import YamlValue
from lib.yaml_types import parse_yaml

MANIFEST_ENTRY_KEYS = ("name", "url", "version", "digest")
# The line that starts an entry, and its parts; the fixers edit the text line by line.
ENTRY_START_RE = re.compile(r"^-\s*name:")
# "# Changes:" without a count word: hand-curated headers and IMAGES_STUB_TEMPLATE's fresh one.
BARE_CHANGES_HEADER_RE = re.compile(r"^(?P<indent>#\s*)[Cc]hanges:\s*$")
# "\.\s+", not "\.\s*": a version like "1.17.1" on a continuation line must not look like a new item.
CHANGES_ITEM_RE = re.compile(r"^#\s*(?P<num>\d+)\.\s+(?P<rest>.+)$")
ENTRY_NAME_RE = re.compile(r"^-\s*name:\s*(\S+)\s*$")
ENTRY_URL_RE = re.compile(r"^\s*url:\s*(\S+)\s*$")


class ManifestEntry(TypedDict):
    """One images-manifest entry.

    `comment` is not a YAML key: the text of the topmost line of the comment
    block directly above the entry's "- name:" line, without its "#" (set by
    parse_images_manifest / with_own_comments; absent without one).
    """

    name: str
    url: NotRequired[str]
    version: NotRequired[str]
    digest: NotRequired[str]
    comment: NotRequired[str]


def _entries_problem(entries: YamlValue, *, complete: bool) -> str | None:
    """What is wrong with `entries` as a list of ManifestEntry (with all four
    keys present when `complete`), or None. Entries are counted from 1, as
    a reader of the file counts them."""
    if not isinstance(entries, list) or not all(isinstance(entry, dict) for entry in entries):
        return "does not contain a YAML list of mappings"
    required = MANIFEST_ENTRY_KEYS if complete else ("name",)
    for entry_number, entry in enumerate(entries, start=1):
        problem = _entry_problem(entry, entry_number, required) if isinstance(entry, dict) else None
        if problem is not None:
            return problem
    return None


def _entry_problem(entry: YamlMapping, entry_number: int, required: tuple[str, ...]) -> str | None:
    """What is wrong with one manifest entry: a `required` key missing or a non-string value; None if nothing."""
    missing = [key for key in required if key not in entry]
    if missing:
        return f"entry #{entry_number} is missing key(s): {', '.join(missing)}"
    wrong = [key for key in MANIFEST_ENTRY_KEYS if key in entry and not isinstance(entry[key], str)]
    if wrong:
        return f"entry #{entry_number}: {', '.join(wrong)} must be a quoted string"
    return None


def images_manifest_problem(entries: YamlValue) -> str | None:
    """None if `entries` is a finished images manifest (every entry has all
    four keys), else what is wrong with it."""
    return _entries_problem(entries, complete=True)


def is_images_manifest(entries: YamlValue) -> TypeGuard[list[ManifestEntry]]:
    """Whether `entries` is a list of ManifestEntry (a draft is enough:
    only "name" is required)."""
    return _entries_problem(entries, complete=False) is None


def parse_images_manifest(text: str, source: str) -> list[ManifestEntry]:
    """The entries of the images manifest in `text` ([] for an empty
    document). Raises YamlShapeError naming `source` if they do not match
    ManifestEntry; yaml.YAMLError passes through."""
    entries = parse_yaml(text, source)
    if entries is None:
        return []
    if not is_images_manifest(entries):
        raise YamlShapeError(source, _entries_problem(entries, complete=False) or "not an images manifest")
    return with_own_comments(entries, text)


def with_own_comments(entries: list[ManifestEntry], text: str) -> list[ManifestEntry]:
    """`entries` (parsed from `text`) with each one's own comment set (ManifestEntry.comment).

    Unchanged when the "- name:" lines and entries can't be paired one to one.
    """
    lines = text.splitlines()
    starts = entry_line_indices(lines)
    if len(starts) != len(entries):
        return entries
    for entry, start in zip(entries, starts, strict=True):
        top = start
        while top > 0 and lines[top - 1].lstrip().startswith("#"):
            top -= 1
        if top < start:
            entry["comment"] = lines[top].strip().lstrip("#").strip()
    return entries


def try_parse_images_manifest(text: str) -> list[ManifestEntry] | None:
    """parse_images_manifest, or None when `text` is not valid YAML or not a
    valid images manifest — for fixers, which leave such a document alone
    (the consistency check reports it)."""
    try:
        return parse_images_manifest(text, "images manifest")
    except (yaml.YAMLError, YamlShapeError):
        return None


@dataclass
class ParsedManifest:
    """Parsed manifest entries, their "- name:" line indices and the raw lines, kept in lockstep."""

    entries: list[ManifestEntry]
    entry_line_indices: list[int]
    lines: list[str]


def entry_line_indices(lines: list[str]) -> list[int]:
    """Index of each entry's "- name:" line."""
    return [index for index, line in enumerate(lines) if ENTRY_START_RE.match(line)]


def entry_block_end(lines: list[str], start: int, *, stop_at_comment: bool = False) -> int:
    """End (exclusive) of the entry starting at lines[start]: the next entry or blank line.

    With stop_at_comment also a comment line: the next entry's own "#" header."""
    following = range(start + 1, len(lines))
    ends = (index for index in following if _is_entry_block_end(lines[index], stop_at_comment=stop_at_comment))
    return next(ends, len(lines))


def _is_entry_block_end(line: str, *, stop_at_comment: bool) -> bool:
    if stop_at_comment and line.lstrip().startswith("#"):
        return True
    return bool(ENTRY_START_RE.match(line)) or not line.strip()


def entry_field_line(lines: list[str], start: int, field: str) -> int | None:
    """Index of the "<field>:" line with a value in the entry starting at lines[start], or None."""
    field_re = re.compile(rf"^\s*{re.escape(field)}:\s*\S")
    block = range(start, entry_block_end(lines, start))
    return next((index for index in block if field_re.match(lines[index])), None)


def parse_manifest_lines(text: str) -> ParsedManifest | None:
    """`text` parsed with each entry's line index; None unless it is a valid manifest whose every
    entry has its own "- name:" line, so a fixer never edits the wrong entry (the check reports it)."""
    lines = text.splitlines(keepends=True)
    entries = try_parse_images_manifest(text)
    starts = entry_line_indices(lines)
    if entries is None or len(starts) != len(entries):
        return None
    return ParsedManifest(entries, starts, lines)
