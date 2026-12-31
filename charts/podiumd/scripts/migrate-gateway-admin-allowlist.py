"""Put the Django admin of every PodiumD app and Keycloak's master realm behind the admin IP allowlist in ssl-gateway.yml.

The edge is NGINX Gateway Fabric: the HTTPRoutes in <gemeente>/<env>/ssl-gateway.yml
(ExternalsPodiumD and SSC's hosting repo); the podiumd chart does not render
routes. The environment's IP allowlist is an NGF SnippetsFilter (default name
keycloak-admin-allowlist: `allow <cidr>;` lines and `deny all;`), which a rule
applies through an ExtensionRef.

For every HTTPRoute whose backend is a Django app's Service or its nginx
(<app> or <app>-nginx; Objecten, Objecttypen, Open Archiefbeheer, Open Beheer,
Open Formulieren, Open Inwoner, Open Klant, Open Notificaties, Open VTB, Open
Zaak, Referentielijsten), the script adds a rule for PathPrefix /admin: a copy
of the route's PathPrefix / rule (a rule without matches counts as one), with
an ExtensionRef to the allowlist before its other filters. Open Inwoner's
/mail-editor and /prosemirror and Open Zaak's /view-config, admin tools
outside /admin, get such a rule too. For every HTTPRoute whose backend is
Keycloak's Service (keycloak-service) or its alias keycloak-nginx, the rule is
for PathPrefix /realms/master: the master realm holds only administrators, who log in on
the admin host. The longest matching prefix wins, so only these paths are
restricted; the rest of the host stays open.

Left alone: a path that already has a PathPrefix rule with the reference, a
route whose / rule carries it (the whole host behind the allowlist), and a
route whose / rule redirects or has no backendRefs (no backend answers it).

Refused, to fix by hand (nothing in the file is written):
  - a rule with a match on such a path or below it (PathPrefix or Exact, with
    or without a trailing slash) without the reference;
  - a RegularExpression match, or a route without exactly one / rule (with two,
    remove the duplicate);
  - a file without the SnippetsFilter, or a route in another namespace than
    the SnippetsFilter (an ExtensionRef resolves in the route's namespace).
The script never writes CIDRs: the allowlist belongs to the environment.

The new rules are appended after the route's last rule; the rest of the file
keeps its comments, quoting and layout. Before writing, the script checks that
the edited file parses to exactly the original documents plus the additions;
it refuses to write a file that does not. Running it twice is safe: the second
run changes nothing.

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
from migrate_common import dump_block
from migrate_common import last_line
from migrate_common import load_rt_all
from migrate_common import load_safe_all
from migrate_common import run
from migrate_common import seq_offset
from migrate_common import serves_backend
from ruamel.yaml.comments import CommentedMap

DEFAULT_ALLOWLIST = "keycloak-admin-allowlist"
ADMIN_PATH = "/admin"
ROOT_PATH = "/"
PATH_TYPES = ("PathPrefix", "Exact")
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
# Admin tools outside /admin: Open Inwoner's mail template and CMS image editors, Open Zaak's configuration view.
# Not /cms-plugins: Open Inwoner's Zaken plugin loads a citizen's cases from there on public pages.
EXTRA_PATHS = {
    "openinwoner": ("/mail-editor", "/prosemirror"),
    "openzaak": ("/view-config",),
}
# Not /admin on Keycloak: ZAC calls Keycloak's admin API on the public host (keycloak-BASICS.md).
# The environments' gateway files reach Keycloak's Service through the alias keycloak-nginx.
KEYCLOAK = "keycloak"
KEYCLOAK_BACKENDS = ("keycloak-service", "keycloak-nginx")
GUARDED_PATHS = {
    **{app: (ADMIN_PATH, *EXTRA_PATHS.get(app, ())) for app in DJANGO_APPS},
    KEYCLOAK: ("/realms/master",),
}


def _ref(name: str) -> dict:
    return {"type": "ExtensionRef", "extensionRef": {"group": "gateway.nginx.org", "kind": "SnippetsFilter", "name": name}}


def _has_ref(rule, name: str) -> bool:
    return any(isinstance(f, dict) and f.get("type") == "ExtensionRef"
               and (f.get("extensionRef") or {}).get("name") == name for f in rule.get("filters") or [])


def _path(match) -> tuple[str, str]:
    """(type, value) of a match's path, without a trailing slash; a match without a path is PathPrefix /."""
    path = (match.get("path") if isinstance(match, dict) else None) or {}
    return str(path.get("type", "PathPrefix")), str(path.get("value", ROOT_PATH)).rstrip("/") or ROOT_PATH


def _paths(rule) -> list[tuple[str, str]]:
    """The rule's match paths; Gateway API reads a rule without matches as PathPrefix /."""
    return [_path(match) for match in rule.get("matches") or [{}]]


def _under(value: str, path: str) -> bool:
    return value == path or value.startswith(f"{path}/")


