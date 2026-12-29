"""fix-doc-consistency then check_docs_consistency, per scenario: the checker accepts what the writer wrote.

writer_then_checker (conftest.py) also runs the writer a second time and
requires that it changes nothing.
"""

from pathlib import Path

import pytest
import yaml

from pymarkdown.api import PyMarkdownApi

from lib.chart.chart_yaml import load_chart_dependencies
from lib.checks.upgrade_doc_layout import upgrade_guide_layout_issues
from lib.checks.upgrade_doc_layout import values_deltas_layout_issues
from lib.docs_consistency.images_manifest_format import ManifestCheckContext
from lib.docs_consistency.images_manifest_format import check_images_manifest_format
from lib.yaml_types import load_yaml_mapping
from lib.yaml_types import parse_yaml_mapping

UPGRADE = "_UPGRADE_PATHS/4.8.5-to-4.9.0-upgrade.md"
DELTAS = "_UPGRADE_PATHS/4.8.5-to-4.9.0-values-deltas.md"
MANIFEST = "images/images-4.9.0.yaml"
ZAC = {"name": "zaakafhandelcomponent", "alias": "zac", "version": "1.0.297", "repository": "@zac"}
KISS = {"name": "kiss", "version": "3.1.1", "repository": "@kiss"}


def image(repository: str, tag: str, digest: str = "a") -> dict[str, str]:
    return {"repository": repository, "tag": f"{tag}@sha256:{digest * 64}"}


def zac(tag: str, digest: str = "a", **sidecars: dict[str, str]) -> dict[str, object]:
    return {
        "image": image("ghcr.io/infonl/zaakafhandelcomponent", tag, digest),
        **{k: {"image": v} for k, v in sidecars.items()},
    }


def kiss(tag: str) -> dict[str, object]:
    return {"image": image("ghcr.io/kiss/kiss-frontend", tag)}


def test_a_version_bump(writer_then_checker):
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}},
    )

    assert "| zac | 5.4.4 → 5.4.5 | 1.0.297 (unchanged) | - |" in docs[UPGRADE]
    assert "### zac 5.4.4 → 5.4.5 (chart 1.0.297, unchanged)" in docs[UPGRADE]
    assert "#   1. zac 5.4.4 -> 5.4.5." in docs[MANIFEST]


def test_the_stubs_it_creates_keep_the_checklist_layout(writer_then_checker):
    """fix-doc-consistency creates the stubs and fills them; the layout check still finds nothing."""
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}},
    )

    assert "TODO" not in docs[UPGRADE]
    assert docs[UPGRADE].index("### zac 5.4.4 → 5.4.5") < docs[UPGRADE].index("## Reference")
    assert upgrade_guide_layout_issues(UPGRADE, docs[UPGRADE], "4.8.5", "4.9.0") == []
    assert values_deltas_layout_issues(DELTAS, docs[DELTAS]) == []


def test_a_stale_copy_of_a_changes_item_is_merged_in_one_run(writer_then_checker):
    """Two PRs merged together can leave an older and a current copy of one item."""
    manifest = (
        "# Baseline: podiumd 4.8.5.\n#\n# Images new or changed in podiumd 4.9.0 vs 4.8.5.\n#\n"
        "# Changes:\n"
        "#   1. zac 5.4.4 -> 5.4.5.\n"
        "#   2. zac 5.4.4 -> 5.4.6.\n"
        "#\n# See docs/_UPGRADE_PATHS/4.8.5-to-4.9.0-upgrade.md for the operator upgrade notes.\n\n"
        "# zac 5.4.4 -> 5.4.6\n"
        "- name: infonl/zaakafhandelcomponent\n"
        "  url: ghcr.io/infonl/zaakafhandelcomponent\n"
        '  version: "5.4.6"\n'
        f'  digest: "sha256:{"a" * 64}"\n'
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.6")}, "files": {f"docs/{MANIFEST}": manifest}},
    )

    assert docs[MANIFEST].count("#   1. zac 5.4.4 -> 5.4.6.") == 1
    assert "zac 5.4.4 -> 5.4.5" not in docs[MANIFEST]
    assert "#   2." not in docs[MANIFEST]


def test_a_second_bump_keeps_the_user_text_of_the_section(writer_then_checker):
    note = "Restart the zaakbrug after ZAC.\n"
    earlier_doc = (
        "# Upgrade guide: PodiumD 4.8.5 → 4.9.0\n\n"
        "## Component versions (4.9.0 vs 4.8.5)\n\n"
        "| Component | App version | Helm chart | Notes |\n"
        "| --- | --- | --- | --- |\n"
        "| zac | 5.4.4 → 5.4.5 | 1.0.297 (unchanged) | - |\n\n"
        "## Changes\n\n"
        "### zac 5.4.4 → 5.4.5 (chart 1.0.297, unchanged)\n\n"
        "PodiumD 4.9.0 upgrades **zac** from app version 5.4.4\nto 5.4.5.\n\n"
        f"{note}\n"
        "- Image tag pin `zac.image.tag` `5.4.4` → `5.4.5` in\n  `charts/podiumd/values.yaml`.\n\n"
        "- Image / digest: see [`images-4.9.0.yaml`](../images/images-4.9.0.yaml).\n"
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.6")}, "files": {f"docs/{UPGRADE}": earlier_doc}},
    )

    assert "### zac 5.4.4 → 5.4.6 (chart 1.0.297, unchanged)" in docs[UPGRADE]
    assert "5.4.5" not in docs[UPGRADE]
    assert note in docs[UPGRADE]


def test_a_link_to_a_renamed_heading_follows_it(writer_then_checker):
    """pymarkdown's MD051 (verify-podiumd's markdown step) accepts the link after the heading is renamed."""
    earlier_doc = (
        "# Upgrade guide: PodiumD 4.8.5 → 4.9.0\n\n"
        "Read [zac below](#zac-544--545-chart-10297-unchanged) first.\n\n"
        "## Component versions (4.9.0 vs 4.8.5)\n\n"
        "| Component | App version | Helm chart | Notes |\n"
        "| --- | --- | --- | --- |\n"
        "| zac | 5.4.4 → 5.4.5 | 1.0.297 (unchanged) | - |\n\n"
        "## Changes\n\n"
        "### zac 5.4.4 → 5.4.5 (chart 1.0.297, unchanged)\n\n"
        "PodiumD 4.9.0 upgrades **zac** from app version 5.4.4\nto 5.4.5.\n\n"
        "- Image tag pin `zac.image.tag` `5.4.4` → `5.4.5` in\n  `charts/podiumd/values.yaml`.\n\n"
        "- Image / digest: see [`images-4.9.0.yaml`](../images/images-4.9.0.yaml).\n"
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.6")}, "files": {f"docs/{UPGRADE}": earlier_doc}},
    )

    assert "Read [zac below](#zac-544--546-chart-10297-unchanged) first." in docs[UPGRADE]
    failures = PyMarkdownApi().scan_string(docs[UPGRADE]).scan_failures
    assert [f.rule_id for f in failures if f.rule_id == "MD051"] == []


