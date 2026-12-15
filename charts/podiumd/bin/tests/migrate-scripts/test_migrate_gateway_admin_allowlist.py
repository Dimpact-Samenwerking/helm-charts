"""charts/podiumd/scripts/migrate-gateway-admin-allowlist.py: /admin rules behind the environment's allowlist."""

from collections.abc import Callable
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


@pytest.fixture(scope="module")
def gateway(script: Callable[[str], ModuleType]) -> ModuleType:
    return script("migrate-gateway-admin-allowlist.py")


def rule(path: str, backend: str, ref: str = "") -> str:
    filters = FILTERS.replace("      filters:\n", f"      filters:\n{ref}", 1)
    return (
        f"    - matches:\n        - path:\n            type: PathPrefix\n            value: {path}\n"
        f"{filters}      backendRefs:\n        - name: {backend}\n          port: 80\n"
    )


def route(name: str, rules: str) -> str:
    return f"apiVersion: gateway.networking.k8s.io/v1\nkind: HTTPRoute\nmetadata:\n  name: {name}\nspec:\n  rules:\n{rules}"


def test_adds_an_admin_rule_once(gateway: ModuleType):
    before = route("hr-objecten", rule("/", "objecten-nginx")) + ALLOWLIST
    after = route("hr-objecten", rule("/", "objecten-nginx") + rule("/admin", "objecten-nginx", REF)) + ALLOWLIST
    assert gateway.migrate_text(before) == (after, ["hr-objecten: /admin rule added"])
    assert gateway.migrate_text(after) == (after, [])


def test_matches_the_apps_own_service_too(gateway: ModuleType):
    before = route("hr-objecten", rule("/", "objecten")) + ALLOWLIST
    assert gateway.migrate_text(before)[1] == ["hr-objecten: /admin rule added"]


def test_guards_the_admin_tools_outside_admin(gateway: ModuleType):
    before = route("hr-openinwoner", rule("/", "openinwoner-nginx")) + ALLOWLIST
    migrated, notes = gateway.migrate_text(before)
    paths = ["/admin", "/mail-editor", "/cms-plugins", "/prosemirror"]
    assert notes == [f"hr-openinwoner: {path} rule added" for path in paths]
    assert gateway.migrate_text(migrated) == (migrated, [])


def test_leaves_other_apps_and_whole_hosts_alone(gateway: ModuleType):
    zac = route("hr-zac", rule("/", "zac-nginx"))
    whole = route("hr-objecten", rule("/", "objecten-nginx", REF))
    text = f"{zac}---\n{whole}{ALLOWLIST}"
    assert gateway.migrate_text(text) == (text, [])


def test_refuses_an_admin_rule_without_the_allowlist(gateway: ModuleType):
    text = route("hr-objecten", rule("/", "objecten-nginx") + rule("/admin", "objecten-nginx")) + ALLOWLIST
    with pytest.raises(gateway.MigrationError, match="without keycloak-admin-allowlist"):
        gateway.migrate_text(text)


def test_refuses_without_the_environments_allowlist(gateway: ModuleType):
    with pytest.raises(gateway.MigrationError, match="no SnippetsFilter keycloak-admin-allowlist"):
        gateway.migrate_text(route("hr-objecten", rule("/", "objecten-nginx")))


def test_uses_the_allowlist_named(gateway: ModuleType):
    before = route("hr-objecten", rule("/", "objecten-nginx")) + ALLOWLIST.replace("keycloak-admin", "admin")
    migrated, notes = gateway.migrate_text(before, allowlist="admin-allowlist")
    assert notes == ["hr-objecten: /admin rule added"]
    assert "name: admin-allowlist\n      backendRefs" not in migrated
    assert migrated.count("name: admin-allowlist") == 2
