"""Put the Django admin of every PodiumD app behind the admin IP allowlist in an environment's ssl-gateway.yml.

The edge is NGINX Gateway Fabric: the HTTPRoutes in <gemeente>/<env>/ssl-gateway.yml
(ExternalsPodiumD and SSC's hosting repo); the podiumd chart does not render
routes. The environment's IP allowlist is an NGF SnippetsFilter (default name
keycloak-admin-allowlist: `allow <cidr>;` lines and `deny all;`), which a rule
applies through an ExtensionRef.

For every HTTPRoute whose backend is a Django app's Service or its nginx
(<app> or <app>-nginx; Objecten, Objecttypen, Open Archiefbeheer, Open Beheer,
Open Formulieren, Open Inwoner, Open Klant, Open Notificaties, Open VTB, Open
Zaak, Referentielijsten), the script adds a rule for PathPrefix /admin: a copy
of the route's PathPrefix / rule, with an ExtensionRef to the allowlist before
its other filters. Open Inwoner's /mail-editor, /cms-plugins and /prosemirror
and Open Zaak's /view-config, admin tools outside /admin, get such a rule too.
The longest matching prefix wins, so only these paths are restricted; the rest
of the host stays open. A path that already has its rule with the reference,
or a route whose / rule already carries it (the whole host behind the
allowlist), is left alone. Such a rule without the reference is refused: fix
it by hand.

The allowlist itself belongs to the environment: a file without the
SnippetsFilter is refused, and the script never writes CIDRs.

The file is edited line by line: the new rule is the / rule's own lines with
the path and the reference changed, appended after the route's last rule, so
comments, quoting and the file's layout stay as they are. Before writing, the
script checks that the edited file parses to exactly the original documents
plus the additions; it refuses to write a file that does not. Running it twice
is safe: the second run changes nothing.

Usage:
  pip install ruamel.yaml
  python3 migrate-gateway-admin-allowlist.py --dry-run --gemeenten-dir <repo>/applications/gemeenten
  python3 migrate-gateway-admin-allowlist.py --gemeenten-dir <repo>/applications/gemeenten
  python3 migrate-gateway-admin-allowlist.py --check --gemeenten-dir <repo>/applications/gemeenten
  python3 migrate-gateway-admin-allowlist.py --allowlist <name> path/to/ssl-gateway.yml
"""

from __future__ import annotations

import argparse
import copy
import sys

from migrate_common import Inserts
from migrate_common import MigrationError
from migrate_common import last_line
from migrate_common import load_rt_all
from migrate_common import load_safe_all
from migrate_common import run
from ruamel.yaml.comments import CommentedMap

DEFAULT_ALLOWLIST = "keycloak-admin-allowlist"
ADMIN_PATH = "/admin"
# The Django apps' Services: a route points at the app's nginx where the chart runs one, else at the app itself.
DJANGO_APPS = (
    "objecten",
    "objecttypen",
    "openarchiefbeheer",
    "openbeheer",
    "openformulieren",
    "openinwoner",
    "openklant",
    "opennotificaties",
    "openvtb",
    "openzaak",
    "referentielijsten",
)
# Admin tools outside /admin: Open Inwoner's CMS and mail template editors, Open Zaak's configuration view.
EXTRA_PATHS = {
    "openinwoner": ("/mail-editor", "/cms-plugins", "/prosemirror"),
    "openzaak": ("/view-config",),
}


def _ref(name: str) -> dict:
    return {"type": "ExtensionRef", "extensionRef": {"group": "gateway.nginx.org", "kind": "SnippetsFilter", "name": name}}


def _has_ref(rule, name: str) -> bool:
    return any(isinstance(f, dict) and f.get("type") == "ExtensionRef"
               and (f.get("extensionRef") or {}).get("name") == name for f in rule.get("filters") or [])


def _prefix(rule) -> str | None:
    """The rule's path when it has exactly one match, a PathPrefix; else None."""
    matches = rule.get("matches") or []
    if len(matches) != 1 or not isinstance(matches[0], dict):
        return None
    path = matches[0].get("path") or {}
    return path.get("value") if path.get("type") == "PathPrefix" else None


def _app(route) -> str | None:
    """The Django app a route serves, from its backend: <app> or <app>-nginx."""
    for rule in (route.get("spec") or {}).get("rules") or []:
        for ref in (rule.get("backendRefs") or []) if isinstance(rule, dict) else []:
            name = str(ref.get("name", "")) if isinstance(ref, dict) else ""
            if name.removesuffix("-nginx") in DJANGO_APPS:
                return name.removesuffix("-nginx")
    return None


