"""charts/podiumd/scripts/migrate-gateway-admin-allowlist.py: admin and master realm rules behind the allowlist."""

from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

ALLOWLIST = """\
---
apiVersion: gateway.nginx.org/v1alpha1
kind: SnippetsFilter
metadata:
  name: keycloak-admin-allowlist
spec:
  snippets:
    - context: http.server.location
      value: |
        allow 192.0.2.0/24;
        deny all;
"""
REF = """\
        - type: ExtensionRef
          extensionRef:
            group: gateway.nginx.org
            kind: SnippetsFilter
            name: keycloak-admin-allowlist
"""
FILTERS = """\
      filters:
        # The app sees its public host.
        - type: URLRewrite
          urlRewrite:
            hostname: objecten.example.nl
"""
ROOT_RULE = "    - matches:\n        - path:\n            type: PathPrefix\n            value: /\n"
REDIRECT = """\
      filters:
        - type: RequestRedirect
          requestRedirect:
            path:
              type: ReplaceFullPath
              replaceFullPath: /admin/
"""
BACKEND = "      backendRefs:\n        - name: {backend}\n          port: 80\n"


@pytest.fixture(scope="module")
def gateway(script: Callable[[str], ModuleType]) -> ModuleType:
    return script("migrate-gateway-admin-allowlist.py")


def match(path: str, kind: str = "PathPrefix") -> str:
    return f"        - path:\n            type: {kind}\n            value: {path}\n"


def rule(path: str, backend: str, ref: str = "", matches: str = "") -> str:
    filters = FILTERS.replace("      filters:\n", f"      filters:\n{ref}", 1)
    return f"    - matches:\n{matches or match(path)}{filters}{BACKEND.format(backend=backend)}"


def added(path: str, backend: str) -> str:
    """The rule the script writes: the / rule's data, without its comments."""
    return rule(path, backend, REF).replace("        # The app sees its public host.\n", "")


def route(name: str, rules: str, namespace: str = "") -> str:
    ns = f"  namespace: {namespace}\n" if namespace else ""
    return f"apiVersion: gateway.networking.k8s.io/v1\nkind: HTTPRoute\nmetadata:\n  name: {name}\n{ns}spec:\n  rules:\n{rules}"


def test_adds_an_admin_rule_once(gateway: ModuleType):
    before = route("hr-objecten", rule("/", "objecten-nginx")) + ALLOWLIST
    after = route("hr-objecten", rule("/", "objecten-nginx") + added("/admin", "objecten-nginx")) + ALLOWLIST
    assert gateway.migrate_text(before) == (after, ["hr-objecten: /admin rule added"])
    assert gateway.migrate_text(after) == (after, [])


def test_matches_the_apps_own_service_too(gateway: ModuleType):
    before = route("hr-objecten", rule("/", "objecten")) + ALLOWLIST
    assert gateway.migrate_text(before)[1] == ["hr-objecten: /admin rule added"]


def test_guards_the_admin_tools_outside_admin(gateway: ModuleType):
    before = route("hr-openinwoner", rule("/", "openinwoner-nginx")) + ALLOWLIST
    migrated, notes = gateway.migrate_text(before)
    paths = ["/admin", "/mail-editor", "/prosemirror"]
    assert notes == [f"hr-openinwoner: {path} rule added" for path in paths]
    assert gateway.migrate_text(migrated) == (migrated, [])


@pytest.mark.parametrize("backend", ["keycloak-service", "keycloak-nginx"])
def test_guards_keycloaks_master_realm_on_the_realm_host_only(gateway: ModuleType, backend: str):
    realm = route("hr-keycloak-nginx", rule("/", backend))
    admin_host = route("hr-keycloak-admin-nginx", rule("/", backend, REF))
    before = f"{realm}---\n{admin_host}{ALLOWLIST}"
    guarded = route("hr-keycloak-nginx", rule("/", backend) + added("/realms/master", backend))
    after = f"{guarded}---\n{admin_host}{ALLOWLIST}"
    assert gateway.migrate_text(before) == (after, ["hr-keycloak-nginx: /realms/master rule added"])
    assert gateway.migrate_text(after) == (after, [])


def test_refuses_an_open_master_realm_rule(gateway: ModuleType):
    open_rule = rule("", "keycloak-service", matches=match("/realms/master/protocol", "PathPrefix"))
    text = route("hr-keycloak-nginx", rule("/", "keycloak-service") + open_rule) + ALLOWLIST
    with pytest.raises(gateway.MigrationError, match="without keycloak-admin-allowlist"):
        gateway.migrate_text(text)


def test_guards_every_route_of_the_file(gateway: ModuleType):
    text = f"{route('hr-objecten', rule('/', 'objecten-nginx'))}---\n{route('hr-openklant', rule('/', 'openklant'))}"
    assert gateway.migrate_text(text + ALLOWLIST)[1] == [
        "hr-objecten: /admin rule added",
        "hr-openklant: /admin rule added",
    ]


def test_leaves_other_apps_and_whole_hosts_alone(gateway: ModuleType):
    zac = route("hr-zac", rule("/", "zac-nginx"))
    whole = route("hr-objecten", rule("/", "objecten-nginx", REF))
    text = f"{zac}---\n{whole}{ALLOWLIST}"
    assert gateway.migrate_text(text) == (text, [])


