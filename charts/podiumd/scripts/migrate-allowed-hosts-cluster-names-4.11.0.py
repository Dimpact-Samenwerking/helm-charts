#!/usr/bin/env python3
"""Add each Django app's Service cluster names to its own allowedHosts (PodiumD 4.11.0, podiumd-chart-49).

The hosting standard requires every app to answer on its Service's cluster
name, <service>.<namespace>.svc.cluster.local. The chart default of
<app>.settings.allowedHosts, ".svc.cluster.local", covers it, but an
environment that sets its own allowedHosts replaces that default, and the app
then answers 400 to the name. podiumd cannot add it for the environment: the
sub-charts take ALLOWED_HOSTS only from settings.allowedHosts.

For each app below that is enabled and sets its own settings.allowedHosts, the
script appends every name of these that the value does not cover yet:

  openzaak, openarchiefbeheer, openklant,  <service>.<ns>.svc.cluster.local and
  openformulieren, openinwoner, openbeheer <service>-nginx.<ns>.svc.cluster.local
  opennotificaties, referentielijsten,     <service>.<ns>.svc.cluster.local
  openvtb
  objecten                                 objecten.<ns>.svc.cluster.local, and
                                           objecttypen.<ns>.svc.cluster.local while
                                           objecttypenCompatService is enabled

<service> is the app's fullname as the chart renders it: fullnameOverride, else
<release>-<nameOverride or app>. Values the file does not set come from this
chart's values.yaml. A name is covered by "*", by the exact name, or by an
entry that starts with a dot and ends the name (".svc.cluster.local",
".cluster.local"), ignoring case and spaces: the same test as the chart's NOTES
warning (podiumd.allowedHostsWithoutClusterName). An unset allowedHosts is left
alone (the chart default covers it). A value that is a REP_..._REP placeholder,
or not a string, is left alone with a CHECK note.

Only the allowedHosts value is changed, on its own line: comments, quoting and
other REP_..._REP placeholders stay as they are. Before writing, the script
checks that the edited file parses to exactly the original values with the
longer allowedHosts; it refuses to write a file that does not. Running it twice
is safe: the second run changes nothing.

Exit code: 1 when a file has an error, or under --check when a file needs
migrating; else 0.

Usage:
  pip install ruamel.yaml
  python3 migrate-allowed-hosts-cluster-names-4.11.0.py --dry-run --gemeenten-dir <SSCHostingSync>/applications/gemeenten
  python3 migrate-allowed-hosts-cluster-names-4.11.0.py --gemeenten-dir <SSCHostingSync>/applications/gemeenten
  python3 migrate-allowed-hosts-cluster-names-4.11.0.py path/to/podiumd.yml ...
"""

from __future__ import annotations

import argparse
import copy
import re
import sys
from pathlib import Path

from migrate_common import MigrationError
from migrate_common import load_rt
from migrate_common import load_safe
from migrate_common import run

# The apps, in values.yaml order, and whether a <service>-nginx Service sends them traffic.
APPS = {
    "openzaak": True,
    "opennotificaties": False,
    "objecten": False,
    "openarchiefbeheer": True,
    "openklant": True,
    "openformulieren": True,
    "openinwoner": True,
    "referentielijsten": False,
    "openbeheer": True,
    "openvtb": False,
}
CHART_VALUES = Path(__file__).resolve().parent.parent / "values.yaml"
PLACEHOLDER = re.compile(r"REP_\w+_REP")
_defaults: dict | None = None


def chart_defaults() -> dict:
    """This chart's values.yaml, loaded once."""
    global _defaults  # noqa: PLW0603 -- a cache for the one values.yaml every file needs
    if _defaults is None:
        _defaults = load_safe(CHART_VALUES.read_text(encoding="utf-8")) or {}
    return _defaults


def _app_block(doc: dict, app: str) -> dict:
    """The file's `app` mapping, {} when absent."""
    block = doc.get(app) or {}
    if not isinstance(block, dict):
        raise MigrationError(f"{app} is not a mapping")
    return block


def _setting(doc: dict, app: str, key: str):
    """The app's top-level `key`: the file's value when it sets one, else the chart default."""
    own = _app_block(doc, app)
    if key in own:
        return own[key]
    return (chart_defaults().get(app) or {}).get(key)


