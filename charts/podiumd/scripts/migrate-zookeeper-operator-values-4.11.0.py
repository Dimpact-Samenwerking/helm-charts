#!/usr/bin/env python3
"""Move an environment's ZooKeeper operator settings to the top-level zookeeper-operator (PodiumD 4.11.0).

PodiumD 4.11.0 installs the ZooKeeper operator from the infonl chart, as its
own dependency `zookeeper-operator`, instead of rendering pravega's operator
itself from zac.solr-operator.zookeeper-operator. Settings an environment made
under

  zac.solr-operator.zookeeper-operator.<key>

for <key> in image, hooks, resources, watchNamespace, nodeSelector, affinity,
tolerations, labels and annotations are no longer read, and the render fails
on them. This script moves each such block, with its comments, to

  zookeeper-operator.<key>

at the end of the file. On the way:

- an image tag of pravega's 0.2.15 is dropped (image.tag of the operator, and
  zookeeper.image.tag of the ZookeeperCluster, which stays where it is): the
  chart pins the infonl images by digest. Any other tag is kept with a CHECK
  note;
- a repository that is pravega's own Docker Hub name is dropped as well (the
  chart's default is the infonl image); a mirror repository is kept with a
  CHECK note: the mirror must hold the infonl image by digest.

A mapping left empty by the move is removed too, so no `key:` without a value
remains (a null would remove the chart's defaults). A file that already has a
top-level zookeeper-operator is refused: merge it by hand.

Only the moved and dropped lines change: comments, quoting and REP_..._REP
placeholders stay as they are. Before writing, the script checks that the
edited file parses to exactly the original values with those keys moved; it
refuses to write a file that does not. Running it twice is safe: the second run
changes nothing.

Exit code: 1 when a file has an error, or under --check when a file needs
migrating; else 0.

Usage:
  pip install ruamel.yaml
  python3 migrate-zookeeper-operator-values-4.11.0.py --dry-run --gemeenten-dir <SSCHostingSync>/applications/gemeenten
  python3 migrate-zookeeper-operator-values-4.11.0.py --gemeenten-dir <SSCHostingSync>/applications/gemeenten
  python3 migrate-zookeeper-operator-values-4.11.0.py path/to/podiumd.yml ...
"""

from __future__ import annotations

import argparse
import copy
import sys

from migrate_common import (
    MigrationError,
    last_line,
    line_indent,
    load_rt,
    load_safe,
    run,
)

OLD_PATH = ("zac", "solr-operator", "zookeeper-operator")
NEW_KEY = "zookeeper-operator"
MOVED = (
    "image",
    "hooks",
    "resources",
    "watchNamespace",
    "nodeSelector",
    "affinity",
    "tolerations",
    "labels",
    "annotations",
)
OLD_VERSION = "0.2.15"
PRAVEGA_REPOS = {
    "image": ("pravega/zookeeper-operator", "docker.io/pravega/zookeeper-operator"),
    "zookeeper": ("pravega/zookeeper", "docker.io/pravega/zookeeper"),
}
# The image mappings to clean: (path below OLD_PATH, which pravega repository).
IMAGES = ((("image",), "image"), (("zookeeper", "image"), "zookeeper"))


def _get(node, path: tuple[str, ...]):
    for key in path:
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node


def _block(doc, path: tuple[str, ...]) -> tuple[int, int]:
    """The 0-based first and last line of the key at `path` and its value."""
    parent = _get(doc, path[:-1])
    key = path[-1]
    start, _ = parent.lc.key(key)
    if parent[key] is None:
        # A key without a value: ruamel puts the value on the next key's line.
        return start, start
    value_line, _ = parent.lc.value(key)
    return start, max(start, last_line(parent[key], value_line))


def _pop(values, path: tuple[str, ...]) -> None:
    """Remove the key at `path`, then every mapping on the way that is left empty."""
    parent = _get(values, path[:-1])
    del parent[path[-1]]
    for depth in range(len(path) - 1, 0, -1):
        node = _get(values, path[:depth])
        if node == {}:
            del _get(values, path[: depth - 1])[path[depth - 1]]