@pytest.mark.parametrize(
    "bare",
    [f"{ROOT_RULE}{REDIRECT}", ROOT_RULE],
    ids=["redirect", "no-backend"],
)
def test_skips_a_root_rule_without_a_backend(gateway: ModuleType, bare: str):
    text = route("hr-objecten", bare + rule("/api", "objecten-nginx")) + ALLOWLIST
    assert gateway.migrate_text(text) == (text, ["hr-objecten: skipped (the / rule redirects or has no backendRefs)"])


def test_copies_a_rule_without_matches_or_filters(gateway: ModuleType):
    before = (
        route("hr-objecten", "    - backendRefs:\n        - name: objecten-nginx\n          port: 80\n") + ALLOWLIST
    )
    migrated, notes = gateway.migrate_text(before)
    assert notes == ["hr-objecten: /admin rule added"]
    new = f"    - matches:\n{match('/admin')}      filters:\n{REF}{BACKEND.format(backend='objecten-nginx')}"
    assert migrated == before.replace(ALLOWLIST, new + ALLOWLIST)


def test_leaves_out_the_root_rules_name(gateway: ModuleType):
    named = f"{rule('/', 'objecten-nginx')}      name: main\n"
    before = route("hr-objecten", named) + ALLOWLIST
    migrated, notes = gateway.migrate_text(before)
    assert notes == ["hr-objecten: /admin rule added"]
    assert migrated.count("name: main") == 1


def test_copies_a_quoted_root_path(gateway: ModuleType):
    before = route("hr-objecten", rule("'/'", "objecten-nginx")) + ALLOWLIST
    assert gateway.migrate_text(before)[1] == ["hr-objecten: /admin rule added"]


@pytest.mark.parametrize(
    "matches",
    [
        match("/admin"),
        match("/admin/"),
        match("/admin/login", "Exact"),
        match("/api") + match("/admin"),
    ],
    ids=["prefix", "trailing-slash", "exact-below", "several-matches"],
)
@pytest.mark.parametrize("root_ref", ["", REF], ids=["open-root", "guarded-root"])
def test_refuses_an_admin_rule_without_the_allowlist(gateway: ModuleType, matches: str, root_ref: str):
    rules = rule("/", "objecten-nginx", root_ref) + rule("", "objecten-nginx", matches=matches)
    text = route("hr-objecten", rules) + ALLOWLIST
    with pytest.raises(gateway.MigrationError, match="without keycloak-admin-allowlist"):
        gateway.migrate_text(text)


def test_a_guarded_trailing_slash_rule_covers_admin(gateway: ModuleType):
    text = route("hr-objecten", rule("/", "objecten-nginx") + rule("/admin/", "objecten-nginx", REF)) + ALLOWLIST
    assert gateway.migrate_text(text) == (text, [])


@pytest.mark.parametrize(
    ("rules", "error"),
    [
        (rule("", "objecten-nginx", matches=match("/a.*", "RegularExpression")), "RegularExpression match"),
        (rule("/", "objecten-nginx") * 2, "2 PathPrefix / rules; remove the duplicate"),
        (rule("/", "objecten-nginx", REF) + rule("/", "objecten-nginx"), "2 PathPrefix / rules; remove the duplicate"),
        (rule("/api", "objecten-nginx"), "no PathPrefix / rule"),
    ],
    ids=["regex", "two-roots", "guarded-and-open-root", "no-root"],
)
def test_refuses_a_route_it_cannot_read(gateway: ModuleType, rules: str, error: str):
    with pytest.raises(gateway.MigrationError, match=error):
        gateway.migrate_text(route("hr-objecten", rules) + ALLOWLIST)


def test_refuses_without_the_environments_allowlist(gateway: ModuleType):
    with pytest.raises(gateway.MigrationError, match="no SnippetsFilter keycloak-admin-allowlist"):
        gateway.migrate_text(route("hr-objecten", rule("/", "objecten-nginx")))


def test_refuses_a_route_in_another_namespace(gateway: ModuleType):
    allowlist = ALLOWLIST.replace(
        "  name: keycloak-admin-allowlist\n", "  name: keycloak-admin-allowlist\n  namespace: a\n"
    )
    with pytest.raises(gateway.MigrationError, match="is in namespace b"):
        gateway.migrate_text(route("hr-objecten", rule("/", "objecten-nginx"), namespace="b") + allowlist)
    same = route("hr-objecten", rule("/", "objecten-nginx"), namespace="a") + allowlist
    assert gateway.migrate_text(same)[1] == ["hr-objecten: /admin rule added"]


def test_uses_the_allowlist_named(gateway: ModuleType):
    before = route("hr-objecten", rule("/", "objecten-nginx")) + ALLOWLIST.replace("keycloak-admin", "admin")
    migrated, notes = gateway.migrate_text(before, allowlist="admin-allowlist")
    assert notes == ["hr-objecten: /admin rule added"]
    assert migrated.count("name: admin-allowlist") == 2


def test_check_exits_1_until_migrated(gateway: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    path = tmp_path / "ssl-gateway.yml"
    path.write_text(route("hr-objecten", rule("/", "objecten-nginx")) + ALLOWLIST, encoding="utf-8")
    for argv, code in ((["--check"], 1), ([], 0), (["--check"], 0)):
        monkeypatch.setattr("sys.argv", ["migrate-gateway-admin-allowlist.py", *argv, str(path)])
        assert gateway.main() == code