def _app(route) -> str | None:
    """The app a route serves, from its backend: a Django app's <app> or <app>-nginx, or Keycloak."""
    for rule in (route.get("spec") or {}).get("rules") or []:
        for ref in (rule.get("backendRefs") or []) if isinstance(rule, dict) else []:
            name = str(ref.get("name", "")) if isinstance(ref, dict) else ""
            if name in KEYCLOAK_BACKENDS:
                return KEYCLOAK
            if name.removesuffix("-nginx") in DJANGO_APPS:
                return name.removesuffix("-nginx")
    return None


def _namespace(doc) -> str | None:
    return (doc.get("metadata") or {}).get("namespace")


def _check_allowlist(docs: list, route, allowlist: str) -> None:
    """Refuse a route that cannot refer to the allowlist: none in the file, or none in the route's namespace."""
    found = [d for d in docs if isinstance(d, dict) and d.get("kind") == "SnippetsFilter"
             and (d.get("metadata") or {}).get("name") == allowlist]
    if not found:
        raise MigrationError(f"no SnippetsFilter {allowlist} in the file: the environment's allowlist comes first "
                             f"(or name it with --allowlist)")
    namespace = _namespace(route)
    if namespace and all(_namespace(d) not in (None, namespace) for d in found):
        raise MigrationError(f"HTTPRoute {route['metadata']['name']} is in namespace {namespace}, SnippetsFilter "
                             f"{allowlist} is not; an ExtensionRef resolves only in the route's namespace")


def _guarded_rule(root_rule: dict, path_value: str, allowlist: str) -> dict:
    """The / rule for path_value, with the reference first among its filters; a rule name must stay unique."""
    match = next((m for m in root_rule.get("matches") or [] if _path(m) == ("PathPrefix", ROOT_PATH)), {})
    match = {**copy.deepcopy(match), "path": {"type": "PathPrefix", "value": path_value}}
    rest = {k: copy.deepcopy(v) for k, v in root_rule.items() if k not in ("matches", "filters", "name")}
    return {"matches": [match], "filters": [_ref(allowlist), *copy.deepcopy(root_rule.get("filters") or [])], **rest}


def _missing_paths(name: str, rules, app: str, allowlist: str) -> list[str]:
    """The guarded paths without a guarded PathPrefix rule; refuses a rule that answers one unguarded."""
    missing = []
    for path_value in GUARDED_PATHS[app]:
        covered = False
        for rule in rules:
            for kind, value in _paths(rule):
                if not _under(value, path_value):
                    continue
                if not _has_ref(rule, allowlist):
                    raise MigrationError(f"HTTPRoute {name} has a {kind} {value} rule without {allowlist}; "
                                         f"fix it by hand")
                covered = covered or (kind, value) == ("PathPrefix", path_value)
        if not covered:
            missing.append(path_value)
    return missing


def migrate_text(text: str, allowlist: str = DEFAULT_ALLOWLIST) -> tuple[str, list[str]]:
    """Return (new_text, notes). Raises MigrationError."""
    docs = load_rt_all(text)
    want = load_safe_all(text)
    ins = Inserts()
    notes: list[str] = []
    for doc, want_doc in zip(docs, want):
        app = _app(doc) if isinstance(doc, CommentedMap) and doc.get("kind") == "HTTPRoute" else None
        if app is None:
            continue
        name = (doc.get("metadata") or {}).get("name", "?")
        rules = doc["spec"]["rules"]
        other = {kind for rule in rules for kind, _ in _paths(rule)} - set(PATH_TYPES)
        if other:
            raise MigrationError(f"HTTPRoute {name} has a {sorted(other)[0]} match; guard its admin paths by hand")
        root = [i for i, rule in enumerate(rules) if ("PathPrefix", ROOT_PATH) in _paths(rule)]
        missing = _missing_paths(name, rules, app, allowlist)
        if not missing or (root and all(_has_ref(rules[i], allowlist) for i in root)):
            continue
        if len(root) > 1:
            raise MigrationError(f"HTTPRoute {name} has {len(root)} PathPrefix / rules; remove the duplicate, "
                                 f"then run the script again")
        if not root:
            raise MigrationError(f"HTTPRoute {name} has no PathPrefix / rule; add the {missing[0]} rule by hand")
        if not serves_backend(rules[root[0]]):
            notes.append(f"{name}: skipped (the / rule redirects or has no backendRefs)")
            continue
        _check_allowlist(docs, doc, allowlist)
        rules_line, rules_col = doc["spec"].lc.key("rules")
        offset = seq_offset(rules, rules_col, 2)
        added = [_guarded_rule(want_doc["spec"]["rules"][root[0]], path_value, allowlist) for path_value in missing]
        new = dump_block(added, rules.lc.item(0)[1] - 2 - offset, offset).rstrip("\n").split("\n")
        ins.after(last_line(rules, rules_line), new)
        want_doc["spec"]["rules"].extend(copy.deepcopy(added))
        notes.extend(f"{name}: {path_value} rule added" for path_value in missing)
    if not ins.ops:
        return text, notes
    out = "\n".join(ins.apply(text.split("\n")))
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


def main() -> int:
    return run(__doc__, _migrate, file_name="ssl-gateway.yml", add_arguments=_add_arguments)


if __name__ == "__main__":
    sys.exit(main())