def test_a_new_component(writer_then_checker):
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {"version": "4.9.0", "deps": [ZAC, KISS], "values": {"zac": zac("5.4.4"), "kiss": kiss("3.1.1")}},
    )

    assert "| kiss | 3.1.1 (new) | 3.1.1 (new) | - |" in docs[UPGRADE]
    assert "PodiumD 4.9.0 introduces **kiss** at app version 3.1.1." in docs[UPGRADE]


def test_a_new_component_whose_image_is_in_an_older_manifest(writer_then_checker):
    """The old app version comes from images-4.8.0.yaml: writer and checker must agree on it."""
    older_manifest = (
        "- name: kiss/kiss-frontend\n  url: ghcr.io/kiss/kiss-frontend\n"
        f'  version: "3.0.0"\n  digest: "sha256:{"b" * 64}"\n'
    )
    docs = writer_then_checker(
        {
            "version": "4.8.5",
            "deps": [ZAC],
            "values": {"zac": zac("5.4.4")},
            "files": {"docs/images/images-4.8.0.yaml": older_manifest},
        },
        {"version": "4.9.0", "deps": [ZAC, KISS], "values": {"zac": zac("5.4.4"), "kiss": kiss("3.1.1")}},
    )

    assert "| kiss | 3.0.0 → 3.1.1 | 3.1.1 (new) | - |" in docs[UPGRADE]
    assert "### kiss 3.0.0 → 3.1.1 (chart 3.1.1, new)" in docs[UPGRADE]


def test_a_sidecar_only_bump_gets_no_row_for_its_parent(writer_then_checker):
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4", opa=image("openpolicyagent/opa", "1.4.1"))}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.4", opa=image("openpolicyagent/opa", "1.4.2"))}},
    )

    assert "| zac - opa | 1.4.1 → 1.4.2 | - | - |" in docs[UPGRADE]
    assert "| zac |" not in docs[UPGRADE]


def test_a_values_key_added_and_one_removed_writes_no_key_lines(writer_then_checker):
    baseline = {"zac": {**zac("5.4.4"), "oldFeature": {"enabled": True}}}
    target = {"zac": {**zac("5.4.5"), "newFeature": {"replicas": 2}}}
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": baseline},
        {"version": "4.9.0", "deps": [ZAC], "values": target},
    )

    assert "Feature" not in docs[DELTAS]


def test_a_removed_component_and_image(writer_then_checker, capsys: pytest.CaptureFixture[str]):
    docs = writer_then_checker(
        {
            "version": "4.8.5",
            "deps": [ZAC, KISS],
            "values": {"zac": zac("5.4.4", opa=image("openpolicyagent/opa", "1.4.2")), "kiss": kiss("3.1.1")},
        },
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}},
    )

    assert (
        "| zac | 5.4.4 → 5.4.5 | 1.0.297 (unchanged) | - |\n"
        "| zac - opa | 1.4.2 (removed) | - | - |\n"
        "| kiss | 3.1.1 (removed) | 3.1.1 (removed) | - |\n"
    ) in docs[UPGRADE]
    assert "PodiumD 4.9.0 removes **kiss** (was 3.1.1)." in docs[UPGRADE]
    assert "kiss" not in docs[MANIFEST]
    assert "kiss" not in docs[DELTAS]
    assert "review by hand" not in capsys.readouterr().out


def test_a_removed_image_of_a_native_component(writer_then_checker):
    """The removed image keeps its own row: it is not the native component it belonged to."""
    gateway = {"image": image("ghcr.io/wearefrank/frank-gateway", "1.3.1")}
    etcd = {"image": image("quay.io/coreos/etcd", "v3.6.15")}
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4"), "frankgateway": {**gateway, "etcd": etcd}}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5"), "frankgateway": gateway}},
    )

    assert "| frankgateway - etcd | v3.6.15 (removed) | - | - |" in docs[UPGRADE]
    assert docs[UPGRADE].count("### frankgateway") == 1


def test_a_component_bumped_then_removed_leaves_no_manifest_entry_or_key_lines(writer_then_checker):
    """An earlier bump documented kiss and a renamed key; then kiss was dropped from Chart.yaml."""
    docs = writer_then_checker(
        {
            "version": "4.8.5",
            "deps": [ZAC, KISS],
            "values": {"zac": zac("5.4.4"), "kiss": {**kiss("3.1.1"), "feat": 1}},
        },
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}},
        earlier={
            "version": "4.9.0",
            "deps": [ZAC, {**KISS, "version": "3.2.0"}],
            "values": {"zac": zac("5.4.4"), "kiss": {**kiss("3.2.0"), "feat2": 1}},
        },
    )

    assert "| kiss | 3.1.1 (removed) | 3.1.1 (removed) | - |" in docs[UPGRADE]
    assert "kiss" not in docs[MANIFEST]
    assert "kiss" not in docs[DELTAS]


def test_a_sidecar_bumped_then_removed_leaves_no_manifest_entry(writer_then_checker):
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4", opa=image("openpolicyagent/opa", "1.4.1"))}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}},
        earlier={
            "version": "4.9.0",
            "deps": [ZAC],
            "values": {"zac": zac("5.4.4", opa=image("openpolicyagent/opa", "1.4.2"))},
        },
    )

    assert "| zac - opa | 1.4.1 (removed) | - | - |" in docs[UPGRADE]
    assert "opa" not in docs[MANIFEST]


def test_a_removed_components_bumped_sidecar_leaves_no_manifest_entry_or_item(writer_then_checker):
    """The sidecar's "# Changes:" item was written under its own row name, not the component's."""
    docs = writer_then_checker(
        {
            "version": "4.8.5",
            "deps": [ZAC, KISS],
            "values": {"zac": zac("5.4.4"), "kiss": {**kiss("3.1.1"), "sync": {"image": image("kiss/sync", "1.0.0")}}},
        },
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}},
        earlier={
            "version": "4.9.0",
            "deps": [ZAC, KISS],
            "values": {"zac": zac("5.4.4"), "kiss": {**kiss("3.1.1"), "sync": {"image": image("kiss/sync", "1.1.0")}}},
        },
    )

    assert "kiss" not in docs[MANIFEST]
    assert "sync" not in docs[MANIFEST]
    assert "kiss - sync" not in docs[UPGRADE]


def test_a_values_deltas_section_shared_with_a_removed_component_keeps_its_key_lines(writer_then_checker):
    deltas = (
        "# Values deltas — PodiumD 4.8.5 → 4.9.0\n\n"
        "## zac and kiss\n\n"
        "- Key `zac.extra` was added.\n\n"
        "Both read the same realm.\n"
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC, KISS], "values": {"zac": zac("5.4.4"), "kiss": kiss("3.1.1")}},
        {
            "version": "4.9.0",
            "deps": [ZAC],
            "values": {"zac": {**zac("5.4.5"), "extra": 1}},
            "files": {f"docs/{DELTAS}": deltas},
        },
    )

    assert "## zac and kiss\n\n- Key `zac.extra` was added.\n\nBoth read the same realm.\n" in docs[DELTAS]