def fullname(doc: dict, app: str, release: str) -> str:
    """The app's fullname, as podiumd.subchartFullname renders it."""
    override = _setting(doc, app, "fullnameOverride")
    if override:
        return str(override)[:63].rstrip("-")
    name = _setting(doc, app, "nameOverride") or app
    if name in release:
        return release[:63].rstrip("-")
    return f"{release}-{name}"[:63].rstrip("-")


def cluster_names(doc: dict, app: str, namespace: str, release: str) -> list[str]:
    """The names the app must accept, as podiumd.allowedHostsWithoutClusterName lists them."""
    base = fullname(doc, app, release)
    services = [base]
    if APPS[app]:
        services.append(f"{base[:57].rstrip('-')}-nginx")
    if app == "objecten":
        compat = doc.get("objecttypenCompatService") or {}
        enabled = compat.get("enabled", (chart_defaults().get("objecttypenCompatService") or {}).get("enabled"))
        if enabled:
            services.append("objecttypen")
    return [f"{s}.{namespace}.svc.cluster.local".lower() for s in services]


def covered(name: str, hosts: list[str]) -> bool:
    """Whether one entry of `hosts` (lowercased, without spaces) covers `name`, as Django and the chart check it."""
    return any(h == "*" or h == name or (h.startswith(".") and (name.endswith(h) or name == h[1:])) for h in hosts)


def missing_names(value: str, names: list[str]) -> list[str]:
    hosts = value.replace(" ", "").lower().split(",")
    return [n for n in names if not covered(n, hosts)]


def _enabled(doc: dict, app: str) -> bool:
    # podiumd.dependencyEnabled: only an explicit false turns an app off.
    return _setting(doc, app, "enabled") is not False


def _edit_line(line: str, col: int, old: str, new: str) -> str:
    """`line` with the scalar `old` that starts at `col` replaced by `new`, keeping its quotes."""
    quote = line[col] if line[col] in "\"'" else ""
    start = col + len(quote)
    if line[start : start + len(old)] != old:
        raise MigrationError(f"cannot find the allowedHosts value on its line: {line.strip()}")
    return line[:start] + new + line[start + len(old) :]


def migrate_text(text: str, args: argparse.Namespace | None = None) -> tuple[str, list[str]]:
    namespace = getattr(args, "namespace", "podiumd")
    release = getattr(args, "release", "podiumd")
    doc = load_safe(text)
    if not isinstance(doc, dict):
        raise MigrationError("not a YAML mapping")
    rt = None
    lines = text.splitlines(keepends=True)
    want = copy.deepcopy(doc)
    notes: list[str] = []
    for app in APPS:
        settings = _app_block(doc, app).get("settings") or {}
        if not isinstance(settings, dict) or "allowedHosts" not in settings or not _enabled(doc, app):
            continue
        value = settings["allowedHosts"]
        path = f"{app}.settings.allowedHosts"
        if not isinstance(value, str) or PLACEHOLDER.search(value):
            notes.append(
                f"CHECK {path} is a placeholder or not a string: add the cluster names by hand; left unchanged"
            )
            continue
        names = cluster_names(doc, app, namespace, release)
        add = missing_names(value, names)
        if not add:
            continue
        rt = rt if rt is not None else load_rt(text)
        line_no, col = rt[app]["settings"].lc.value("allowedHosts")
        sep = ", " if ", " in value else ","
        stripped = value.rstrip(", ")
        new_value = sep.join([stripped, *add]) if stripped else sep.join(add)
        if "\n" in value or (lines[line_no][col] not in "\"'" and lines[line_no][col:].startswith(("|", ">"))):
            raise MigrationError(f"{path} is a block or multi-line scalar: add the cluster names by hand")
        lines[line_no] = _edit_line(lines[line_no], col, value, new_value)
        want[app]["settings"]["allowedHosts"] = new_value
        notes.append(f"{path}: added {', '.join(add)}")
    if rt is None:
        return text, notes
    new = "".join(lines)
    if load_safe(new) != want:
        raise MigrationError("self-check failed: the edited file does not match the intended values; nothing written")
    return new, notes


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--namespace", default="podiumd", help="namespace the release runs in (default: podiumd)")
    parser.add_argument("--release", default="podiumd", help="Helm release name (default: podiumd)")


if __name__ == "__main__":
    sys.exit(run(__doc__, migrate_text, add_arguments=_add_arguments))
