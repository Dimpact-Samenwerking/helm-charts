"""lib.image.version tests; registry_tag_exists is monkeypatched."""

import io
import tarfile

from pathlib import Path
from types import ModuleType

import pytest
import yaml

from tests.fixture_data import SHA256_A
from tests.fixture_data import SHA256_B
from tests.fixture_data import SHA256_C
from tests.fixture_data import write_chart_dependencies


def _pins(libimageversion: ModuleType, tmp_path: Path, lines: list[str]) -> list[dict[str, object]]:
    """version_digest_pins of `lines` as values.yaml, in a chart without Chart.yaml or settings."""
    return libimageversion.version_digest_pins(tmp_path, "\n".join(lines), [])


def _vendor_zac(chart_dir: Path, values: dict[str, object]) -> None:
    """A Chart.yaml with the zac dependency and its vendored chart holding `values`."""
    write_chart_dependencies(
        chart_dir / "Chart.yaml", [{"name": "zaakafhandelcomponent", "alias": "zac", "version": "1.0.0"}]
    )
    (chart_dir / "charts").mkdir()
    data = yaml.safe_dump(values).encode("utf-8")
    with tarfile.open(chart_dir / "charts" / "zaakafhandelcomponent-1.0.0.tgz", "w:gz") as tar:
        info = tarfile.TarInfo(name="zaakafhandelcomponent/values.yaml")
        info.size = len(data)
        tar.addfile(info, io.BytesIO(data))


def write_values(tmp_path: Path, text):
    path = tmp_path / "values.yaml"
    path.write_text(text, encoding="utf-8")
    return path


# --- image_basename ---


def test_image_basename_multi_segment(libimageversion: ModuleType):
    assert libimageversion.image_basename("ghcr.io/platform-autorisatie-beheer-component/pabc-api") == "pabc-api"


def test_image_basename_two_segment(libimageversion: ModuleType):
    assert libimageversion.image_basename("curlimages/curl") == "curl"


def test_image_basename_bare(libimageversion: ModuleType):
    assert libimageversion.image_basename("python") == "python"


def test_image_basename_trailing_slash(libimageversion: ModuleType):
    assert libimageversion.image_basename("curlimages/curl/") == "curl"


# --- find_matches ---


def test_find_matches_single_pin(libimageversion: ModuleType):
    lines = [
        "a:",
        "  image:",
        "    repository: curlimages/curl",
        f'    tag: "8.21.0@{SHA256_A}"',
    ]
    matches = libimageversion.find_matches(lines, "curl")
    assert len(matches) == 1
    assert matches[0]["line"] == 4


def test_find_matches_multiple_locations(libimageversion: ModuleType):
    lines = [
        "a:",
        "  image:",
        "    repository: curlimages/curl",
        f'    tag: "8.21.0@{SHA256_A}"',
        "b:",
        "  sub:",
        "    image:",
        "      repository: curlimages/curl",
        f'      tag: "8.21.0@{SHA256_A}"',
    ]
    matches = libimageversion.find_matches(lines, "curl")
    assert [m["line"] for m in matches] == [4, 9]


def test_find_matches_ignores_different_basename(libimageversion: ModuleType):
    lines = [
        "a:",
        "  image:",
        "    repository: org/repo-a",
        f'    tag: "1.0.0@{SHA256_A}"',
    ]
    assert libimageversion.find_matches(lines, "curl") == []


def test_find_matches_ignores_unresolved_repository(libimageversion: ModuleType):
    """A pin without its own "repository:" has no basename to match on."""
    lines = [
        "openzaak:",
        "  image:",
        f'    tag: "1.29.3@{SHA256_A}"',
    ]
    assert libimageversion.find_matches(lines, "openzaak") == []


# --- resolve_key_scope ---