def test_a_chart_bump_after_the_values_deltas_heading_corrects_its_chart_clause(writer_then_checker):
    note = "Set `kiss.feat` per environment.\n"
    deltas = f"# Values deltas — PodiumD 4.8.5 → 4.9.0\n\n## kiss 3.1.1 (unchanged) (chart 3.1.1 → 3.2.0)\n\n{note}"
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [KISS], "values": {"kiss": kiss("3.1.1")}},
        {
            "version": "4.9.0",
            "deps": [{**KISS, "version": "3.3.0"}],
            "values": {"kiss": kiss("3.3.0")},
            "files": {f"docs/{DELTAS}": deltas},
        },
    )

    assert "## kiss 3.1.1 → 3.3.0 (chart 3.1.1 → 3.3.0)\n" in docs[DELTAS]
    assert note in docs[DELTAS]


def test_user_text_in_the_values_deltas_section_of_a_removed_component_stays(writer_then_checker):
    deltas = (
        "# Values deltas — PodiumD 4.8.5 → 4.9.0\n\n"
        "## kiss 3.1.1 → 3.2.0 (chart 3.1.1 → 3.2.0)\n\n"
        "- Key `kiss.feat` was renamed to `kiss.feat2`.\n\n"
        "Drop `kiss` from podiumd.yml.\n"
    )
    docs = writer_then_checker(
        {
            "version": "4.8.5",
            "deps": [ZAC, KISS],
            "values": {"zac": zac("5.4.4"), "kiss": {**kiss("3.1.1"), "feat": 1}},
        },
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}, "files": {f"docs/{DELTAS}": deltas}},
        by_hand=['"## kiss 3.1.1 → 3.2.0 (chart 3.1.1 → 3.2.0)" names no row'],
    )

    assert docs[DELTAS].endswith(deltas.split("\n\n", 1)[1])


def test_a_hand_written_row_of_a_removed_component_is_rewritten_not_duplicated(writer_then_checker):
    """The row is found by the same name match as the section, so "KISS" is kiss's row."""
    doc = (
        "# Upgrade guide: PodiumD 4.8.5 → 4.9.0\n\n"
        "## Component versions (4.9.0 vs 4.8.5)\n\n"
        "| Component | App version | Helm chart | Notes |\n"
        "| --- | --- | --- | --- |\n"
        "| zac | 5.4.4 → 5.4.5 | 1.0.297 (unchanged) | - |\n"
        "| KISS | 3.1.1 → 3.2.0 | 3.1.1 → 3.2.0 | my note |\n\n"
        "## Changes\n\n"
        "### KISS 3.1.1 → 3.2.0\n\nUSER NOTE KISS.\n"
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC, KISS], "values": {"zac": zac("5.4.4"), "kiss": kiss("3.1.1")}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}, "files": {f"docs/{UPGRADE}": doc}},
    )

    assert "| KISS | 3.1.1 (removed) | 3.1.1 (removed) | my note |" in docs[UPGRADE]
    assert "| kiss |" not in docs[UPGRADE]
    assert "USER NOTE KISS." in docs[UPGRADE]


def test_removed_items_the_new_baseline_no_longer_has_are_dropped(
    writer_then_checker, capsys: pytest.CaptureFixture[str]
):
    """Docs written against an older baseline that still had kiss and zac - opa; the new one has neither."""
    doc = (
        "# Upgrade guide: PodiumD 4.8.5 → 4.9.0\n\n"
        "## Component versions (4.9.0 vs 4.8.5)\n\n"
        "| Component | App version | Helm chart | Notes |\n"
        "| --- | --- | --- | --- |\n"
        "| zac | 5.4.4 → 5.4.5 | 1.0.297 (unchanged) | - |\n"
        "| zac - opa | 1.4.2 (removed) | - | - |\n"
        "| kiss | 3.1.1 (removed) | 3.1.1 (removed) | - |\n\n"
        "## Changes\n\n"
        "### zac 5.4.4 → 5.4.5 (chart 1.0.297, unchanged)\n\n"
        "PodiumD 4.9.0 upgrades **zac** from app version 5.4.4\nto 5.4.5.\n\n"
        "- Image tag pin `zac.image.tag` `5.4.4` → `5.4.5` in\n  `charts/podiumd/values.yaml`.\n\n"
        "- Image / digest: see [`images-4.9.0.yaml`](../images/images-4.9.0.yaml).\n\n"
        "### zac - opa 1.4.2 (removed)\n\nPodiumD 4.9.0 removes **zac - opa** (was 1.4.2).\n\n"
        "### kiss 3.1.1 (removed)\n\nPodiumD 4.9.0 removes **kiss** (was 3.1.1).\n"
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}, "files": {f"docs/{UPGRADE}": doc}},
    )

    assert "opa" not in docs[UPGRADE]
    assert "kiss" not in docs[UPGRADE]
    out = capsys.readouterr().out
    assert "Could not match" not in out
    assert "Could not verify" not in out


def test_user_text_of_a_removed_item_the_new_baseline_no_longer_has_stays(writer_then_checker):
    doc = (
        "# Upgrade guide: PodiumD 4.8.5 → 4.9.0\n\n"
        "## Component versions (4.9.0 vs 4.8.5)\n\n"
        "| Component | App version | Helm chart | Notes |\n"
        "| --- | --- | --- | --- |\n"
        "| kiss | 3.1.1 (removed) | 3.1.1 (removed) | - |\n\n"
        "## Changes\n\n"
        "### kiss 3.1.1 (removed)\n\nPodiumD 4.9.0 removes **kiss** (was 3.1.1).\n\n"
        "Move KISS users to the new portal.\n"
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.5")}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}, "files": {f"docs/{UPGRADE}": doc}},
        by_hand=['"### kiss 3.1.1 (removed)" has no matching row'],
    )

    assert "| kiss |" not in docs[UPGRADE]
    assert docs[UPGRADE].endswith("### kiss 3.1.1 (removed)\n\nMove KISS users to the new portal.\n")


def test_a_shared_image_and_two_sidecars_of_one_parent_follow_values_yaml(writer_then_checker):
    def values(curl: str, solr: str, opa: str) -> dict[str, object]:
        return {
            "global": {"images": {"curl": image("curlimages/curl", curl)}},
            "zac": zac("5.4.4", solr=image("library/solr", solr), opa=image("openpolicyagent/opa", opa)),
        }

    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": values("8.21.0", "9.10.0", "1.4.1")},
        {"version": "4.9.0", "deps": [ZAC], "values": values("8.22.0", "9.10.1", "1.4.2")},
    )

    rows = [line.split(" | ")[0] for line in docs[UPGRADE].splitlines() if line.startswith("| ") and "→" in line]
    assert rows == ["| curl", "| zac - solr", "| zac - opa"]
    items = [line for line in docs[MANIFEST].splitlines() if line.startswith("#   ")]
    assert [item.split(". ", 1)[1].split(" ")[0] for item in items[:3]] == ["curl", "zac", "zac"]


def test_a_manifest_without_its_vs_line(writer_then_checker):
    manifest = "# Baseline: podiumd 4.8.5. Re-verify before release.\n#\n# Changes:\n#\n\n"
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}, "files": {f"docs/{MANIFEST}": manifest}},
    )

    assert "# Images new or changed in podiumd 4.9.0 vs 4.8.5." in docs[MANIFEST]


