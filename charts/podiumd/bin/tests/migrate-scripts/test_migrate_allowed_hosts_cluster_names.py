"""charts/podiumd/scripts/migrate-allowed-hosts-cluster-names-4.11.0.py: missing names, covered patterns, quoting."""

import argparse

from collections.abc import Callable
from types import ModuleType

import pytest


@pytest.fixture(scope="module")
def hosts(script: Callable[[str], ModuleType]) -> ModuleType:
    return script("migrate-allowed-hosts-cluster-names-4.11.0.py")


def args(namespace: str = "podiumd") -> argparse.Namespace:
    return argparse.Namespace(namespace=namespace, release="podiumd")


def test_adds_the_service_and_nginx_names_and_keeps_quotes_and_comments(hosts: ModuleType):
    text = (
        "openzaak:\n  settings:\n"
        '    allowedHosts: "ontw-openzaak.example.nl,openzaak-nginx.podiumd.svc.cluster.local"  # own\n'
    )
    new, notes = hosts.migrate_text(text, args())
    assert new == (
        "openzaak:\n  settings:\n"
        '    allowedHosts: "ontw-openzaak.example.nl,openzaak-nginx.podiumd.svc.cluster.local,'
        'openzaak.podiumd.svc.cluster.local"  # own\n'
    )
    assert notes == ["openzaak.settings.allowedHosts: added openzaak.podiumd.svc.cluster.local"]


def test_a_second_run_changes_nothing(hosts: ModuleType):
    text = "opennotificaties:\n  settings:\n    allowedHosts: ontw-notificaties.example.nl\n"
    once, _ = hosts.migrate_text(text, args())
    assert once != text
    assert hosts.migrate_text(once, args()) == (once, [])


@pytest.mark.parametrize("value", ["*", ".svc.cluster.local", ".cluster.local", "a, .SVC.cluster.local"])
def test_a_covering_pattern_is_left_alone(hosts: ModuleType, value: str):
    text = f'openklant:\n  settings:\n    allowedHosts: "{value}"\n'
    assert hosts.migrate_text(text, args()) == (text, [])


def test_objecten_gets_objecttypen_while_the_compat_service_is_on(hosts: ModuleType):
    text = "objecten:\n  settings:\n    allowedHosts: objecten.podiumd.svc.cluster.local\n"
    new, _ = hosts.migrate_text(text, args())
    assert new.endswith(",objecttypen.podiumd.svc.cluster.local\n")
    off = f"objecttypenCompatService:\n  enabled: false\n{text}"
    assert hosts.migrate_text(off, args()) == (off, [])


def test_follows_fullname_override_namespace_and_separator(hosts: ModuleType):
    text = (
        "referentielijsten:\n  enabled: true\n  fullnameOverride: reflijst\n  settings:\n"
        "    allowedHosts: 'ref.example.nl, localhost'\n"
    )
    new, _ = hosts.migrate_text(text, args("gem"))
    assert "allowedHosts: 'ref.example.nl, localhost, reflijst.gem.svc.cluster.local'\n" in new


@pytest.mark.parametrize(
    "text",
    [
        "openvtb:\n  settings:\n    allowedHosts: a.example.nl\n",  # disabled by the chart default
        "openzaak:\n  enabled: false\n  settings:\n    allowedHosts: a.example.nl\n",
        "openzaak:\n  settings:\n    siteDomain: a.example.nl\n",  # unset: the chart default covers it
    ],
    ids=["chart-default-off", "own-off", "unset"],
)
def test_a_disabled_app_or_unset_value_is_left_alone(hosts: ModuleType, text: str):
    assert hosts.migrate_text(text, args()) == (text, [])


def test_a_placeholder_gets_a_check_note(hosts: ModuleType):
    text = 'openzaak:\n  settings:\n    allowedHosts: "REP_OPENZAAK_HOSTS_REP"\n'
    new, notes = hosts.migrate_text(text, args())
    assert new == text
    assert notes[0].startswith("CHECK openzaak.settings.allowedHosts is a placeholder")


def test_an_app_that_is_not_a_mapping_is_a_migration_error(hosts: ModuleType):
    with pytest.raises(hosts.MigrationError, match="openzaak is not a mapping"):
        hosts.migrate_text("openzaak: on\n", args())