def _delete(text: str, path: tuple[str, ...]) -> str:
    """`text` without the key at `path`, and without every mapping on the way left empty."""
    doc = load_rt(text)
    start, end = _block(doc, path)
    lines = text.split("\n")
    del lines[start : end + 1]
    text = "\n".join(lines)
    for depth in range(len(path) - 1, 0, -1):
        if _get(load_safe(text), path[:depth]) is None:
            start, end = _block(load_rt(text), path[:depth])
            lines = text.split("\n")
            del lines[start : end + 1]
            text = "\n".join(lines)
    return text


def _clean_images(text: str, notes: list[str], dropped: list[tuple[str, ...]]) -> str:
    """Drop pravega's 0.2.15 tags and pravega's own repositories below OLD_PATH; their paths go to `dropped`."""
    for sub, kind in IMAGES:
        image = _get(load_safe(text), OLD_PATH + sub)
        if not isinstance(image, dict):
            continue
        name = ".".join(OLD_PATH + sub)
        tag = image.get("tag")
        if tag is not None:
            if str(tag).split("@", 1)[0].strip() == OLD_VERSION:
                text = _delete(text, OLD_PATH + sub + ("tag",))
                dropped.append(OLD_PATH + sub + ("tag",))
                notes.append(
                    f"{name}.tag: pravega's {OLD_VERSION} dropped (the chart pins the infonl image)"
                )
            else:
                notes.append(
                    f"CHECK {name}.tag is {tag!r}: it replaces the chart's infonl pin; remove it"
                )
        repo = _get(load_safe(text), OLD_PATH + sub + ("repository",))
        if isinstance(repo, str):
            if repo.strip() in PRAVEGA_REPOS[kind]:
                text = _delete(text, OLD_PATH + sub + ("repository",))
                dropped.append(OLD_PATH + sub + ("repository",))
                notes.append(
                    f"{name}.repository: pravega's {repo} dropped (the chart's default is infonl's)"
                )
            else:
                notes.append(
                    f"CHECK {name}.repository is {repo}: mirror the infonl image of the chart by digest"
                )
    return text


def _move(text: str, keys: list[str], notes: list[str]) -> str:
    """Cut each key's block below OLD_PATH and append them under a new top-level NEW_KEY."""
    doc = load_rt(text)
    old = _get(doc, OLD_PATH)
    moved: list[str] = []
    for key in keys:
        start, end = _block(doc, OLD_PATH + (key,))
        _, col = old.lc.key(key)
        for line in text.split("\n")[start : end + 1]:
            if line.strip() and line_indent(line) < col:
                raise MigrationError(
                    f"{'.'.join(OLD_PATH)}.{key}: unexpected layout on line {start + 1}; nothing written"
                )
            moved.append("  " + line[col:] if line.strip() else "")
        notes.append(f"{'.'.join(OLD_PATH)}.{key} -> {NEW_KEY}.{key}")
    for key in reversed(keys):
        text = _delete(text, OLD_PATH + (key,))
    body = text.rstrip("\n")
    return body + ("\n\n" if body else "") + f"{NEW_KEY}:\n" + "\n".join(moved) + "\n"


def migrate_text(
    text: str, _args: argparse.Namespace | None = None
) -> tuple[str, list[str]]:
    original = load_safe(text)
    if not isinstance(_get(original, OLD_PATH), dict):
        return text, []
    notes: list[str] = []
    dropped: list[tuple[str, ...]] = []
    out = _clean_images(text, notes, dropped)
    current = load_safe(out)
    cleaned = copy.deepcopy(original)
    for path in dropped:
        _pop(cleaned, path)
    if current != cleaned:
        raise MigrationError(
            "self-check failed: dropping the pravega images changed other values; nothing written"
        )
    keys = [key for key in MOVED if key in (_get(current, OLD_PATH) or {})]
    if keys and NEW_KEY in current:
        raise MigrationError(
            f"the file has a top-level {NEW_KEY} already; move {', '.join(keys)} by hand"
        )
    if keys:
        out = _move(out, keys, notes)

    want = copy.deepcopy(current)
    if keys:
        old = _get(want, OLD_PATH)
        want[NEW_KEY] = {key: old[key] for key in keys}
        for key in keys:
            _pop(want, OLD_PATH + (key,))
    if load_safe(out) != want:
        raise MigrationError(
            "self-check failed: the edited file does not match the intended values; nothing written"
        )
    return out, notes


if __name__ == "__main__":
    sys.exit(run(__doc__, migrate_text))