def test_a_digest_change_corrects_the_item_of_an_earlier_bump(writer_then_checker):
    """Back at the baseline version with a new digest: the entry stays, its row goes, its item says so."""
    earlier_manifest = (
        "# Baseline: podiumd 4.8.5. Re-verify before release.\n#\n"
        "# Images new or changed in podiumd 4.9.0 vs 4.8.5.\n#\n"
        "# Changes:\n#   1. zac 5.4.4 -> 5.4.5.\n#\n\n"
        "# zac 5.4.4 -> 5.4.5\n"
        "- name: infonl/zaakafhandelcomponent\n  url: ghcr.io/infonl/zaakafhandelcomponent\n"
        f'  version: "5.4.5"\n  digest: "sha256:{"c" * 64}"\n'
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {
            "version": "4.9.0",
            "deps": [ZAC],
            "values": {"zac": zac("5.4.4", digest="b")},
            "files": {f"docs/{MANIFEST}": earlier_manifest},
        },
    )

    assert "#   1. zac 5.4.4 (digest changed)." in docs[MANIFEST]
    assert f'version: "5.4.4"\n  digest: "sha256:{"b" * 64}"' in docs[MANIFEST]
    assert "| zac |" not in docs[UPGRADE]


def test_a_second_sidecar_bump_rewrites_the_generated_lines_of_its_section(writer_then_checker):
    note = "Check the OPA policies after the upgrade.\n"
    earlier_doc = (
        "# Upgrade guide: PodiumD 4.8.5 → 4.9.0\n\n"
        "## Component versions (4.9.0 vs 4.8.5)\n\n"
        "| Component | App version | Helm chart | Notes |\n"
        "| --- | --- | --- | --- |\n"
        "| zac - opa | 1.4.1 → 1.4.2 | - | - |\n\n"
        "## Changes\n\n"
        "### zac - opa 1.4.1 → 1.4.2\n\n"
        f"{note}\n"
        "PodiumD 4.9.0 upgrades the **zac - opa** image to 1.4.2,\npinned at:\n\n"
        "- `zac.opa.image.tag` `1.4.1` → `1.4.2`\n\n"
        "- Image / digest: see [`images-4.9.0.yaml`](../images/images-4.9.0.yaml).\n"
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4", opa=image("openpolicyagent/opa", "1.4.1"))}},
        {
            "version": "4.9.0",
            "deps": [ZAC],
            "values": {"zac": zac("5.4.4", opa=image("openpolicyagent/opa", "1.4.3"))},
            "files": {f"docs/{UPGRADE}": earlier_doc},
        },
    )

    assert "upgrades the **zac - opa** image to 1.4.3," in docs[UPGRADE]
    assert "- `zac.opa.image.tag` `1.4.1` → `1.4.3`" in docs[UPGRADE]
    assert "1.4.2" not in docs[UPGRADE]
    assert note in docs[UPGRADE]


def with_curl(values: dict[str, object], curl: str) -> dict[str, object]:
    return {"global": {"images": {"curl": image("curlimages/curl", curl)}}, **values}


def test_a_component_bumped_and_reset_to_its_baseline_leaves_no_docs(writer_then_checker):
    baseline = {"zac": {**zac("5.4.4"), "oldFeature": {"enabled": True}}}
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": baseline},
        {"version": "4.9.0", "deps": [ZAC], "values": baseline},
        earlier={"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}},
    )

    assert "zac" not in docs[UPGRADE]
    assert "zac" not in docs[DELTAS]
    assert "zac" not in docs[MANIFEST]
    assert "- name:" not in docs[MANIFEST]


def test_a_component_reset_to_its_baseline_keeps_its_user_text_without_a_pointer(writer_then_checker):
    """Only the generated parts of the section go; the user's note is left to resolve by hand."""
    doc = (
        "# Upgrade guide: PodiumD 4.8.5 → 4.9.0\n\n"
        "## Component versions (4.9.0 vs 4.8.5)\n\n"
        "| Component | App version | Helm chart | Notes |\n"
        "| --- | --- | --- | --- |\n"
        "| zac | 5.4.4 → 5.4.5 | 1.0.297 (unchanged) | - |\n\n"
        "## Changes\n\n"
        "### zac 5.4.4 → 5.4.5 (chart 1.0.297, unchanged)\n\n"
        "Restart zac after the upgrade.\n\n"
        "PodiumD 4.9.0 upgrades **zac** from app version 5.4.4\nto 5.4.5.\n\n"
        "- Image tag pin `zac.image.tag` `5.4.4` → `5.4.5` in\n  `charts/podiumd/values.yaml`.\n\n"
        "- Image / digest: see [`images-4.9.0.yaml`](../images/images-4.9.0.yaml).\n"
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.4")}, "files": {f"docs/{UPGRADE}": doc}},
        by_hand=['"### zac 5.4.4 → 5.4.5 (chart 1.0.297, unchanged)" has no matching row'],
    )

    assert docs[UPGRADE].endswith(
        "### zac 5.4.4 → 5.4.5 (chart 1.0.297, unchanged)\n\nRestart zac after the upgrade.\n"
    )


def test_a_component_reset_to_its_baseline_flags_its_values_deltas_heading_kept_by_user_text(writer_then_checker):
    """The section stays as written; its generated heading no longer applies."""
    deltas = (
        "# Values deltas — PodiumD 4.8.5 → 4.9.0\n\n"
        "## zac 5.4.4 → 5.4.5 (chart 1.0.297, unchanged)\n\n"
        "- Key `zac.extra` was added.\n\n"
        "Set `zac.extra` per environment.\n"
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.4")}, "files": {f"docs/{DELTAS}": deltas}},
        by_hand=['"## zac 5.4.4 → 5.4.5 (chart 1.0.297, unchanged)" names no row'],
    )

    assert docs[DELTAS].endswith(deltas.split("\n\n", 1)[1])


def test_a_shared_image_bumped_twice_is_documented_from_its_baseline(writer_then_checker):
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": with_curl({"zac": zac("5.4.4")}, "8.1.0")},
        {"version": "4.9.0", "deps": [ZAC], "values": with_curl({"zac": zac("5.4.4")}, "8.3.0")},
        earlier={"version": "4.9.0", "deps": [ZAC], "values": with_curl({"zac": zac("5.4.4")}, "8.2.0")},
    )

    assert "| curl | 8.1.0 → 8.3.0 | - | - |" in docs[UPGRADE]
    assert "- `global.images.curl.tag` `8.1.0` → `8.3.0`" in docs[UPGRADE]
    assert "8.2.0" not in docs[UPGRADE] + docs[MANIFEST]
    assert "#   1. curl 8.1.0 -> 8.3.0." in docs[MANIFEST]


def test_a_shared_image_reset_to_its_baseline_leaves_no_docs(writer_then_checker):
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": with_curl({"zac": zac("5.4.4")}, "8.1.0")},
        {"version": "4.9.0", "deps": [ZAC], "values": with_curl({"zac": zac("5.4.4")}, "8.1.0")},
        earlier={"version": "4.9.0", "deps": [ZAC], "values": with_curl({"zac": zac("5.4.4")}, "8.2.0")},
    )

    assert "curl" not in docs[UPGRADE] + docs[MANIFEST]


