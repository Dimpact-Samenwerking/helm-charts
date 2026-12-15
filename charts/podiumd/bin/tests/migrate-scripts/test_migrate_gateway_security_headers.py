"""charts/podiumd/scripts/migrate-gateway-security-headers.py: headers, SnippetsFilters, Office add-in, namespaces."""

from collections.abc import Callable
from types import ModuleType

import pytest

HEADERS = """\
        - type: ResponseHeaderModifier
          responseHeaderModifier:
            set:
              - name: Strict-Transport-Security
                value: max-age=31536000
              - name: X-Content-Type-Options
                value: nosniff
"""
REF = """\
        - type: ExtensionRef
          extensionRef:
            group: gateway.nginx.org
            kind: SnippetsFilter
            name: {name}
"""
DEFAULTS_REF = REF.format(name="security-header-defaults")
ADDIN_REF = REF.format(name="security-header-office-addin")


@pytest.fixture(scope="module")
def gateway(script: Callable[[str], ModuleType]) -> ModuleType:
    return script("migrate-gateway-security-headers.py")


def route(name: str, backend: str, namespace: str | None = None, filters: str = "") -> str:
    meta = f"  namespace: {namespace}\n" if namespace else ""
    return (
        f"apiVersion: gateway.networking.k8s.io/v1\nkind: HTTPRoute\nmetadata:\n  name: {name}\n{meta}spec:\n"
        f"  rules:\n    - backendRefs:\n        - name: {backend}\n          port: 80\n{filters}"
    )


def filter_doc(gateway: ModuleType, namespace: str | None, name: str = "security-header-defaults") -> str:
    text: str = gateway.FILTER_DOCS[name].format(namespace=f"  namespace: {namespace}\n" if namespace else "")
    return f"---\n{text}"


def test_adds_headers_reference_and_filter_once(gateway: ModuleType):
    before = route("zac", "zac", "ingress-basic")
    after = route("zac", "zac", "ingress-basic", f"      filters:\n{HEADERS}{DEFAULTS_REF}")
    expected = after + filter_doc(gateway, "ingress-basic")
    notes = ["zac: headers added, security-header-defaults added", "SnippetsFilter security-header-defaults: added"]
    assert gateway.migrate_text(before, snippets_confirmed=True) == (expected, notes)
    assert gateway.migrate_text(expected, snippets_confirmed=True) == (expected, [])


def test_completes_a_route_that_has_the_headers(gateway: ModuleType):
    before = route("zac", "zac", filters=f"      filters:\n{HEADERS}")
    expected = route("zac", "zac", filters=f"      filters:\n{HEADERS}{DEFAULTS_REF}") + filter_doc(gateway, None)
    notes = ["zac: security-header-defaults added", "SnippetsFilter security-header-defaults: added"]
    assert gateway.migrate_text(before, snippets_confirmed=True) == (expected, notes)


def test_office_addin_gets_its_own_filter(gateway: ModuleType):
    text = f"{route('zac', 'zac')}---\n{route('office-addin', 'zgw-office-addin-frontend')}"
    zac = route("zac", "zac", filters=f"      filters:\n{HEADERS}{DEFAULTS_REF}")
    addin = route("office-addin", "zgw-office-addin-frontend", filters=f"      filters:\n{HEADERS}{ADDIN_REF}")
    filters = filter_doc(gateway, None) + filter_doc(gateway, None, "security-header-office-addin")
    expected = f"{zac}---\n{addin}{filters}"
    notes = [
        "zac: headers added, security-header-defaults added",
        "office-addin: headers added, security-header-office-addin added",
        "SnippetsFilter security-header-defaults: added",
        "SnippetsFilter security-header-office-addin: added",
    ]
    assert gateway.migrate_text(text, snippets_confirmed=True) == (expected, notes)
    assert gateway.migrate_text(expected) == (expected, [])


def test_keeps_an_own_filter_and_warns_when_it_differs(gateway: ModuleType):
    migrated = route("zac", "zac", filters=f"      filters:\n{HEADERS}{DEFAULTS_REF}")
    own = filter_doc(gateway, None).replace("SAMEORIGIN", "DENY")
    warning = f"{gateway.WARNING}SnippetsFilter security-header-defaults differs from the script's; kept"
    assert gateway.migrate_text(migrated + own) == (migrated + own, [warning])


def test_refuses_routes_in_more_than_one_namespace(gateway: ModuleType):
    text = f"{route('zac', 'zac', 'a')}---\n{route('kiss', 'kiss', 'b')}"
    with pytest.raises(gateway.MigrationError, match="more than one namespace"):
        gateway.migrate_text(text, snippets_confirmed=True)


def test_refuses_without_snippets_evidence(gateway: ModuleType):
    with pytest.raises(gateway.MigrationError, match="--snippets-confirmed"):
        gateway.migrate_text(route("zac", "zac"))


def test_an_existing_snippets_filter_is_evidence(gateway: ModuleType):
    allowlist = (
        "---\napiVersion: gateway.nginx.org/v1alpha1\nkind: SnippetsFilter\nmetadata:\n  name: admin-allowlist\n"
    )
    before = route("zac", "zac") + allowlist
    migrated, _notes = gateway.migrate_text(before)
    assert migrated == gateway.migrate_text(before, snippets_confirmed=True)[0]
    assert gateway.migrate_text(migrated) == (migrated, [])
