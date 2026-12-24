"""lib.upgradedoc -- string normalization, version-cell parsing, name matching, heading identities."""

from types import ModuleType

# --- normalize_version / normalize_name / words_of ---


def test_normalize_version_strips_v_prefix(libupgradedocbasics: ModuleType):
    assert libupgradedocbasics.normalize_version("v0.9.313") == "0.9.313"
    assert libupgradedocbasics.normalize_version("5.4.3") == "5.4.3"
    assert libupgradedocbasics.normalize_version(None) is None


def test_normalize_name_strips_punctuation(libupgradedocbasics: ModuleType):
    assert libupgradedocbasics.normalize_name("ZAC (Zaakafhandelcomponent)") == "zaczaakafhandelcomponent"


def test_words_of_splits_on_non_alnum(libupgradedocbasics: ModuleType):
    assert libupgradedocbasics.words_of("zgw-office-addin-frontend") == ["zgw", "office", "addin", "frontend"]


# --- extract_target_version / extract_source_version ---


def test_extract_versions_arrow_cell(libupgradedocbasics: ModuleType):
    assert libupgradedocbasics.extract_source_version("5.0.2 → 5.4.3") == "5.0.2"
    assert libupgradedocbasics.extract_target_version("5.0.2 → 5.4.3") == "5.4.3"


def test_extract_versions_unchanged_cell(libupgradedocbasics: ModuleType):
    assert libupgradedocbasics.extract_source_version("1.0.297 (unchanged)") == "1.0.297"
    assert libupgradedocbasics.extract_target_version("1.0.297 (unchanged)") == "1.0.297"


def test_extract_versions_backtick_cell(libupgradedocbasics: ModuleType):
    assert libupgradedocbasics.extract_target_version("`0.0.92`") == "0.0.92"


# --- parse_upgrade_doc_rows ---

TABLE = """\
# Upgrade guide

## Component versions (4.9.0 vs 4.8.5)

| Component | App version | Helm chart | Notes |
| --- | --- | --- | --- |
| ZAC (Zaakafhandelcomponent) | 5.0.2 → 5.4.3 | 1.0.297 (unchanged) | ACR mirror only |
| ZGW Office Add-in (frontend + backend) | v0.9.313 → 0.11.0 | 0.0.89 → 0.0.92 | ACR mirror only |
"""


def test_parse_upgrade_doc_rows_parses_all_rows(libupgradedocbasics: ModuleType):
    rows = libupgradedocbasics.parse_upgrade_doc_rows(TABLE)
    assert len(rows) == 2
    assert rows[0]["name"] == "ZAC (Zaakafhandelcomponent)"
    assert rows[0]["app_source"] == "5.0.2"
    assert rows[0]["app"] == "5.4.3"
    assert rows[0]["chart_source"] == "1.0.297"
    assert rows[0]["chart"] == "1.0.297"


def test_parse_upgrade_doc_rows_includes_line_index(libupgradedocbasics: ModuleType):
    rows = libupgradedocbasics.parse_upgrade_doc_rows(TABLE)
    lines = TABLE.splitlines()
    assert (
        lines[rows[0]["line_index"]]
        == "| ZAC (Zaakafhandelcomponent) | 5.0.2 → 5.4.3 | 1.0.297 (unchanged) | ACR mirror only |"
    )


def test_parse_upgrade_doc_rows_skips_header_and_separator(libupgradedocbasics: ModuleType):
    rows = libupgradedocbasics.parse_upgrade_doc_rows(TABLE)
    names = [r["name"] for r in rows]
    assert "Component" not in names
    assert not any(set(n) <= set("-: ") for n in names)


def test_parse_upgrade_doc_rows_no_table_returns_empty(libupgradedocbasics: ModuleType):
    assert libupgradedocbasics.parse_upgrade_doc_rows("# Upgrade guide\n\nJust prose.\n") == []


# --- word_aligned_spans ---


def test_word_aligned_spans_includes_every_contiguous_word_run(libupgradedocbasics: ModuleType):
    spans = libupgradedocbasics.word_aligned_spans("ZGW Office Add-in")
    assert spans == {
        "zgw",
        "zgwoffice",
        "zgwofficeadd",
        "zgwofficeaddin",
        "office",
        "officeadd",
        "officeaddin",
        "add",
        "addin",
        "in",
    }