def test_a_shared_image_absent_at_the_baseline_is_new(writer_then_checker):
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {"version": "4.9.0", "deps": [ZAC], "values": with_curl({"zac": zac("5.4.4")}, "8.2.0")},
    )

    assert "| curl | 8.2.0 (new) | - | - |" in docs[UPGRADE]
    assert "#   1. curl 8.2.0 (new)." in docs[MANIFEST]


def test_a_sidecar_switched_onto_a_new_shared_image_documents_each_pin(writer_then_checker):
    """zac.hooks leaves k8s-kubectl v1.25.4 for the alpine/k8s 1.37.1 that zac.labeler already pinned.

    The shared image's own repository kept its version; the row is changed because one
    path using it was on another version, and each path's bullet shows its own baseline.
    """
    alpine_k8s = image("docker.io/alpine/k8s", "1.37.1")
    baseline = {
        "zac": {
            **zac("5.4.4"),
            "labeler": {"image": image("docker.io/alpine/k8s", "1.37.1")},
            "hooks": {"image": image("docker.io/lachlanevenson/k8s-kubectl", "v1.25.4", "b")},
        }
    }
    target = {
        "global": {"images": {"alpineK8s": alpine_k8s}},
        "zac": {**zac("5.4.4"), "labeler": {"image": alpine_k8s}, "hooks": {"image": alpine_k8s}},
    }
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": baseline},
        {"version": "4.9.0", "deps": [ZAC], "values": target},
    )

    assert "| k8s | v1.25.4 → 1.37.1 | - | - |" in docs[UPGRADE]
    assert "upgrades the shared **k8s** image to 1.37.1," in docs[UPGRADE]
    assert "- `global.images.alpineK8s.tag` `v1.25.4` → `1.37.1`" in docs[UPGRADE]
    assert (
        "- `zac.hooks.image.tag` `v1.25.4` → `1.37.1` (shares a YAML anchor with `global.images.alpineK8s.tag`)"
        in docs[UPGRADE]
    )
    assert (
        "- `zac.labeler.image.tag` `1.37.1` (unchanged) (shares a YAML anchor with `global.images.alpineK8s.tag`)"
        in docs[UPGRADE]
    )
    assert "(unchanged) | - | - |" not in docs[UPGRADE]


def test_a_sidecar_joining_an_existing_unchanged_shared_image_keeps_each_paths_version(writer_then_checker):
    """global.images.alpineK8s stays at 1.37.1; zac.hooks joins it from k8s-kubectl v1.25.4.

    The row shows the switch; each bullet shows its own path's old version.
    """
    alpine_k8s = image("docker.io/alpine/k8s", "1.37.1")
    hooks_baseline = image("docker.io/lachlanevenson/k8s-kubectl", "v1.25.4", "b")
    docs = writer_then_checker(
        {
            "version": "4.8.5",
            "deps": [ZAC],
            "values": {
                "global": {"images": {"alpineK8s": alpine_k8s}},
                "zac": {**zac("5.4.4"), "labeler": {"image": alpine_k8s}, "hooks": {"image": hooks_baseline}},
            },
        },
        {
            "version": "4.9.0",
            "deps": [ZAC],
            "values": {
                "global": {"images": {"alpineK8s": alpine_k8s}},
                "zac": {**zac("5.4.4"), "labeler": {"image": alpine_k8s}, "hooks": {"image": alpine_k8s}},
            },
        },
    )

    assert "| k8s | v1.25.4 → 1.37.1 | - | - |" in docs[UPGRADE]
    assert "- `zac.labeler.image.tag` `1.37.1` (unchanged) (shares a YAML anchor" in docs[UPGRADE]
    assert "- `zac.hooks.image.tag` `v1.25.4` → `1.37.1` (shares a YAML anchor" in docs[UPGRADE]


def test_a_shared_image_bump_keeps_its_own_old_version_when_a_sidecar_joins_it(writer_then_checker):
    """global.images.alpineK8s goes 1.36.0 → 1.37.1 while zac.hooks, earlier in values.yaml, joins it."""
    old_k8s = image("docker.io/alpine/k8s", "1.36.0")
    new_k8s = image("docker.io/alpine/k8s", "1.37.1")
    hooks_baseline = image("docker.io/lachlanevenson/k8s-kubectl", "v1.25.4", "b")
    docs = writer_then_checker(
        {
            "version": "4.8.5",
            "deps": [ZAC],
            "values": {
                "global": {"images": {"alpineK8s": old_k8s}},
                "zac": {**zac("5.4.4"), "hooks": {"image": hooks_baseline}, "labeler": {"image": old_k8s}},
            },
        },
        {
            "version": "4.9.0",
            "deps": [ZAC],
            "values": {
                "global": {"images": {"alpineK8s": new_k8s}},
                "zac": {**zac("5.4.4"), "hooks": {"image": new_k8s}, "labeler": {"image": new_k8s}},
            },
        },
    )

    assert "| k8s | 1.36.0 → 1.37.1 | - | - |" in docs[UPGRADE]
    assert "- `global.images.alpineK8s.tag` `1.36.0` → `1.37.1`" in docs[UPGRADE]
    assert "- `zac.labeler.image.tag` `1.36.0` → `1.37.1` (shares a YAML anchor" in docs[UPGRADE]
    assert "- `zac.hooks.image.tag` `v1.25.4` → `1.37.1` (shares a YAML anchor" in docs[UPGRADE]
    assert "v1.25.4" not in docs[MANIFEST]


def test_a_sidecar_moved_onto_a_new_shared_image_at_its_version_leaves_no_docs(writer_then_checker):
    """An anchor new in global.images whose paths all kept their version changes nothing to document."""
    alpine_k8s = image("docker.io/alpine/k8s", "1.37.1")
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": {**zac("5.4.4"), "labeler": {"image": alpine_k8s}}}},
        {
            "version": "4.9.0",
            "deps": [ZAC],
            "values": {
                "global": {"images": {"alpineK8s": alpine_k8s}},
                "zac": {**zac("5.4.4"), "labeler": {"image": alpine_k8s}},
            },
        },
    )

    assert "k8s" not in docs[UPGRADE]


def test_a_sidecar_bump_keeps_its_parents_own_row(writer_then_checker):
    opa = image("openpolicyagent/opa", "1.4.1")
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4", opa=opa)}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5", opa=image("openpolicyagent/opa", "1.4.2"))}},
        earlier={"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5", opa=opa)}},
    )

    assert ("| zac | 5.4.4 → 5.4.5 | 1.0.297 (unchanged) | - |\n| zac - opa | 1.4.1 → 1.4.2 | - | - |\n") in docs[
        UPGRADE
    ]