def test_resolve_key_scope_accepts_alias(libimageversion: ModuleType):
    dep = {"name": "kiss-chart", "alias": "kiss", "version": "3.1.1"}
    assert libimageversion.resolve_key_scope("kiss", [dep]) == "kiss"


def test_resolve_key_scope_accepts_real_name_translates_to_alias(libimageversion: ModuleType):
    """The Chart.yaml name is accepted like the alias, as update-component-version does."""
    dep = {"name": "kiss-chart", "alias": "kiss", "version": "3.1.1"}
    assert libimageversion.resolve_key_scope("kiss-chart", [dep]) == "kiss"


def test_resolve_key_scope_dependency_with_no_alias_untouched(libimageversion: ModuleType):
    dep = {"name": "keycloak-operator", "version": "1.13.0"}
    assert libimageversion.resolve_key_scope("keycloak-operator", [dep]) == "keycloak-operator"


def test_resolve_key_scope_multiple_passes_through_unchanged(libimageversion: ModuleType):
    dep = {"name": "kiss-chart", "alias": "kiss", "version": "3.1.1"}
    assert libimageversion.resolve_key_scope(libimageversion.MULTIPLE_KEY, [dep]) == libimageversion.MULTIPLE_KEY


def test_resolve_key_scope_no_matching_dependency_passes_through_unchanged(libimageversion: ModuleType):
    """Native components and typos pass through; resolve_scoped_matches reports them."""
    dep = {"name": "kiss-chart", "alias": "kiss", "version": "3.1.1"}
    assert libimageversion.resolve_key_scope("frankgateway", [dep]) == "frankgateway"


# --- resolve_scoped_matches ---


def test_resolve_scoped_matches_multiple_key_translates_to_global_scope(libimageversion: ModuleType, tmp_path: Path):
    """MULTIPLE_KEY (release-table.csv's shared base image) resolves to global.images."""
    lines = [
        "global:",
        "  images:",
        "    curl:",
        "      repository: curlimages/curl",
        f'      tag: "8.21.0@{SHA256_A}"',
    ]
    matches = libimageversion.resolve_scoped_matches(
        _pins(libimageversion, tmp_path, lines), libimageversion.MULTIPLE_KEY, "curl"
    )
    assert [m["line"] for m in matches] == [5]


def test_resolve_scoped_matches_ignores_case_of_key_and_basename(libimageversion: ModuleType, tmp_path: Path) -> None:
    lines = [
        "global:",
        "  images:",
        "    curl:",
        "      repository: curlimages/curl",
        f'      tag: "8.21.0@{SHA256_A}"',
        "zac:",
        "  image:",
        "    repository: ghcr.io/infonl/zaakafhandelcomponent",
        f'    tag: "5.0.2@{SHA256_B}"',
    ]
    assert [
        m["line"]
        for m in libimageversion.resolve_scoped_matches(_pins(libimageversion, tmp_path, lines), "multiple", "CURL")
    ] == [5]
    assert [
        m["line"]
        for m in libimageversion.resolve_scoped_matches(
            _pins(libimageversion, tmp_path, lines), "ZAC", "ZaakAfhandelComponent"
        )
    ] == [9]


def test_resolve_key_scope_ignores_case(libimageversion: ModuleType) -> None:
    dep = {"name": "kiss-chart", "alias": "kiss", "version": "3.1.1"}
    assert libimageversion.resolve_key_scope("KISS-Chart", [dep]) == "kiss"
    assert libimageversion.resolve_key_scope("multiple", [dep]) == libimageversion.MULTIPLE_KEY


def test_resolve_scoped_matches_no_match_under_key_raises(libimageversion: ModuleType, tmp_path: Path):
    lines = [
        "a:",
        "  image:",
        "    repository: curlimages/curl",
        f'    tag: "8.21.0@{SHA256_A}"',
    ]
    with pytest.raises(SystemExit, match="no image pin with image basename 'curl' found under 'b'"):
        libimageversion.resolve_scoped_matches(_pins(libimageversion, tmp_path, lines), "b", "curl")