def test_word_aligned_spans_excludes_mid_word_fragments(libupgradedocbasics: ModuleType):
    """ "mi" (a substring of "admin") never appears as a span: spans concatenate whole words only."""
    spans = libupgradedocbasics.word_aligned_spans("ensurePodiumdAdminUser")
    assert "mi" not in spans
    assert spans == {"ensurepodiumdadminuser"}


# --- match_component: dependencies ---


def test_match_dependency_by_alias(libupgradedocbasics: ModuleType):
    deps = [{"name": "zaakafhandelcomponent", "alias": "zac"}]
    dep = libupgradedocbasics.match_component("ZAC (Zaakafhandelcomponent)", deps, set())
    assert dep["alias"] == "zac"


def test_match_dependency_prefers_longest_match(libupgradedocbasics: ModuleType):
    deps = [{"name": "openzaak"}, {"name": "openzaak-notificaties"}]
    dep = libupgradedocbasics.match_component("OpenZaak Notificaties", deps, set())
    assert dep["name"] == "openzaak-notificaties"


def test_match_dependency_no_match_returns_none(libupgradedocbasics: ModuleType):
    assert libupgradedocbasics.match_component("Totally Unknown Thing", [{"name": "zac"}], set()) is None


def test_match_dependency_short_alias_does_not_match_mid_word(libupgradedocbasics: ModuleType):
    """ "mi" inside "ensurePodiumdAdminUser" must not match without a word boundary."""
    deps = [{"name": "mi-data", "alias": "mi"}]
    assert libupgradedocbasics.match_component("Python (ensurePodiumdAdminUser init image)", deps, set()) is None


# --- match_component ---


def test_match_component_matches_native_bare_name(libupgradedocbasics: ModuleType):
    assert libupgradedocbasics.match_component("frankgateway", [], {"frankgateway"}) == "frankgateway"


def test_match_component_matches_native_with_version_text(libupgradedocbasics: ModuleType):
    assert libupgradedocbasics.match_component("frankgateway 100 → 104", [], {"frankgateway"}) == "frankgateway"


def test_match_component_no_match_returns_none(libupgradedocbasics: ModuleType):
    assert libupgradedocbasics.match_component("Totally Unknown Thing", [], {"frankgateway"}) is None


def test_match_component_does_not_match_native_mid_word(libupgradedocbasics: ModuleType):
    """A native component name inside an unrelated word must not match."""
    assert libupgradedocbasics.match_component("somefrankgatewayfoo", [], {"frankgateway"}) is None


def test_match_component_exact_native_name_beats_a_word_match_on_a_dependency(libupgradedocbasics: ModuleType):
    """A native "kiss-eck" row is not KISS's "kiss" alias."""
    deps = [{"name": "kiss-chart", "alias": "kiss", "version": "3.2.0"}]
    assert libupgradedocbasics.match_component("kiss-eck", deps, {"kiss-eck"}) == "kiss-eck"
    assert libupgradedocbasics.match_component("kiss", deps, {"kiss-eck"}) == deps[0]
    assert libupgradedocbasics.match_component("kiss-eck.eck-kibana.image", deps, {"kiss-eck"}) == "kiss-eck"


def test_match_component_without_an_exact_name_prefers_a_dependency_word_match(libupgradedocbasics: ModuleType):
    """No exact name: the word match keeps checking dependencies before native components."""
    deps = [{"name": "kiss-chart", "alias": "kiss", "version": "3.2.0"}]
    assert libupgradedocbasics.match_component("kiss-eck 8.19.19", deps, {"kiss-eck"}) == deps[0]
    assert libupgradedocbasics.match_component("Frank gateway frankgateway", deps, {"frankgateway"}) == "frankgateway"


def test_match_component_skips_dependencies_for_sidecar_names(libupgradedocbasics: ModuleType):
    deps = [{"name": "redis-operator", "version": "0.27.0"}]
    assert libupgradedocbasics.match_component("redis-operator - redis", deps, set()) is None


def test_match_component_skips_native_components_for_sidecar_names(libupgradedocbasics: ModuleType):
    """A removed "frankgateway - etcd" has no canonical name left, and is not the gateway itself."""
    assert libupgradedocbasics.match_component("frankgateway - etcd", [], {"frankgateway"}) is None


# --- changes_heading_identities ---