def test_a_sidecar_reset_to_its_baseline_keeps_its_parents_docs(writer_then_checker):
    opa = image("openpolicyagent/opa", "1.4.1")
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4", opa=opa)}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5", opa=opa)}},
        earlier={
            "version": "4.9.0",
            "deps": [ZAC],
            "values": {"zac": zac("5.4.5", opa=image("openpolicyagent/opa", "1.4.2"))},
        },
    )

    assert "| zac | 5.4.4 → 5.4.5 | 1.0.297 (unchanged) | - |" in docs[UPGRADE]
    assert "opa" not in docs[UPGRADE] + docs[MANIFEST]


NATIVE_SETTINGS = {"etc/settings.yaml": 'component_resolution:\n  native_components: ["frankgateway"]\n'}


def frankgateway(tag: str) -> dict[str, object]:
    return {"image": image("frankframework/frankframework", tag)}


def test_a_native_component_bump(writer_then_checker):
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4"), "frankgateway": frankgateway("100")}},
        {
            "version": "4.9.0",
            "deps": [ZAC],
            "values": {"zac": zac("5.4.4"), "frankgateway": frankgateway("104")},
            "files": NATIVE_SETTINGS,
        },
    )

    assert "| frankgateway | 100 → 104 | - | - |" in docs[UPGRADE]
    assert "### frankgateway 100 → 104\n" in docs[UPGRADE]


def test_a_native_components_heading_without_its_app_version_is_rewritten(writer_then_checker):
    note = "Restart every gateway instance.\n"
    earlier_doc = (
        "# Upgrade guide: PodiumD 4.8.5 → 4.9.0\n\n"
        "## Component versions (4.9.0 vs 4.8.5)\n\n"
        "| Component | App version | Helm chart | Notes |\n"
        "| --- | --- | --- | --- |\n"
        "| frankgateway | 100 → 104 | - | - |\n\n"
        "## Changes\n\n"
        "### frankgateway\n\n"
        f"{note}\n"
        "- Image / digest: see [`images-4.9.0.yaml`](../images/images-4.9.0.yaml).\n"
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4"), "frankgateway": frankgateway("100")}},
        {
            "version": "4.9.0",
            "deps": [ZAC],
            "values": {"zac": zac("5.4.4"), "frankgateway": frankgateway("104")},
            "files": {**NATIVE_SETTINGS, f"docs/{UPGRADE}": earlier_doc},
        },
    )

    assert "### frankgateway 100 → 104\n" in docs[UPGRADE]
    assert note in docs[UPGRADE]


def test_a_stale_baseline_is_rewritten_in_a_doc_already_named_after_the_baseline(writer_then_checker):
    """Title, "Component versions" heading and intro, as in a renamed doc."""
    earlier_doc = (
        "# Upgrade guide: PodiumD 4.8.4 → 4.9.0\n\n"
        "This is the upgrade guide for environments already on **4.8.4**.\n\n"
        "## Component versions (4.9.0 vs 4.8.4)\n\n"
        "| Component | App version | Helm chart | Notes |\n"
        "| --- | --- | --- | --- |\n"
        "| zac | 5.4.4 → 5.4.5 | 1.0.297 (unchanged) | - |\n\n"
        "## Changes\n\n"
        "### zac 5.4.4 → 5.4.5 (chart 1.0.297, unchanged)\n\n"
        "PodiumD 4.9.0 upgrades **zac** from app version 5.4.4\nto 5.4.5.\n\n"
        "- Image tag pin `zac.image.tag` `5.4.4` → `5.4.5` in\n  `charts/podiumd/values.yaml`.\n\n"
        "- Image / digest: see [`images-4.9.0.yaml`](../images/images-4.9.0.yaml).\n"
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {
            "version": "4.9.0",
            "deps": [ZAC],
            "values": {"zac": zac("5.4.5")},
            "files": {f"docs/{UPGRADE}": earlier_doc, f"docs/{DELTAS}": "# Values deltas — PodiumD 4.8.4 → 4.9.0\n"},
        },
    )

    assert docs[UPGRADE].startswith("# Upgrade guide: PodiumD 4.8.5 → 4.9.0\n")
    assert "## Component versions (4.9.0 vs 4.8.5)" in docs[UPGRADE]
    assert "environments already on **4.8.5**." in docs[UPGRADE]
    assert docs[DELTAS].startswith("# Values deltas — PodiumD 4.8.5 → 4.9.0\n")


def test_a_doc_without_a_changes_heading_gets_one_section_per_component(writer_then_checker):
    earlier_doc = (
        "# Upgrade guide: PodiumD 4.8.5 → 4.9.0\n\n"
        "## Component versions (4.9.0 vs 4.8.5)\n\n"
        "| Component | App version | Helm chart | Notes |\n"
        "| --- | --- | --- | --- |\n"
    )
    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [ZAC], "values": {"zac": zac("5.4.4")}},
        {"version": "4.9.0", "deps": [ZAC], "values": {"zac": zac("5.4.5")}, "files": {f"docs/{UPGRADE}": earlier_doc}},
    )

    assert docs[UPGRADE].count("## Changes\n") == 1
    assert docs[UPGRADE].count("### zac 5.4.4 → 5.4.5 (chart 1.0.297, unchanged)") == 1


KISS_CHART = {"name": "kiss-chart", "alias": "kiss", "version": "3.1.1", "repository": "@kiss"}
ECK_STACK = {"name": "eck-stack", "alias": "kiss-eck", "version": "0.20.0", "repository": "@elastic"}
# kiss-eck rendered by podiumd itself; eck-stack's bare version fields stay registered for the baseline.
KISS_ECK_NATIVE_SETTINGS = {
    "etc/settings.yaml": (
        "component_resolution:\n"
        '  native_components: ["frankgateway", "keycloak", "kiss-eck"]\n'
        "  image_paths:\n"
        '    "kiss-eck": ["eck-elasticsearch.image", "eck-kibana.image"]\n'
        "  version_paths:\n"
        '    "eck-stack": ["eck-elasticsearch.version", "eck-kibana.version"]\n'
    )
}


def kiss_eck_chart(version: str, kibana: str | None = None) -> dict[str, object]:
    return {"eck-elasticsearch": {"version": version}, "eck-kibana": {"version": kibana or version}}


def kiss_eck_native(tag: str) -> dict[str, object]:
    return {
        "eck-elasticsearch": {"image": image("docker.elastic.co/elasticsearch/elasticsearch", tag)},
        "eck-kibana": {"image": image("docker.elastic.co/kibana/kibana", tag, "b")},
    }


