"""charts/podiumd/scripts/migrate-gateway-security-headers.py: headers, SnippetsFilters, Office add-in, namespaces."""

import re

from collections.abc import Callable
from functools import partial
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


@pytest.mark.parametrize(("first", "names"), [("a", "a, b"), ("", "(no namespace), b")], ids=["named", "unnamed"])
def test_refuses_routes_in_more_than_one_namespace(gateway: ModuleType, first: str, names: str):
    text = f"{route('zac', 'zac', first)}---\n{route('kiss', 'kiss', 'b')}"
    with pytest.raises(gateway.MigrationError, match=re.escape(f"more than one namespace ({names})")):
        gateway.migrate_text(text, snippets_confirmed=True)


def test_refuses_without_snippets_evidence(gateway: ModuleType):
    with pytest.raises(gateway.MigrationError, match="--snippets-confirmed"):
        gateway.migrate_text(route("zac", "zac"))


@pytest.mark.parametrize("kind", ["SnippetsFilter", "SnippetsPolicy"])
def test_an_existing_snippets_filter_is_evidence(gateway: ModuleType, kind: str):
    allowlist = f"---\napiVersion: gateway.nginx.org/v1alpha1\nkind: {kind}\nmetadata:\n  name: admin-allowlist\n"
    before = route("zac", "zac") + allowlist
    migrated, _notes = gateway.migrate_text(before)
    assert migrated == gateway.migrate_text(before, snippets_confirmed=True)[0]
    assert gateway.migrate_text(migrated) == (migrated, [])


def test_an_own_filter_with_a_namespace_serves_routes_without_one(gateway: ModuleType):
    migrated = route("zac", "zac", filters=f"      filters:\n{HEADERS}{DEFAULTS_REF}")
    own = filter_doc(gateway, "ingress-basic")
    assert gateway.migrate_text(migrated + own) == (migrated + own, [])


MAP = re.compile(r'map "(?P<expr>[^"]+)" \$(?P<var>\w+) \{\n(?P<body>.*?)\n\s*\}', re.DOTALL)
ENTRY = re.compile(r'\s*(?P<key>"[^"]*"|default) "(?P<value>[^"]*)";')


def defaults(
    gateway: ModuleType, status: int, content_type: str, name: str = "security-header-defaults", **app: str
) -> dict[str, str]:
    """The SnippetsFilter's map variables for one response, the way nginx evaluates a map."""
    upstream = {f"upstream_http_{name}": value for name, value in app.items()}
    upstream |= {"status": str(status), "upstream_http_content_type": content_type}
    http = gateway.FILTER_DOCS[name].format(namespace="").split("context: http\n")[1]
    result: dict[str, str] = {}
    for found in MAP.finditer(http):
        key = re.sub(r"\$(\w+)", partial(variable, upstream), found["expr"])
        entries = [ENTRY.match(line) for line in found["body"].splitlines() if not line.strip().startswith("#")]
        result[found["var"]] = next(
            entry["value"] for entry in entries if entry is not None and is_match(entry["key"], key)
        )
    return result


def variable(upstream: dict[str, str], name: re.Match[str]) -> str:
    return upstream.get(name[1], "")


def is_match(pattern: str, key: str) -> bool:
    if pattern == "default":
        return True
    pattern = pattern.strip('"')
    if pattern.startswith("~*"):
        return re.search(pattern[2:], key, re.IGNORECASE) is not None
    return re.search(pattern[1:], key) is not None if pattern.startswith("~") else pattern == key


@pytest.mark.parametrize("name", ["security-header-defaults", "security-header-office-addin"])
def test_a_304_gets_no_default(gateway: ModuleType, name: str):
    # A 304's headers update the cached 200, and apps send their own policy only on the 200.
    assert set(defaults(gateway, 304, "", name).values()) == {""}


def test_office_addin_may_be_framed_by_office(gateway: ModuleType):
    found = defaults(gateway, 200, "text/html", "security-header-office-addin")
    assert "https://*.officeapps.live.com" in found["podiumd_addin_csp"]
    assert found["podiumd_addin_referrer_policy"] == "strict-origin-when-cross-origin"


def test_html_gets_defaults_without_csp(gateway: ModuleType):
    found = defaults(gateway, 200, "text/html; charset=utf-8")
    assert found["podiumd_referrer_policy"] == "strict-origin-when-cross-origin"
    assert found["podiumd_frame_options"] == "SAMEORIGIN"
    assert not found["podiumd_file_csp"]


@pytest.mark.parametrize("content_type", ["application/javascript", "text/javascript; charset=utf-8"])
def test_scripts_get_no_file_csp(gateway: ModuleType, content_type: str):
    # A worker takes its CSP from its script's response.
    assert not defaults(gateway, 200, content_type)["podiumd_file_csp"]


@pytest.mark.parametrize("status", [200, 206])
def test_files_get_the_file_csp(gateway: ModuleType, status: int):
    assert defaults(gateway, status, "application/pdf")["podiumd_file_csp"].startswith("default-src 'none'")


def test_the_apps_own_pages_may_embed_a_file(gateway: ModuleType):
    # ZAC shows its PDF preview in an <object> on its own page.
    assert defaults(gateway, 200, "application/pdf")["podiumd_file_csp"].endswith("frame-ancestors 'self'")


def test_an_apps_feature_policy_counts_as_its_own(gateway: ModuleType):
    found = defaults(gateway, 200, "text/html", feature_policy="camera 'none'")
    assert not found["podiumd_permissions_policy"]


def test_the_apps_own_csp_wins(gateway: ModuleType):
    found = defaults(gateway, 200, "application/pdf", content_security_policy="default-src 'self'")
    assert not found["podiumd_frame_options"]
    assert not found["podiumd_file_csp"]