def _guarded_rule_lines(lines: list[str], rule: CommentedMap, start: int, path_value: str,
                        allowlist: str) -> list[str]:
    """The / rule's own lines, with the path path_value and the reference first among its filters."""
    end = last_line(rule, start)
    out = lines[start:end + 1]
    path = rule["matches"][0]["path"]
    value_line, value_col = path.lc.value("value")
    old = out[value_line - start]
    if old[value_col:].split("#")[0].strip().strip("\"'") != "/":
        raise MigrationError(f"the / path is not a plain scalar on its own line; add the {path_value} rule by hand")
    out[value_line - start] = old[:value_col] + path_value
    filters = rule.get("filters")
    if not filters or filters.fa.flow_style():
        raise MigrationError(f"the / rule has no block list of filters; add the {path_value} rule by hand")
    dash_col = lines[filters.lc.item(0)[0]].index("-")
    ref = [" " * dash_col + "- type: ExtensionRef", " " * (dash_col + 2) + "extensionRef:",
           *(" " * (dash_col + 4) + f"{k}: {v}" for k, v in _ref(allowlist)["extensionRef"].items())]
    # Right after `filters:`, so a comment above the first filter stays with it.
    at = rule.lc.key("filters")[0] + 1 - start
    return [*out[:at], *ref, *out[at:]]


def migrate_text(text: str, allowlist: str = DEFAULT_ALLOWLIST) -> tuple[str, list[str]]:
    """Return (new_text, notes). Raises MigrationError."""
    docs = load_rt_all(text)
    want = load_safe_all(text)
    lines = text.split("\n")
    ins = Inserts()
    notes: list[str] = []
    for doc, want_doc in zip(docs, want):
        app = _app(doc) if isinstance(doc, CommentedMap) and doc.get("kind") == "HTTPRoute" else None
        if app is None:
            continue
        name = (doc.get("metadata") or {}).get("name", "?")
        rules = doc["spec"]["rules"]
        root = [i for i, r in enumerate(rules) if _prefix(r) == "/"]
        if root and _has_ref(rules[root[0]], allowlist):
            continue
        for path_value in (ADMIN_PATH, *EXTRA_PATHS.get(app, ())):
            guarded = [r for r in rules if _prefix(r) == path_value]
            if any(not _has_ref(r, allowlist) for r in guarded):
                raise MigrationError(f"HTTPRoute {name} has a {path_value} rule without {allowlist}; fix it by hand")
            if guarded:
                continue
            if len(root) != 1:
                raise MigrationError(f"HTTPRoute {name} has no single PathPrefix / rule; add the {path_value} rule "
                                     f"by hand")
            if not any(isinstance(d, dict) and d.get("kind") == "SnippetsFilter"
                       and (d.get("metadata") or {}).get("name") == allowlist for d in docs):
                raise MigrationError(f"no SnippetsFilter {allowlist} in the file: the environment's allowlist comes "
                                     f"first (or name it with --allowlist)")
            index = root[0]
            start, _ = rules.lc.item(index)
            try:
                new = _guarded_rule_lines(lines, rules[index], start, path_value, allowlist)
            except MigrationError as e:
                raise MigrationError(f"HTTPRoute {name}: {e}") from None
            ins.after(last_line(rules, doc["spec"].lc.key("rules")[0]), new)
            added = copy.deepcopy(want_doc["spec"]["rules"][index])
            added["matches"][0]["path"]["value"] = path_value
            added["filters"].insert(0, _ref(allowlist))
            want_doc["spec"]["rules"].append(added)
            notes.append(f"{name}: {path_value} rule added")
    if not ins.ops:
        return text, notes
    out = "\n".join(ins.apply(lines))
    if load_safe_all(out) != want:
        raise MigrationError("self-check failed: the edited file does not match the intended routes; nothing written")
    return out, notes


def _add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--allowlist",
        default=DEFAULT_ALLOWLIST,
        help=f"name of the environment's allowlist SnippetsFilter (default {DEFAULT_ALLOWLIST})",
    )


def _migrate(text: str, args: argparse.Namespace) -> tuple[str, list[str]]:
    return migrate_text(text, args.allowlist)


if __name__ == "__main__":
    sys.exit(run(__doc__, _migrate, file_name="ssl-gateway.yml", add_arguments=_add_arguments))