def test_a_dependency_that_becomes_a_native_component_keeps_its_baseline(writer_then_checker):
    """kiss-eck: the eck-stack chart until 4.10, then podiumd's own templates under the same key.

    Its row is not KISS's ("kiss" alias), not new, and not removed: the old
    version comes from eck-stack's bare version fields, the chart goes away."""
    docs = writer_then_checker(
        {
            "version": "4.8.5",
            "deps": [KISS_CHART, ECK_STACK],
            # Kibana one patch behind: each image keeps its own baseline.
            "values": {"kiss": kiss("3.1.1"), "kiss-eck": kiss_eck_chart("8.19.19", kibana="8.19.18")},
        },
        {
            "version": "4.9.0",
            "deps": [KISS_CHART],
            "values": {"kiss": kiss("3.1.1"), "kiss-eck": kiss_eck_native("8.19.23")},
            "files": KISS_ECK_NATIVE_SETTINGS,
        },
    )

    assert "| kiss-eck | 8.19.19 → 8.19.23 | 0.20.0 → - | - |" in docs[UPGRADE]
    assert "### kiss-eck 8.19.19 → 8.19.23\n" in docs[UPGRADE]
    assert "| kiss |" not in docs[UPGRADE]
    assert "(removed)" not in docs[UPGRADE]
    assert "#   1. kiss-eck.eck-elasticsearch.image 8.19.19 -> 8.19.23." in docs[MANIFEST]
    assert "#   2. kiss-eck.eck-kibana.image 8.19.18 -> 8.19.23." in docs[MANIFEST]
    assert "# kiss-eck.eck-elasticsearch.image 8.19.19 -> 8.19.23\n" in docs[MANIFEST]
    assert "# kiss-eck.eck-kibana.image 8.19.18 -> 8.19.23\n" in docs[MANIFEST]


def test_a_dependency_that_becomes_a_native_component_at_the_same_version(writer_then_checker):
    """Same Elastic version: the row stays, as the eck-stack chart went away."""
    docs = writer_then_checker(
        {
            "version": "4.8.5",
            "deps": [KISS_CHART, ECK_STACK],
            "values": {"kiss": kiss("3.1.1"), "kiss-eck": kiss_eck_chart("8.19.19")},
        },
        {
            "version": "4.9.0",
            "deps": [KISS_CHART],
            "values": {"kiss": kiss("3.1.1"), "kiss-eck": kiss_eck_native("8.19.19")},
            "files": KISS_ECK_NATIVE_SETTINGS,
        },
    )

    assert "| kiss-eck | 8.19.19 (unchanged) | 0.20.0 → - | - |" in docs[UPGRADE]
    assert "### kiss-eck 8.19.19 (unchanged)\n" in docs[UPGRADE]
    assert "(removed)" not in docs[UPGRADE]


def test_two_registered_pins_sharing_an_anchor_get_the_note_on_the_second(writer_then_checker):
    """openbao's server and config Job images share one anchor and are both registered pins:
    the writer documents both, and the later bullet says it shares the first one's anchor."""
    openbao_dep = {"name": "openbao", "version": "0.30.6", "repository": "@openbao"}

    def openbao(tag: str) -> dict[str, object]:
        bao = image("quay.io/openbao/openbao", tag)
        return {"server": {"image": bao}, "configuration": {"job": {"image": bao}}}

    docs = writer_then_checker(
        {"version": "4.8.5", "deps": [openbao_dep], "values": {"openbao": openbao("2.7.2")}},
        {"version": "4.9.0", "deps": [{**openbao_dep, "version": "0.30.8"}], "values": {"openbao": openbao("2.7.3")}},
    )

    assert "- Image tag pin `openbao.server.image.tag` `2.7.2` → `2.7.3` in\n" in docs[UPGRADE]
    assert (
        "- Image tag pin `openbao.configuration.job.image.tag` `2.7.2` → `2.7.3` "
        "(shares a YAML anchor with `openbao.server.image.tag`) in\n"
    ) in docs[UPGRADE]


OPENINWONER = {"name": "openinwoner", "version": "2.7.0", "repository": "@maykinmedia"}
KISS_ECK = {"name": "kiss-eck", "version": "0.1.0", "repository": "@kiss"}
ELASTICSEARCH = "docker.elastic.co/elasticsearch/elasticsearch"
ELASTICSEARCH_SETTINGS = {
    "etc/settings.yaml": (
        "component_resolution:\n"
        "  image_references:\n"
        '    "openinwoner.eck-elasticsearch.image": "openinwoner.eck-elasticsearch.version"\n'
        f'  split_repositories: ["{ELASTICSEARCH}"]\n'
    )
}


def test_a_component_pins_its_own_elasticsearch_by_digest(writer_then_checker):
    """Open Inwoner's eck-elasticsearch.image string pins the version it ran without one: no row, and
    a "(digest pinned)" entry. KISS pins the same repository at another version, so split_repositories
    keeps the two apart: no KISS version as Open Inwoner's old one."""
    kiss_eck = {"eck-elasticsearch": {"image": image(ELASTICSEARCH, "8.19.26")}}
    baseline_oip = {"image": image("maykinmedia/open-inwoner", "2.0.0"), "eck-elasticsearch": {"version": "9.2.0"}}
    target_oip = {
        "image": image("maykinmedia/open-inwoner", "2.0.0"),
        "eck-elasticsearch": {"version": "9.2.0", "image": f"{ELASTICSEARCH}:9.2.0@sha256:{'b' * 64}"},
    }
    docs = writer_then_checker(
        {
            "version": "4.8.5",
            "deps": [OPENINWONER, KISS_ECK],
            "values": {"openinwoner": baseline_oip, "kiss-eck": kiss_eck},
            "files": ELASTICSEARCH_SETTINGS,
        },
        {
            "version": "4.9.0",
            "deps": [OPENINWONER, KISS_ECK],
            "values": {"openinwoner": target_oip, "kiss-eck": kiss_eck},
            "files": ELASTICSEARCH_SETTINGS,
        },
    )

    assert "elasticsearch" not in docs[UPGRADE]
    assert "#   1. openinwoner - elasticsearch 9.2.0 (digest pinned)." in docs[MANIFEST]
    assert f'  version: "9.2.0"\n  digest: "sha256:{"b" * 64}"' in docs[MANIFEST]
    assert "8.19.26" not in docs[MANIFEST]


def _openinwoner_es(version: str, digest: str | None) -> dict[str, object]:
    """Open Inwoner's values with its Elasticsearch at `version`, pinned by `digest` (a fill character) or not."""
    eck: dict[str, str] = {"version": version}
    if digest is not None:
        eck["image"] = f"{ELASTICSEARCH}:{version}@sha256:{digest * 64}"
    return {"image": image("maykinmedia/open-inwoner", "2.0.0"), "eck-elasticsearch": eck}


def _kiss_es(version: str) -> dict[str, object]:
    return {"eck-elasticsearch": {"image": image(ELASTICSEARCH, version)}}


def _es_state(version: str, openinwoner: dict[str, object], kiss: dict[str, object]) -> dict[str, object]:
    return {
        "version": version,
        "deps": [OPENINWONER, KISS_ECK],
        "values": {"openinwoner": openinwoner, "kiss-eck": kiss},
        "files": ELASTICSEARCH_SETTINGS,
    }


def test_a_split_repository_bump_while_the_other_component_is_on_the_same_version(writer_then_checker):
    """Open Inwoner's Elasticsearch 9.2.0 -> 9.2.1 while KISS stays on 9.2.0: one row and one entry,
    both Open Inwoner's, told apart from KISS by the entry comment's component prefix."""
    docs = writer_then_checker(
        _es_state("4.8.5", _openinwoner_es("9.2.0", "b"), _kiss_es("9.2.0")),
        _es_state("4.9.0", _openinwoner_es("9.2.1", "c"), _kiss_es("9.2.0")),
    )

    assert "| openinwoner - elasticsearch | 9.2.0 → 9.2.1 |" in docs[UPGRADE]
    assert "#   1. openinwoner - elasticsearch 9.2.0 -> 9.2.1." in docs[MANIFEST]
    assert docs[MANIFEST].count("- name: elasticsearch/elasticsearch") == 1
    assert f'  version: "9.2.1"\n  digest: "sha256:{"c" * 64}"' in docs[MANIFEST]


