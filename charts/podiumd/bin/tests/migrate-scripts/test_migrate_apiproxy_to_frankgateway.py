"""charts/podiumd/scripts/migrate-apiproxy-to-frankgateway.py: apiproxy replaced by the Frank!Gateway outway, phase by phase."""

import argparse

from pathlib import Path
from types import ModuleType

import pytest

GATEWAY = "http://frankgateway-outway.podiumd.svc.cluster.local:9080"

BASE = """\
global:
  settings:
    databaseHost: "psql-accp-gem.postgres.database.azure.com"
apiproxy:
  enabled: true
  nginxCertsSecret: api-proxy-certs
  image:
    repository: "acr.example.io/nginxinc/nginx-unprivileged"
  nodeSelector:
    kubernetes.azure.com/mode: user
  locations:
    bag:
      targetUrl: "https://api.bag.example.nl/lvbag/v2"
      hostHeader: api.bag.example.nl
      apikey: "REP_API_BAG_KEY_REP"
      urlRewrite:
        enabled: true
    brp:
      targetUrl: "https://brp.example.nl/gateway/"
    kvkSearch:
      targetUrl: "https://api.kvk.example.nl/test/api/v2/zoeken"
      apikey: "REP_API_KVK_KEY_REP"
keycloak:
  config:
    realmFrontendUrl: "https://acc-keycloak.gemeente.nl"
kiss:
  settings:
    haalCentraal:
      baseUrl: "http://api-proxy.podiumd.svc.cluster.local"  # the BFF appends /brp/personen
      customHeaders:
        x-request-afnemerscode: "123456"
        x-request-application: "gem-acc-kiss-podiumd-contact"
zac:
  brpApi:
    url: "http://api-proxy.podiumd.svc.cluster.local/brp"
openformulieren:
  configuration:
    data: |
      zgw_consumers:
        services:
          - identifier: brp-api
            api_root: http://api-proxy.podiumd.svc.cluster.local/haalcentraal/api/brp/
          - identifier: pdok
            api_root: https://api.pdok.nl/bzk/locatieserver/search/
          - identifier: vng-selectielijst
            api_root: https://selectielijst.openzaak.nl/api/v1/
"""
# OpenBao is up, as after --phase 0 and its deploy.
ENV = f"{BASE}openbao:\n  enabled: true\n"

CHART = """\
frankgateway:
  image:
    repository: ghcr.io/wearefrank/frank-gateway
    tag: "1.2.1@sha256:0000"
  etcd:
    image:
      repository: quay.io/coreos/etcd
      tag: v3.6.15
  seed:
    job:
      image:
        repository: docker.io/curlimages/curl
        tag: "8.0.0"
openbao:
  enabled: false
  configuration:
    keycloak:
      url: https://keycloak.example.nl
      realm: podiumd
    job:
      image:
        repository: quay.io/openbao/openbao
  database:
    name: openbao
    username: openbao-admin
    schemaJob:
      image:
        repository: library/postgres
        tag: "16.16-alpine@sha256:0000"
  server:
    image:
      registry: quay.io
      repository: openbao/openbao
      tag: "2.7.3@sha256:0000"
"""


def phase_args(
    tmp_path: Path,
    phase: int,
    forms_application: str | None = None,
    openbao_url: str | None = None,
    services: tuple[str, ...] = (),
) -> argparse.Namespace:
    """The command line of one phase, with CHART as the chart defaults and the switches of `services`."""
    chart = tmp_path / "values.yaml"
    chart.write_text(CHART, encoding="utf-8")
    return argparse.Namespace(
        phase=phase,
        chart_values=str(chart),
        forms_application=forms_application,
        oip_application=None,
        brp_key="REP_API_BRP_KEY_REP",
        openbao_url=openbao_url,
        brp="brp" in services,
        kvk="kvk" in services,
        bag="bag" in services,
        pdok="pdok" in services,
    )


def run_phases(apiproxy: ModuleType, tmp_path: Path, *phases: int, text: str = ENV) -> str:
    for phase in phases:
        text, _ = apiproxy.migrate_text(text, phase_args(tmp_path, phase))
    return text