def test_changes_heading_identities_single_component(libupgradedocbasics: ModuleType):
    deps = [{"name": "eck-stack", "alias": "kiss-eck", "version": "0.20.0"}]
    idents = libupgradedocbasics.changes_heading_identities(
        "ECK Stack (kiss-eck) 8.19.3 → 8.19.19 (chart 0.19.0 → 0.20.0)", deps, {}
    )
    assert idents == {("dep", "kiss-eck")}


def test_changes_heading_identities_two_real_components(libupgradedocbasics: ModuleType):
    deps = [
        {"name": "eck-operator", "version": "3.5.0"},
        {"name": "eck-stack", "alias": "kiss-eck", "version": "0.20.0"},
    ]
    idents = libupgradedocbasics.changes_heading_identities(
        "ECK Operator 3.4.0 → 3.5.0 + ECK Stack (kiss-eck) 0.19.0 → 0.20.0", deps, {}
    )
    assert idents == {("dep", "eck-operator"), ("dep", "kiss-eck")}


def test_changes_heading_identities_does_not_double_count_an_alias_nested_inside_another(
    libupgradedocbasics: ModuleType,
):
    """Regression: "kiss-eck" contains the word "kiss" (KISS's alias); the heading must resolve to one
    identity, or find_correspondence_gaps flags it as ambiguous."""
    deps = [
        {"name": "kiss", "alias": "KISS", "version": "3.0.0"},
        {"name": "eck-stack", "alias": "kiss-eck", "version": "0.20.0"},
    ]
    idents = libupgradedocbasics.changes_heading_identities(
        "ECK Stack (kiss-eck) 8.19.3 → 8.19.19 (chart 0.19.0 → 0.20.0)", deps, {}
    )
    assert idents == {("dep", "kiss-eck")}


def test_changes_heading_identities_self_referential_sidecar_shape_resolves_to_nothing(libupgradedocbasics: ModuleType):
    """Regression: a "<parent> - <image-basename>" heading matching no real sidecar (e.g. self-referential
    "openbao - openbao") resolves to nothing, not a plain word match on "openbao"."""
    deps = [{"name": "openbao", "version": "0.28.4"}]
    idents = libupgradedocbasics.changes_heading_identities("openbao - openbao 2.5.5 → 2.5.5", deps, {})
    assert idents == set()


def test_changes_heading_identities_real_sidecar_still_resolves_despite_dash(libupgradedocbasics: ModuleType):
    """The " - " guard applies only after match_canonical_sidecar_name failed."""
    canonical_names = {"openbao - postgres": ("openbao", "database", "schemaJob", "image")}
    deps = [{"name": "openbao", "version": "0.28.4"}]
    idents = libupgradedocbasics.changes_heading_identities(
        "openbao - postgres 16-alpine → 16-alpine", deps, canonical_names
    )
    assert idents == {("sidecar", ("openbao", "database", "schemaJob", "image"))}


# --- fenced_line_flags / markdown_headings: the one heading detection ---


def test_fenced_line_flags_covers_tilde_fences_and_multi_line_comments(libupgradedocbasics: ModuleType):
    lines = ["a", "~~~text", "```", "## in tilde fence", "~~~", "<!-- note", "## in comment", "-->", "b", "<!-- x -->"]
    assert libupgradedocbasics.fenced_line_flags(lines) == [
        False,
        True,
        True,  # a backtick line does not close a ~~~ fence
        True,
        True,
        True,
        True,
        True,
        False,
        False,  # a one-line comment hides nothing
    ]


def test_markdown_headings_skip_fences_and_comments_and_drop_closing_marks(libupgradedocbasics: ModuleType):
    text = "# T\n\n```bash\n## not a heading\n```\n\n<!--\n## nor this\n-->\n\n## Checklist ##\n\n### C1. Step\n"
    headings = libupgradedocbasics.markdown_headings(text)
    assert [(h.line, h.marks, h.text) for h in headings] == [
        (0, "#", "T"),
        (10, "##", "Checklist"),
        (12, "###", "C1. Step"),
    ]
    assert libupgradedocbasics.markdown_headings(text.splitlines(keepends=True)) == headings


def test_parse_upgrade_doc_rows_ignores_a_fenced_heading_inside_the_table_section(libupgradedocbasics: ModuleType):
    text = f"{TABLE}\n```bash\n## x\n```\n\n| Late | 1 → 2 | - | - |\n"
    assert [r["name"] for r in libupgradedocbasics.parse_upgrade_doc_rows(text)][-1] == "Late"