def test_two_components_pinning_the_same_version_get_an_entry_each(writer_then_checker):
    """KISS bumps to 9.2.0 and Open Inwoner newly pins 9.2.0: two elasticsearch/elasticsearch 9.2.0 entries,
    each resolved by its own comment prefix."""
    docs = writer_then_checker(
        _es_state("4.8.5", _openinwoner_es("9.2.0", None), _kiss_es("8.19.26")),
        _es_state("4.9.0", _openinwoner_es("9.2.0", "b"), _kiss_es("9.2.0")),
    )

    manifest = docs[MANIFEST]
    assert (
        manifest.count(
            '- name: elasticsearch/elasticsearch\n  url: docker.elastic.co/elasticsearch/elasticsearch\n  version: "9.2.0"'
        )
        == 2
    )
    assert "openinwoner - elasticsearch 9.2.0 (digest pinned)" in manifest
    assert "8.19.26 -> 9.2.0" in manifest


def test_a_split_entry_without_its_component_prefix_is_replaced(writer_then_checker):
    """An Open Inwoner entry whose comment doesn't start with "openinwoner" names no group: the writer
    replaces it with one that does."""
    unprefixed = (
        "# Baseline: podiumd 4.8.5.\n#\n# Images new or changed in podiumd 4.9.0 vs 4.8.5.\n#\n"
        "# Changes:\n"
        "#   1. openinwoner - elasticsearch 9.2.0 (digest pinned).\n"
        "#\n# See docs/_UPGRADE_PATHS/4.8.5-to-4.9.0-upgrade.md for the operator upgrade notes.\n\n"
        "# elasticsearch 9.2.0 (digest pinned)\n"
        "- name: elasticsearch/elasticsearch\n"
        "  url: docker.elastic.co/elasticsearch/elasticsearch\n"
        '  version: "9.2.0"\n'
        f'  digest: "sha256:{"b" * 64}"\n'
    )
    target = _es_state("4.9.0", _openinwoner_es("9.2.0", "b"), _kiss_es("8.19.26"))
    target["files"] = {**ELASTICSEARCH_SETTINGS, f"docs/{MANIFEST}": unprefixed}

    docs = writer_then_checker(_es_state("4.8.5", _openinwoner_es("9.2.0", None), _kiss_es("8.19.26")), target)

    assert "# elasticsearch 9.2.0" not in docs[MANIFEST]
    assert "#   sidecar: openinwoner - elasticsearch 9.2.0 (digest pinned)" in docs[MANIFEST]
    assert docs[MANIFEST].count("- name: elasticsearch/elasticsearch") == 1


def test_the_manifest_check_reports_a_wrong_status_word(writer_then_checker, tmp_path: Path):
    """An entry comment the writer would word otherwise is a finding, through the writer's own code."""
    kiss_eck = {"eck-elasticsearch": {"image": image(ELASTICSEARCH, "8.19.26")}}
    baseline_oip = {"image": image("maykinmedia/open-inwoner", "2.0.0"), "eck-elasticsearch": {"version": "9.2.0"}}
    target_oip = {
        "image": image("maykinmedia/open-inwoner", "2.0.0"),
        "eck-elasticsearch": {"version": "9.2.0", "image": f"{ELASTICSEARCH}:9.2.0@sha256:{'b' * 64}"},
    }
    deps = [OPENINWONER, KISS_ECK]
    writer_then_checker(
        {
            "version": "4.8.5",
            "deps": deps,
            "values": {"openinwoner": baseline_oip, "kiss-eck": kiss_eck},
            "files": ELASTICSEARCH_SETTINGS,
        },
        {
            "version": "4.9.0",
            "deps": deps,
            "values": {"openinwoner": target_oip, "kiss-eck": kiss_eck},
            "files": ELASTICSEARCH_SETTINGS,
        },
    )
    manifest = tmp_path / "docs" / MANIFEST
    pinned = "#   sidecar: openinwoner - elasticsearch 9.2.0 (digest pinned)"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(pinned, pinned.replace("pinned", "changed")), encoding="utf-8"
    )

    issues = check_images_manifest_format(
        manifest,
        ManifestCheckContext(
            "4.8.5",
            "4.9.0",
            load_chart_dependencies(tmp_path / "Chart.yaml"),
            load_yaml_mapping(tmp_path / "values.yaml"),
            parse_yaml_mapping(yaml.safe_dump({"openinwoner": baseline_oip, "kiss-eck": kiss_eck}), "baseline"),
            chart_dir=tmp_path,
            baseline_deps=load_chart_dependencies(tmp_path / "Chart.yaml"),
        ),
    )

    wrong = pinned.replace("pinned", "changed")
    assert issues == [f'images-4.9.0.yaml: entry "elasticsearch/elasticsearch" comment "{wrong}" should be "{pinned}"']


def test_the_manifest_check_reports_a_split_entry_without_its_component_prefix(writer_then_checker, tmp_path: Path):
    """The checker's finding for the entry the writer replaces (is_unprefixed_split_entry, shared)."""
    baseline_oip, target_oip = _openinwoner_es("9.2.0", None), _openinwoner_es("9.2.0", "b")
    writer_then_checker(
        _es_state("4.8.5", baseline_oip, _kiss_es("8.19.26")), _es_state("4.9.0", target_oip, _kiss_es("8.19.26"))
    )
    manifest = tmp_path / "docs" / MANIFEST
    pinned = "#   sidecar: openinwoner - elasticsearch 9.2.0 (digest pinned)"
    manifest.write_text(
        manifest.read_text(encoding="utf-8").replace(pinned, "# elasticsearch 9.2.0 (digest pinned)"), encoding="utf-8"
    )

    issues = check_images_manifest_format(
        manifest,
        ManifestCheckContext(
            "4.8.5",
            "4.9.0",
            load_chart_dependencies(tmp_path / "Chart.yaml"),
            load_yaml_mapping(tmp_path / "values.yaml"),
            parse_yaml_mapping(
                yaml.safe_dump({"openinwoner": baseline_oip, "kiss-eck": _kiss_es("8.19.26")}), "baseline"
            ),
            chart_dir=tmp_path,
            baseline_deps=load_chart_dependencies(tmp_path / "Chart.yaml"),
        ),
    )

    assert issues == [
        (
            'images-4.9.0.yaml: Changes item "openinwoner - elasticsearch" — no matching Chart.yaml dependency or'
            " images-manifest entry; start it with the row name, as fix-doc-consistency writes it"
        ),
        'images-4.9.0.yaml: image "openinwoner - elasticsearch" changed vs 4.8.5 but has no entry',
        (
            'images-4.9.0.yaml: entry "elasticsearch/elasticsearch" (one group per component, split_repositories)'
            ' needs a comment starting with its component, e.g. "<component> - <image> <version>"'
        ),
    ]