def test_phase1_appends_the_outway_and_keeps_the_file(apiproxy: ModuleType, tmp_path: Path):
    new, notes = apiproxy.migrate_text(ENV, phase_args(tmp_path, 1))

    assert new.startswith(ENV)
    assert "#" not in new.removeprefix(ENV)
    block = apiproxy.load_safe(new)["frankgateway"]
    outway = block["instances"]["outway"]
    assert sorted(outway["routes"]) == ["forms-brp", "forms-pdok", "kiss-brp", "zac-brp"]
    assert block["instances"]["inway"] == {"enabled": False}
    assert outway["clientCertificates"] == {"apiproxy": {"openbaoPath": "frankgateway/client-certs/apiproxy"}}
    assert "upstreamTls" not in outway
    assert (
        "CHECK the CA of api.bag.example.nl, api.kvk.example.nl, api.pdok.nl, brp.example.nl: a private one goes in "
        "global.trustedCAs, e.g. bundled: [staat-der-nederlanden-private-root-ca-g1] for PKIoverheid Private Services; "
        "else its routes answer 502"
    ) in notes
    assert block["image"] == {"repository": "acr.example.io/wearefrank/frank-gateway"}
    assert block["seed"]["job"]["nodeSelector"] == {"kubernetes.azure.com/mode": "user"}
    assert "CHECK image acr.example.io/wearefrank/frank-gateway:1.2.1 must be mirrored before this deploy" in notes
    assert any(n.startswith("openformulieren vng-selectielijst not routed") for n in notes)


def test_phase0_adds_openbao_and_an_outway_without_routes(apiproxy: ModuleType, tmp_path: Path):
    new, notes = apiproxy.migrate_text(BASE, phase_args(tmp_path, 0))

    assert new.startswith(BASE)
    assert "#" not in new.removeprefix(BASE)
    node_selector = {"kubernetes.azure.com/mode": "user"}
    doc = apiproxy.load_safe(new)
    assert doc["openbao"] == {
        "enabled": True,
        "configuration": {
            "oidcUrl": "https://acc-openbao-admin.gemeente.nl",
            "keycloak": {"url": "https://acc-keycloak.gemeente.nl", "realm": "podiumd"},
            "job": {"image": {"repository": "acr.example.io/openbao/openbao"}, "nodeSelector": node_selector},
        },
        "database": {
            "host": "psql-accp-gem.postgres.database.azure.com",
            "password": "REP_OPENBAO_DB_PASSWORD_REP",
            "schemaJob": {"image": {"repository": "acr.example.io/library/postgres"}, "nodeSelector": node_selector},
        },
        "seal": {"static": {"key": "REP_OPENBAO_SEAL_KEY_REP"}},
        "server": {
            "image": {"registry": "acr.example.io", "repository": "openbao/openbao"},
            "nodeSelector": node_selector,
        },
    }
    assert doc["frankgateway"]["instances"] == {
        "inway": {"enabled": False},
        "internal": {"enabled": False},
        "outway": {"enabled": True},
    }
    assert '    password: "REP_OPENBAO_DB_PASSWORD_REP"\n' in new
    assert (
        "CHECK database openbao with login role openbao-admin on psql-accp-gem.postgres.database.azure.com; "
        "its password in REP_OPENBAO_DB_PASSWORD_REP"
    ) in notes
    assert "CHECK image acr.example.io/openbao/openbao:2.7.3 must be mirrored before this deploy" in notes
    assert notes[-1].startswith("OPENBAO <mount>/frankgateway field ")


def test_phase1_replaces_the_outway_of_phase0(apiproxy: ModuleType, tmp_path: Path):
    phase0 = run_phases(apiproxy, tmp_path, 0, text=BASE)

    new, _ = apiproxy.migrate_text(phase0, phase_args(tmp_path, 1))

    before = phase0[: phase0.index("frankgateway:")]
    assert new.startswith(before)
    doc = apiproxy.load_safe(new)
    assert doc["openbao"] == apiproxy.load_safe(phase0)["openbao"]
    assert sorted(doc["frankgateway"]["instances"]["outway"]["routes"]) == [
        "forms-brp",
        "forms-pdok",
        "kiss-brp",
        "zac-brp",
    ]


