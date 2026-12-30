#!/usr/bin/env python3
"""Move an environment's own Maykin app extraEnvVars to extraEnvVarsAppend in gemeente values (PodiumD 4.11.0).

From PodiumD 4.11.0 each Maykin app's extraEnvVars is podiumd's template: it
renders the app's podiumdEnvVars merged by name with the environment's
<app>.extraEnvVarsAppend. An environment's own <app>.extraEnvVars list
replaces that template, and the render fails.

For every app whose podiumdEnvVars the chart sets, this script renames an own
<app>.extraEnvVars list to extraEnvVarsAppend and drops each entry equal to
one of podiumd's entries (a copy). An entry with a name podiumd also uses but
another value stays: it replaces podiumd's entry, and the script reports it.
When no entry is left, the key goes.

Not migrated, reported as an error: a non-empty flow-style list, a value that
is not a list, or an app that already has extraEnvVarsAppend. An empty list is
removed: it holds nothing to keep, and an own [] would replace podiumd's entries.

The file is edited line by line: the key is renamed and the dropped entries'
lines (with the comments just above them) are removed, so other comments,
quoting and REP_..._REP placeholders stay. Before writing, the script checks
that the edited file parses to exactly the intended values. Running it twice
is safe: the second run changes nothing.

Exit code: 1 when a file has an error, or under --check when a file needs
migrating; else 0.

Usage:
  pip install ruamel.yaml
  python3 migrate-extra-env-vars-append-4.11.0.py --dry-run --gemeenten-dir <SSCHostingSync>/applications/gemeenten
  python3 migrate-extra-env-vars-append-4.11.0.py --gemeenten-dir <SSCHostingSync>/applications/gemeenten
  python3 migrate-extra-env-vars-append-4.11.0.py path/to/podiumd.yml ...
"""

from __future__ import annotations

import argparse
import copy
import sys

from migrate_common import MigrationError
from migrate_common import chart_defaults
from migrate_common import line_indent
from migrate_common import load_rt
from migrate_common import load_safe
from migrate_common import run

OLD_KEY = "extraEnvVars"
NEW_KEY = "extraEnvVarsAppend"
PODIUMD_KEY = "podiumdEnvVars"


def podiumd_entries() -> dict[str, list]:
    """Each app's podiumdEnvVars from the chart's values.yaml, in its order."""
    return {
        app: block[PODIUMD_KEY]
        for app, block in chart_defaults().items()
        if isinstance(block, dict) and isinstance(block.get(PODIUMD_KEY), list)
    }


def _is_comment_or_blank(line: str) -> bool:
    return not line.strip() or line.lstrip().startswith("#")


def _list_end(lines: list[str], key_line: int, key_col: int) -> int:
    """The line after the block list under the key on key_line; trailing comments belong to what follows."""
    stop = key_line + 1
    for n in range(key_line + 1, len(lines)):
        line = lines[n]
        if _is_comment_or_blank(line):
            continue
        indent = line_indent(line)
        if indent < key_col or (indent == key_col and not line.lstrip().startswith("- ")):
            break
        stop = n + 1
    return stop


def _item_ranges(lines: list[str], seq, key_line: int, end: int) -> list[tuple[int, int]]:
    """(start, stop) lines of each list item, with the comment lines just above it."""
    starts = [seq.lc.item(i)[0] for i in range(len(seq))]
    ranges = []
    for i, start in enumerate(starts):
        lead = start
        floor = key_line + 1 if i == 0 else starts[i - 1] + 1
        while lead > floor and _is_comment_or_blank(lines[lead - 1]) and lines[lead - 1].strip():
            lead -= 1
        stop = starts[i + 1] if i + 1 < len(starts) else end
        ranges.append((lead, stop))
    # An item ends where the next one's leading comments start.
    return [(start, ranges[i + 1][0] if i + 1 < len(ranges) else stop) for i, (start, stop) in enumerate(ranges)]


def migrate_text(text: str, _args: argparse.Namespace | None = None) -> tuple[str, list[str]]:
    doc = load_safe(text)
    if not isinstance(doc, dict):
        return text, []
    want = copy.deepcopy(doc)
    lines = text.split("\n")
    remove: set[int] = set()
    renames: list[tuple[int, int]] = []
    notes: list[str] = []
    rt = None
    for app, podiumd in podiumd_entries().items():
        block = doc.get(app)
        if not isinstance(block, dict) or OLD_KEY not in block:
            continue
        own = block[OLD_KEY]
        path = f"{app}.{OLD_KEY}"
        if isinstance(own, str) and own == chart_defaults()[app].get(OLD_KEY):
            continue
        if not isinstance(own, list):
            raise MigrationError(f"{path} is not a list: move it to {app}.{NEW_KEY} by hand")
        if NEW_KEY in block:
            raise MigrationError(f"{app} has both {OLD_KEY} and {NEW_KEY}: merge them by hand")
        rt = rt if rt is not None else load_rt(text)
        seq = rt[app][OLD_KEY]
        if seq and seq.fa.flow_style():
            raise MigrationError(f"{path} is a flow-style list: move it to {app}.{NEW_KEY} by hand")
        key_line, key_col = rt[app].lc.key(OLD_KEY)
        end = _list_end(lines, key_line, key_col)
        podiumd_names = {str(e.get("name")) for e in podiumd if isinstance(e, dict)}
        keep = []
        for (start, stop), entry in zip(_item_ranges(lines, seq, key_line, end), own, strict=True):
            if entry in podiumd:
                remove.update(range(start, stop))
                continue
            keep.append(entry)
            name = str(entry.get("name")) if isinstance(entry, dict) else "?"
            if name in podiumd_names:
                notes.append(f"CHECK {app}.{NEW_KEY}: {name} differs from podiumd's entry and replaces it")
        dropped = len(own) - len(keep)
        del want[app][OLD_KEY]
        if keep:
            want[app][NEW_KEY] = keep
            renames.append((key_line, key_col))
            notes.append(
                f"{path} -> {app}.{NEW_KEY}: {dropped} copy(ies) of podiumd's entries dropped, {len(keep)} kept"
            )
        else:
            remove.update(range(key_line, end))
            if not want[app]:
                # A bare "<app>:" is null, and Helm then drops the chart's own values for the app.
                want[app] = {}
                app_line = rt.lc.key(app)[0]
                lines[app_line] = lines[app_line].replace(f"{app}:", f"{app}: {{}}", 1)
            notes.append(f"{path}: removed, every entry was a copy of podiumd's")
    if rt is None:
        return text, notes
    for key_line, key_col in renames:
        line = lines[key_line]
        if not line[key_col:].startswith(f"{OLD_KEY}:"):
            raise MigrationError(f"line {key_line + 1}: unexpected layout of {OLD_KEY}; nothing written")
        lines[key_line] = line[:key_col] + NEW_KEY + line[key_col + len(OLD_KEY) :]
    new = "\n".join(line for n, line in enumerate(lines) if n not in remove)
    if load_safe(new) != want:
        raise MigrationError("self-check failed: the edited file does not match the intended values; nothing written")
    return new, notes


if __name__ == "__main__":
    sys.exit(run(__doc__, migrate_text))