def test_resolve_scoped_matches_ambiguous_repository_under_key_raises(libimageversion: ModuleType, tmp_path: Path):
    """Two repositories with the same basename under one key is an error, never a guess."""
    lines = [
        "a:",
        "  image:",
        "    repository: org-one/curl",
        f'    tag: "1.0.0@{SHA256_A}"',
        "  sidecar:",
        "    image:",
        "      repository: org-two/curl",
        f'      tag: "1.0.0@{SHA256_A}"',
    ]
    with pytest.raises(SystemExit, match="'curl' under 'a' is not unique"):
        libimageversion.resolve_scoped_matches(_pins(libimageversion, tmp_path, lines), "a", "curl")


# --- check_basename_version ---


def test_check_basename_version_reports_found(
    libimageversion: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    lines = [
        "pabc:",
        "  image:",
        "    repository: ghcr.io/platform-autorisatie-beheer-component/pabc-api",
        f'    tag: "1.1.1@{SHA256_A}"',
    ]
    monkeypatch.setattr("lib.registry.registry_tag_exists", lambda host, repo, tag: (True, SHA256_B))

    results = libimageversion.check_basename_version(
        _pins(libimageversion, tmp_path, lines), "pabc", "pabc-api", "1.1.2"
    )

    assert results == [
        {
            "repository": "ghcr.io/platform-autorisatie-beheer-component/pabc-api",
            "host": "ghcr.io",
            "repo_path": "platform-autorisatie-beheer-component/pabc-api",
            "tag": "1.1.2",
            "exists": True,
            "digest": SHA256_B,
        }
    ]


def test_check_basename_version_reports_missing(
    libimageversion: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    lines = [
        "pabc:",
        "  image:",
        "    repository: ghcr.io/platform-autorisatie-beheer-component/pabc-api",
        f'    tag: "1.1.1@{SHA256_A}"',
    ]
    monkeypatch.setattr("lib.registry.registry_tag_exists", lambda host, repo, tag: (False, None))

    results = libimageversion.check_basename_version(
        _pins(libimageversion, tmp_path, lines), "pabc", "pabc-api", "9.9.9"
    )

    assert results[0]["exists"] is False
    assert results[0]["digest"] is None


def test_check_basename_version_dedupes_shared_repository(
    libimageversion: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """The same repository pinned twice needs only one registry lookup."""
    lines = [
        "global:",
        "  a:",
        "    image:",
        "      repository: curlimages/curl",
        f'      tag: "8.21.0@{SHA256_A}"',
        "  b:",
        "    sub:",
        "      image:",
        "        repository: curlimages/curl",
        f'        tag: "8.21.0@{SHA256_A}"',
    ]
    calls = []

    def fake_registry_tag_exists(host, repo, tag):
        calls.append((host, repo, tag))
        return True, SHA256_B

    monkeypatch.setattr("lib.registry.registry_tag_exists", fake_registry_tag_exists)

    results = libimageversion.check_basename_version(
        _pins(libimageversion, tmp_path, lines), libimageversion.MULTIPLE_KEY, "curl", "8.22.0"
    )

    assert len(results) == 1
    assert len(calls) == 1


def test_check_basename_version_no_match_raises(libimageversion: ModuleType):
    with pytest.raises(SystemExit, match="no image pin with image basename 'curl' found under 'a'"):
        libimageversion.check_basename_version([], "a", "curl", "8.22.0")


# --- update_image_version ---


def test_update_image_version_single_match(
    libimageversion: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    values_path = write_values(
        tmp_path,
        (
            "pabc:\n"
            "  image:\n"
            "    repository: ghcr.io/platform-autorisatie-beheer-component/pabc-api\n"
            f'    tag: "1.1.1@sha256:{"a" * 64}"\n'
        ),
    )
    monkeypatch.setattr("lib.registry.registry_tag_exists", lambda host, repo, tag: (True, SHA256_B))
    changes = libimageversion.update_image_version(values_path, "pabc", "pabc-api", "1.1.2")
    assert len(changes) == 1
    assert changes[0] == {
        "line": 4,
        "repository": "ghcr.io/platform-autorisatie-beheer-component/pabc-api",
        "old_version": "1.1.1",
        "old_digest": SHA256_A,
        "new_version": "1.1.2",
        "new_digest": SHA256_B,
        "reference": None,
    }
    assert f'tag: "1.1.2@sha256:{"b" * 64}"' in values_path.read_text(encoding="utf-8")


def test_update_image_version_updates_all_shared_occurrences(
    libimageversion: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Both pins of a shared repository update, with one registry lookup."""
    values_path = write_values(
        tmp_path,
        (
            "global:\n"
            "  images:\n"
            "    curl: &curlImage\n"
            "      repository: curlimages/curl\n"
            f'      tag: "8.21.0@sha256:{"a" * 64}"\n'
            "  kiss:\n"
            "    indexTemplateImage:\n"
            "      repository: curlimages/curl\n"
            f'      tag: "8.21.0@sha256:{"a" * 64}"\n'
        ),
    )
    calls = []

    def fake_registry_tag_exists(host, repo, tag):
        calls.append((host, repo, tag))
        return True, SHA256_C

    monkeypatch.setattr("lib.registry.registry_tag_exists", fake_registry_tag_exists)
    changes = libimageversion.update_image_version(values_path, libimageversion.MULTIPLE_KEY, "curl", "8.22.0")
    assert [c["line"] for c in changes] == [5, 9]
    assert len(calls) == 1  # deduped: same repository, one lookup
    text = values_path.read_text(encoding="utf-8")
    assert text.count(f"8.22.0@sha256:{'c' * 64}") == 2


def test_update_image_version_no_match_raises(libimageversion: ModuleType, tmp_path: Path):
    values_path = write_values(tmp_path, f'a:\n  image:\n    repository: org/repo\n    tag: "1.0.0@{SHA256_A}"\n')
    with pytest.raises(SystemExit, match="no image pin with image basename 'curl' found under 'a'"):
        libimageversion.update_image_version(values_path, "a", "curl", "8.22.0")


def test_update_image_version_already_at_target_is_noop(
    libimageversion: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    values_path = write_values(
        tmp_path,
        (
            "pabc:\n"
            "  image:\n"
            "    repository: ghcr.io/platform-autorisatie-beheer-component/pabc-api\n"
            f'    tag: "1.1.2@sha256:{"a" * 64}"\n'
        ),
    )

    def fail_if_called(*a, **kw):
        msg = "registry should not be queried when nothing needs updating"
        raise AssertionError(msg)

    monkeypatch.setattr("lib.registry.registry_tag_exists", fail_if_called)
    original = values_path.read_text(encoding="utf-8")
    changes = libimageversion.update_image_version(values_path, "pabc", "pabc-api", "1.1.2")
    assert changes == []
    assert values_path.read_text(encoding="utf-8") == original


def test_update_image_version_only_updates_stale_occurrence(
    libimageversion: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """Only the occurrence not yet at the target version is rewritten."""
    values_path = write_values(
        tmp_path,
        (
            "global:\n"
            "  a:\n"
            "    image:\n"
            "      repository: curlimages/curl\n"
            f'      tag: "8.22.0@sha256:{"a" * 64}"\n'
            "  b:\n"
            "    image:\n"
            "      repository: curlimages/curl\n"
            f'      tag: "8.21.0@sha256:{"a" * 64}"\n'
        ),
    )
    monkeypatch.setattr("lib.registry.registry_tag_exists", lambda host, repo, tag: (True, SHA256_C))
    changes = libimageversion.update_image_version(values_path, libimageversion.MULTIPLE_KEY, "curl", "8.22.0")
    assert [c["line"] for c in changes] == [9]


def test_update_image_version_raises_when_version_missing_upstream(
    libimageversion: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    values_path = write_values(
        tmp_path,
        (
            "pabc:\n"
            "  image:\n"
            "    repository: ghcr.io/platform-autorisatie-beheer-component/pabc-api\n"
            f'    tag: "1.1.1@sha256:{"a" * 64}"\n'
        ),
    )
    monkeypatch.setattr("lib.registry.registry_tag_exists", lambda host, repo, tag: (False, None))
    original = values_path.read_text(encoding="utf-8")
    with pytest.raises(SystemExit, match="not found upstream"):
        libimageversion.update_image_version(values_path, "pabc", "pabc-api", "9.9.9")
    assert values_path.read_text(encoding="utf-8") == original  # nothing written on failure


def test_update_image_version_ambiguous_repositories_under_key_raises(
    libimageversion: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """An ambiguous basename is rejected before any registry lookup or write."""
    values_path = write_values(
        tmp_path,
        (
            "a:\n"
            "  image:\n"
            "    repository: org-one/curl\n"
            f'    tag: "1.0.0@sha256:{"a" * 64}"\n'
            "  sidecar:\n"
            "    image:\n"
            "      repository: org-two/curl\n"
            f'      tag: "1.0.0@sha256:{"a" * 64}"\n'
        ),
    )

    def fail_if_called(*a, **kw):
        msg = "registry should not be queried when the image isn't identified uniquely"
        raise AssertionError(msg)

    monkeypatch.setattr("lib.registry.registry_tag_exists", fail_if_called)
    original = values_path.read_text(encoding="utf-8")
    with pytest.raises(SystemExit, match="'curl' under 'a' is not unique"):
        libimageversion.update_image_version(values_path, "a", "curl", "2.0.0")
    assert values_path.read_text(encoding="utf-8") == original


# --- basenames_under_scope ---


def test_basenames_under_scope_finds_nested_pins(libimageversion: ModuleType, tmp_path: Path):
    values_path = write_values(
        tmp_path,
        f"""\
zac:
  image:
    repository: ghcr.io/infonl/zaakafhandelcomponent
    tag: "5.0.0@sha256:{"a" * 64}"
  solr-operator:
    image:
      repository: apache/solr-operator
      tag: "0.9.1@sha256:{"b" * 64}"
""",
    )
    lines = values_path.read_text(encoding="utf-8").splitlines()
    available = libimageversion.basenames_under_scope(lines, "zac")
    assert set(available) == {"zaakafhandelcomponent", "solr-operator"}


def test_basenames_under_scope_ignores_other_components(libimageversion: ModuleType, tmp_path: Path):
    values_path = write_values(
        tmp_path,
        f"""\
zac:
  image:
    repository: ghcr.io/infonl/zaakafhandelcomponent
    tag: "5.0.0@sha256:{"a" * 64}"
openzaak:
  image:
    repository: openzaak/open-zaak
    tag: "1.0.0@sha256:{"b" * 64}"
""",
    )
    lines = values_path.read_text(encoding="utf-8").splitlines()
    assert set(libimageversion.basenames_under_scope(lines, "zac")) == {"zaakafhandelcomponent"}


# --- basenames_under_scope_any_tag / find_matches_any_tag ---
# Only for verify-release-table-with-podiumd: old baselines have bare (undigested) tags.


def test_basenames_under_scope_any_tag_finds_bare_tag_pin(libimageversion: ModuleType, tmp_path: Path):
    """A bare-tag pin (as in the 4.8.5 baseline) is found here but not by basenames_under_scope."""
    values_path = write_values(
        tmp_path,
        """\
zaakbrug:
  image:
    repository: wearefrank/zaakbrug
    tag: "1.26.15"
""",
    )
    lines = values_path.read_text(encoding="utf-8").splitlines()
    assert libimageversion.basenames_under_scope(lines, "zaakbrug") == {}
    available = libimageversion.basenames_under_scope_any_tag(lines, "zaakbrug")
    assert set(available) == {"zaakbrug"}
    assert available["zaakbrug"][0]["version"] == "1.26.15"
    assert available["zaakbrug"][0]["digest"] is None


def test_basenames_under_scope_any_tag_still_finds_digest_pinned_pins(libimageversion: ModuleType, tmp_path: Path):
    values_path = write_values(
        tmp_path,
        f"""\
zac:
  image:
    repository: ghcr.io/infonl/zaakafhandelcomponent
    tag: "5.0.0@sha256:{"a" * 64}"
""",
    )
    lines = values_path.read_text(encoding="utf-8").splitlines()
    available = libimageversion.basenames_under_scope_any_tag(lines, "zac")
    assert available["zaakafhandelcomponent"][0]["version"] == "5.0.0"
    assert available["zaakafhandelcomponent"][0]["digest"] == "a" * 64


def test_find_matches_any_tag_finds_bare_tag_pin(libimageversion: ModuleType, tmp_path: Path):
    values_path = write_values(
        tmp_path,
        """\
pabc:
  image:
    repository: acrprodmgmt.azurecr.io/platform-autorisatie-beheer-component/pabc-api
    tag: 1.1.0
""",
    )
    lines = values_path.read_text(encoding="utf-8").splitlines()
    assert libimageversion.find_matches(lines, "pabc-api") == []
    matches = libimageversion.find_matches_any_tag(lines, "pabc-api")
    assert [(m["version"], m["digest"]) for m in matches] == [("1.1.0", None)]


# --- scoped_basename_repository ---
# Used by check_images_source to cross-check the baseline's unscoped fallback.


def test_repository_for_basename_in_scope_uses_scoped_hit(libimageversion: ModuleType, tmp_path: Path):
    values_path = write_values(
        tmp_path,
        """\
global:
  images:
    redis:
      repository: redis
      tag: "8.0@sha256:"""
        + "a" * 64
        + '"\n',
    )
    lines = values_path.read_text(encoding="utf-8").splitlines()
    assert libimageversion.scoped_basename_repository(lines, "global", "redis") == "redis"


def test_repository_for_basename_in_scope_falls_back_to_unscoped(libimageversion: ModuleType, tmp_path: Path):
    """With no scoped hit (keycloak-config-cli lives under "keycloak"), a unique unscoped hit is used."""
    values_path = write_values(
        tmp_path,
        """\
keycloak:
  keycloakConfigCli:
    image:
      repository: adorsys/keycloak-config-cli
      tag: "6.5.1-26@sha256:"""
        + "c" * 64
        + '"\n',
    )
    lines = values_path.read_text(encoding="utf-8").splitlines()
    assert (
        libimageversion.scoped_basename_repository(lines, "keycloak-operator", "keycloak-config-cli")
        == "adorsys/keycloak-config-cli"
    )


def test_repository_for_basename_in_scope_none_when_nothing_resolves(libimageversion: ModuleType):
    assert libimageversion.scoped_basename_repository([], "keycloak-operator", "keycloak-config-cli") is None


def test_repository_for_basename_in_scope_none_when_ambiguous(libimageversion: ModuleType, tmp_path: Path):
    """Ambiguous unscoped hits return None rather than a guess."""
    values_path = write_values(
        tmp_path,
        f"""\
a:
  image:
    repository: some/redis
    tag: "1.0.0@{SHA256_A}"

b:
  image:
    repository: other/redis
    tag: "2.0.0@{SHA256_B}"
""",
    )
    lines = values_path.read_text(encoding="utf-8").splitlines()
    assert libimageversion.scoped_basename_repository(lines, "nowhere", "redis") is None


def test_basenames_under_scope_ignores_scope_key_case(libimageversion: ModuleType) -> None:
    """Scope matching ignores case, the same as resolve_scoped_matches."""
    lines = ["zac:", "  image:", "    repository: ghcr.io/infonl/zac", f'    tag: "1.0@{SHA256_A}"']
    assert list(libimageversion.basenames_under_scope(lines, "ZAC")) == ["zac"]
    assert list(libimageversion.basenames_under_scope_any_tag(lines, "Zac")) == ["zac"]


def test_update_image_version_rewrites_the_reference_comment(
    libimageversion: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """A pin's "# host/repo:tag@sha256:..." reference comment is updated with it; its repository is the
    vendored chart's default."""
    _vendor_zac(tmp_path, {"office_converter": {"image": {"repository": "gotenberg/gotenberg"}}})
    values_path = write_values(
        tmp_path,
        (
            "zac:\n"
            "  office_converter:\n"
            f"    # gotenberg/gotenberg:8.37.0@sha256:{'a' * 64}\n"
            "    image:\n"
            "      # repository: gotenberg/gotenberg\n"
            f'      tag: "8.37.0@sha256:{"a" * 64}"\n'
        ),
    )
    monkeypatch.setattr("lib.registry.registry_tag_exists", lambda host, repo, tag: (True, SHA256_B))
    changes = libimageversion.update_image_version(values_path, "zac", "gotenberg", "8.38.1")
    assert len(changes) == 1
    text = values_path.read_text(encoding="utf-8")
    assert f"    # gotenberg/gotenberg:8.38.1@sha256:{'b' * 64}\n" in text
    assert f'tag: "8.38.1@sha256:{"b" * 64}"' in text
    assert "8.37.0" not in text


def test_update_image_version_keeps_a_digestless_reference_comment_digestless(
    libimageversion: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    values_path = write_values(
        tmp_path,
        (
            "zac:\n"
            "  opa:\n"
            "    # openpolicyagent/opa:1.21.1-static\n"
            "    image:\n"
            f'      tag: "1.21.1-static@sha256:{"a" * 64}"\n'
        ),
    )
    _vendor_zac(tmp_path, {"opa": {"image": {"repository": "openpolicyagent/opa"}}})
    monkeypatch.setattr("lib.registry.registry_tag_exists", lambda host, repo, tag: (True, SHA256_B))
    libimageversion.update_image_version(values_path, "zac", "opa", "1.21.3-static")
    assert "    # openpolicyagent/opa:1.21.3-static\n" in values_path.read_text(encoding="utf-8")


def test_update_image_version_rewrites_a_registered_image_reference_string(
    libimageversion: ModuleType, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    """A registered image reference string (image_references) gets the new tag and digest; its repository,
    here an ACR mirror, stays as written."""
    (tmp_path / "etc").mkdir()
    (tmp_path / "etc" / "settings.yaml").write_text(
        "component_resolution:\n"
        '  image_references: {"openinwoner.eck-elasticsearch.image": "openinwoner.eck-elasticsearch.version"}\n',
        encoding="utf-8",
    )
    values_path = write_values(
        tmp_path,
        (
            "openinwoner:\n"
            "  eck-elasticsearch:\n"
            '    version: "9.2.0"\n'
            f'    image: "acr.example.io/elasticsearch/elasticsearch:9.2.0@sha256:{"a" * 64}"\n'
        ),
    )
    monkeypatch.setattr("lib.registry.registry_tag_exists", lambda host, repo, tag: (True, SHA256_B))

    changes = libimageversion.update_image_version(values_path, "openinwoner", "elasticsearch", "9.2.1")

    assert [(change["line"], change["reference"]) for change in changes] == [
        (4, "acr.example.io/elasticsearch/elasticsearch")
    ]
    text = values_path.read_text(encoding="utf-8")
    assert f'    image: "acr.example.io/elasticsearch/elasticsearch:9.2.1@sha256:{"b" * 64}"\n' in text
