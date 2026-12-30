"""charts/podiumd/scripts/migrate-zookeeper-operator-values-4.11.0.py: operator settings move to zookeeper-operator."""

from collections.abc import Callable
from types import ModuleType

import pytest

SCRIPT = "migrate-zookeeper-operator-values-4.11.0.py"
DIGEST = "@sha256:b2bc4042fdd8fea6613b04f2f602ba4aff1201e79ba35cd0e2df9f3327111b0e"


@pytest.fixture(scope="module")
def zk(script: Callable[[str], ModuleType]) -> ModuleType:
    return script(SCRIPT)


def test_moves_the_settings_and_drops_pravegas_tags(zk: ModuleType):
    text = f"""\
zac:
  enabled: true
  solr-operator:
    watchNamespaces: "podiumd"
    zookeeper-operator:
      install: false
      use: true
      # the ACR mirror
      image:
        repository: acrprodmgmt.azurecr.io/zookeeper-operator
        tag: 0.2.15{DIGEST}
      hooks:
        image:
          repository: acrprodmgmt.azurecr.io/alpine/k8s  # mirror
      watchNamespace: "podiumd"
      zookeeper:
        image:
          repository: acrprodmgmt.azurecr.io/zookeeper
          tag: 0.2.15{DIGEST}
        replicas: 3
openzaak:
  enabled: true
"""

    new, notes = zk.migrate_text(text)

    expected = """\
zac:
  enabled: true
  solr-operator:
    watchNamespaces: "podiumd"
    zookeeper-operator:
      install: false
      use: true
      # the ACR mirror
      zookeeper:
        image:
          repository: acrprodmgmt.azurecr.io/zookeeper
        replicas: 3
openzaak:
  enabled: true

zookeeper-operator:
  image:
    repository: acrprodmgmt.azurecr.io/zookeeper-operator
  hooks:
    image:
      repository: acrprodmgmt.azurecr.io/alpine/k8s  # mirror
  watchNamespace: "podiumd"
"""
    assert new == expected
    assert any(n.startswith("CHECK zac.solr-operator.zookeeper-operator.image.repository") for n in notes)
    assert "zac.solr-operator.zookeeper-operator.watchNamespace -> zookeeper-operator.watchNamespace" in notes
    # A second run moves nothing; the mirror's CHECK note stays out, as the old path is gone.
    assert zk.migrate_text(new)[0] == new


def test_removes_mappings_left_empty(zk: ModuleType, common: ModuleType):
    text = """\
zac:
  solr-operator:
    zookeeper-operator:
      image:
        repository: pravega/zookeeper-operator
        tag: 0.2.15
      resources:
        limits:
          cpu: 300m
"""

    new, notes = zk.migrate_text(text)

    # An empty `zac:` would be null, and a null removes the chart's defaults.
    assert common.load_safe(new) == {"zookeeper-operator": {"resources": {"limits": {"cpu": "300m"}}}}
    assert any("pravega's pravega/zookeeper-operator dropped" in n for n in notes)


def test_another_tag_is_kept_with_a_check_note(zk: ModuleType):
    text = """\
zac:
  solr-operator:
    zookeeper-operator:
      image:
        tag: 0.2.17-rc.1
"""

    new, notes = zk.migrate_text(text)

    assert new.endswith("zookeeper-operator:\n  image:\n    tag: 0.2.17-rc.1\n")
    assert any(n.startswith("CHECK zac.solr-operator.zookeeper-operator.image.tag") for n in notes)


def test_a_file_without_the_old_block_is_unchanged(zk: ModuleType):
    text = "zac:\n  enabled: true\nzookeeper-operator:\n  watchNamespace: podiumd\n"
    assert zk.migrate_text(text) == (text, [])


def test_only_install_and_use_change_nothing(zk: ModuleType):
    text = "zac:\n  solr-operator:\n    zookeeper-operator:\n      install: false\n      use: true\n"
    assert zk.migrate_text(text) == (text, [])


def test_refuses_an_existing_top_level_block(zk: ModuleType):
    text = """\
zac:
  solr-operator:
    zookeeper-operator:
      watchNamespace: podiumd
zookeeper-operator:
  resources: {}
"""
    with pytest.raises(zk.MigrationError, match="top-level zookeeper-operator already"):
        zk.migrate_text(text)