def test_phase1_needs_openbao(apiproxy: ModuleType, tmp_path: Path):
    with pytest.raises(apiproxy.MigrationError, match="run --phase 0"):
        apiproxy.migrate_text(BASE, phase_args(tmp_path, 1))


def test_an_outway_changed_after_phase0_is_refused(apiproxy: ModuleType, tmp_path: Path):
    phase0 = run_phases(apiproxy, tmp_path, 0, text=BASE)

    with pytest.raises(apiproxy.MigrationError, match="differs from what --phase 0 writes"):
        apiproxy.migrate_text(f"{phase0}  metrics:\n    enabled: true\n", phase_args(tmp_path, 1))


def test_an_openbao_url_option_wins(apiproxy: ModuleType, tmp_path: Path):
    new, _ = apiproxy.migrate_text(BASE, phase_args(tmp_path, 0, openbao_url="https://bao.gemeente.nl"))

    assert apiproxy.load_safe(new)["openbao"]["configuration"]["oidcUrl"] == "https://bao.gemeente.nl"


def test_a_keycloak_host_without_keycloak_needs_the_openbao_url(apiproxy: ModuleType, tmp_path: Path):
    text = BASE.replace("acc-keycloak.gemeente.nl", "login.gemeente.nl")

    with pytest.raises(apiproxy.MigrationError, match="pass --openbao-url"):
        apiproxy.migrate_text(text, phase_args(tmp_path, 0))


def test_phase0_keeps_an_enabled_openbao(apiproxy: ModuleType, tmp_path: Path):
    new, _ = apiproxy.migrate_text(ENV, phase_args(tmp_path, 0))

    assert apiproxy.load_safe(new)["openbao"] == {"enabled": True}
    assert "routes" not in apiproxy.load_safe(new)["frankgateway"]["instances"]["outway"]


def test_an_openbao_block_that_is_off_is_refused(apiproxy: ModuleType, tmp_path: Path):
    text = f"{BASE}openbao:\n  enabled: false\n"

    with pytest.raises(apiproxy.MigrationError, match="openbao is in this file but not enabled"):
        apiproxy.migrate_text(text, phase_args(tmp_path, 0))


def test_only_the_chosen_services_are_routed(apiproxy: ModuleType, tmp_path: Path):
    new, notes = apiproxy.migrate_text(ENV, phase_args(tmp_path, 1, services=("brp",)))

    outway = apiproxy.load_safe(new)["frankgateway"]["instances"]["outway"]
    assert sorted(outway["routes"]) == ["forms-brp", "kiss-brp", "zac-brp"]
    assert [n.split(" <- ")[0] for n in notes if n.startswith("OPENBAO")] == [
        "OPENBAO <mount>/frankgateway/client-certs/apiproxy cert=<client.crt + chain> key=<client.key>",
        "OPENBAO <mount>/frankgateway field brp_api_key",
    ]


def test_phase0_names_the_keys_of_the_chosen_services(apiproxy: ModuleType, tmp_path: Path):
    _, notes = apiproxy.migrate_text(BASE, phase_args(tmp_path, 0, services=("bag",)))

    assert [n.split(" <- ")[0] for n in notes if n.startswith("OPENBAO")] == [
        "OPENBAO <mount>/frankgateway/client-certs/apiproxy cert=<client.crt + chain> key=<client.key>",
        "OPENBAO <mount>/frankgateway field bag_api_key",
    ]


def test_a_service_without_the_client_certificate_gets_none(apiproxy: ModuleType, tmp_path: Path):
    new, notes = apiproxy.migrate_text(ENV, phase_args(tmp_path, 1, services=("pdok",)))

    outway = apiproxy.load_safe(new)["frankgateway"]["instances"]["outway"]
    assert sorted(outway["routes"]) == ["forms-pdok"]
    assert "clientCertificates" not in outway
    assert "upstreamTls" not in outway
    assert all(not n.startswith("OPENBAO") for n in notes)


def test_a_chosen_service_the_file_lacks_is_reported(apiproxy: ModuleType, tmp_path: Path):
    text = ENV.replace(
        '    kvkSearch:\n      targetUrl: "https://api.kvk.example.nl/test/api/v2/zoeken"\n'
        '      apikey: "REP_API_KVK_KEY_REP"\n',
        "",
    )

    _, notes = apiproxy.migrate_text(text, phase_args(tmp_path, 1, services=("brp", "kvk")))

    assert "CHECK --kvk: this file has no kvk service to route" in notes


def test_trusted_cas_in_the_file_silence_the_ca_note(apiproxy: ModuleType, tmp_path: Path):
    text = ENV.replace(
        "global:\n", "global:\n  trustedCAs:\n    bundled:\n      - staat-der-nederlanden-private-root-ca-g1\n", 1
    )

    _, notes = apiproxy.migrate_text(text, phase_args(tmp_path, 1))

    assert all(not n.startswith("CHECK the CA of") for n in notes)


def test_a_route_maps_the_prefix_onto_the_service_root(apiproxy: ModuleType, tmp_path: Path):
    new, _ = apiproxy.migrate_text(ENV, phase_args(tmp_path, 1))

    zac_brp = apiproxy.load_safe(new)["frankgateway"]["instances"]["outway"]["routes"]["zac-brp"]
    assert zac_brp["uri"] == "/zac/brp/*"
    assert zac_brp["plugins"]["proxy-rewrite"] == {"regex_uri": ["^/zac/brp/(.*)", "/gateway/$1"]}
    functions = zac_brp["plugins"]["serverless-pre-function"]["functions"]
    assert 'field = "brp_api_key", header = "x-api-key"' in functions[0]
    assert zac_brp["upstream"]["nodes"] == {"brp.example.nl:443": 1}
    assert zac_brp["upstream"]["tls"] == {"client_cert_id": "client-apiproxy"}


def test_forms_brp_gets_kiss_headers_with_its_own_application(apiproxy: ModuleType, tmp_path: Path):
    new, _ = apiproxy.migrate_text(ENV, phase_args(tmp_path, 1))

    headers = apiproxy.load_safe(new)["frankgateway"]["instances"]["outway"]["routes"]["forms-brp"]["plugins"][
        "proxy-rewrite"
    ]
    assert headers["headers"]["set"] == {
        "x-request-afnemerscode": "123456",
        "x-request-application": "gem-acc-forms-podiumd-contact",
    }


def test_an_application_option_wins(apiproxy: ModuleType, tmp_path: Path):
    new, _ = apiproxy.migrate_text(ENV, phase_args(tmp_path, 1, forms_application="gem-formulieren"))

    routes = apiproxy.load_safe(new)["frankgateway"]["instances"]["outway"]["routes"]
    assert routes["forms-brp"]["plugins"]["proxy-rewrite"]["headers"]["set"]["x-request-application"] == (
        "gem-formulieren"
    )


def test_a_header_per_request_is_reported(apiproxy: ModuleType, tmp_path: Path):
    text = ENV.replace(
        '        x-request-afnemerscode: "123456"\n',
        "        x-doelbinding:\n          RaadpleegMetBurgerservicenummer: BRPACT-KISS\n",
    )

    new, notes = apiproxy.migrate_text(text, phase_args(tmp_path, 1))

    routes = apiproxy.load_safe(new)["frankgateway"]["instances"]["outway"]["routes"]
    assert "x-doelbinding" not in routes["forms-brp"]["plugins"]["proxy-rewrite"]["headers"]["set"]
    assert any(n.startswith("CHECK kiss.settings.haalCentraal.customHeaders.x-doelbinding differs") for n in notes)


def test_the_bag_body_rewrite_of_nginx_is_kept(apiproxy: ModuleType, tmp_path: Path):
    text = ENV.replace(
        "          - identifier: pdok\n",
        "          - identifier: bag-api\n"
        "            api_root: http://api-proxy.podiumd.svc.cluster.local/lvbag/individuelebevragingen/v2/\n"
        "          - identifier: pdok\n",
    )

    new, notes = apiproxy.migrate_text(text, phase_args(tmp_path, 1))

    forms_bag = apiproxy.load_safe(new)["frankgateway"]["instances"]["outway"]["routes"]["forms-bag"]
    assert forms_bag["plugins"]["response-rewrite"]["filters"][0]["regex"] == r"https://api\.bag\.example\.nl/lvbag/v2/"
    assert forms_bag["plugins"]["proxy-rewrite"]["headers"]["remove"] == ["Accept-Encoding"]
    functions = forms_bag["plugins"]["serverless-pre-function"]["functions"]
    assert 'field = "bag_api_key", header = "X-Api-Key"' in functions[0]
    assert "OPENBAO <mount>/frankgateway field bag_api_key <- REP_API_BAG_KEY_REP (bag, header X-Api-Key)" in notes
    assert "OPENBAO <mount>/frankgateway field brp_api_key <- REP_API_BRP_KEY_REP (brp, header x-api-key)" in notes


def test_a_kvk_root_without_the_search_tail_is_reported(apiproxy: ModuleType, tmp_path: Path):
    text = ENV.replace("test/api/v2/zoeken", "iconnect/zoeken/v2/zoeken", 1)

    _, notes = apiproxy.migrate_text(text, phase_args(tmp_path, 1))

    assert notes[0].startswith("CHECK kvk: apiproxy.locations.kvkSearch.targetUrl")


def test_phase2_changes_only_the_app_values(apiproxy: ModuleType, tmp_path: Path):
    phase1 = run_phases(apiproxy, tmp_path, 1)

    new, notes = apiproxy.migrate_text(phase1, phase_args(tmp_path, 2))

    changed = [(a, b) for a, b in zip(phase1.splitlines(), new.splitlines(), strict=True) if a != b]
    assert changed == [
        (
            '      baseUrl: "http://api-proxy.podiumd.svc.cluster.local"  # the BFF appends /brp/personen',
            f'      baseUrl: "{GATEWAY}/kiss"  # the BFF appends /brp/personen',
        ),
        ('    url: "http://api-proxy.podiumd.svc.cluster.local/brp"', f'    url: "{GATEWAY}/zac/brp"'),
        (
            "            api_root: http://api-proxy.podiumd.svc.cluster.local/haalcentraal/api/brp/",
            f"            api_root: {GATEWAY}/forms/brp/",
        ),
        (
            "            api_root: https://api.pdok.nl/bzk/locatieserver/search/",
            f"            api_root: {GATEWAY}/forms/pdok/bzk/locatieserver/search/",
        ),
    ]
    assert len(notes) == 4


def test_phase2_needs_phase1(apiproxy: ModuleType, tmp_path: Path):
    with pytest.raises(apiproxy.MigrationError, match="run --phase 1 first"):
        apiproxy.migrate_text(ENV, phase_args(tmp_path, 2))


def test_phase3_waits_until_nothing_uses_api_proxy(apiproxy: ModuleType, tmp_path: Path):
    with pytest.raises(
        apiproxy.MigrationError, match=r"still pointing at api-proxy: kiss\.settings\.haalCentraal\.baseUrl"
    ):
        apiproxy.migrate_text(run_phases(apiproxy, tmp_path, 1), phase_args(tmp_path, 3))


def test_phase3_switches_apiproxy_off(apiproxy: ModuleType, tmp_path: Path):
    phase2 = run_phases(apiproxy, tmp_path, 1, 2)

    new, notes = apiproxy.migrate_text(phase2, phase_args(tmp_path, 3))

    assert new == phase2.replace("apiproxy:\n  enabled: true\n", "apiproxy:\n  enabled: false\n", 1)
    assert notes == ["apiproxy.enabled: true -> false"]


@pytest.mark.parametrize("phase", [0, 1, 2, 3])
def test_a_second_run_changes_nothing(apiproxy: ModuleType, tmp_path: Path, phase: int):
    done = run_phases(apiproxy, tmp_path, *range(phase + 1), text=BASE)

    assert apiproxy.migrate_text(done, phase_args(tmp_path, phase)) == (done, [])


def test_a_file_without_apiproxy_is_left_alone(apiproxy: ModuleType, tmp_path: Path):
    text = "zac:\n  enabled: true\n"

    assert apiproxy.migrate_text(text, phase_args(tmp_path, 1)) == (text, [])
