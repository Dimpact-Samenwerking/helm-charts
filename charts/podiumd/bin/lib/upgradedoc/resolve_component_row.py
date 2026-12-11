"""Build one Component-versions-table row for a dependency, native component or sidecar."""

import re

from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path
from typing import Literal
from typing import NamedTuple
from typing import TypedDict

from lib.chart.chart_state import BaselineState
from lib.chart.chart_state import ComponentState
from lib.chart.chart_yaml import ChartDependency
from lib.chart.historical_baselines import BaselineLookup
from lib.chart.historical_baselines import historical_path_app_version
from lib.chart.historical_baselines import sidecar_baseline_version
from lib.chart.pull_and_subchart_resolution import DigestChange
from lib.chart.pull_and_subchart_resolution import path_digest_change
from lib.chart.registered_paths import component_chart_versions
from lib.chart.registered_paths import is_primary_rel_path
from lib.chart.registered_paths import native_components
from lib.chart.registered_paths import pin_paths_for
from lib.chart.values_tree_primitives import ValuesPath
from lib.chart.values_tree_primitives import dep_for_values_key
from lib.chart.values_tree_primitives import text_at
from lib.chart.values_tree_primitives import values_key_of
from lib.chart.values_tree_primitives import version_of
from lib.upgradedoc.app_version_and_image_paths import actual_app_version
from lib.upgradedoc.app_version_and_image_paths import pinned_app_path
from lib.upgradedoc.chart_image_index import ChartImageIndex
from lib.upgradedoc.chart_image_index import StateImageIndexes
from lib.upgradedoc.string_and_parsing_basics import match_component
from lib.upgradedoc.string_and_parsing_basics import normalize_version
from lib.yaml_types import YamlMapping


class UnmatchedRow(TypedDict):
    """resolve_component_row's result for a row it cannot place."""

    kind: Literal["unmatched"]


class ResolvedRow(TypedDict):
    """resolve_component_row's result for a matched row."""

    kind: Literal["sidecar", "dependency", "native"]
    dep: ChartDependency | None
    sidecar_path: tuple[str, ...] | None
    # The pin the target app version is read from; None when it comes from the chart's appVersion.
    image_path: tuple[str, ...] | None
    values_key: str
    top_level_key: str
    target_chart: str | None
    target_app: str | None
    baseline_resolved: bool | None
    baseline_chart: str | None
    baseline_app: str | None


@dataclass
class ResolutionContext:
    """resolve_component_row's caller-varying inputs besides the row itself.

    `baseline.deps` None skips baseline resolution: `baseline_resolved` then stays None,
    distinguishing "not requested" from "requested but unresolvable" (False)."""

    chart_dir: Path | None
    target: ComponentState
    baseline: BaselineState
    upgrade_docs_baseline: str | None = None

    @cached_property
    def image_indexes(self) -> StateImageIndexes:
        """The target's and the baseline values' ChartImageIndex, built once per context: their maps are costly."""
        return StateImageIndexes.build(self.chart_dir, self.target.deps, self.target.values, self.baseline.values)

    @property
    def target_index(self) -> ChartImageIndex:
        """image_indexes.target."""
        return self.image_indexes.target


def strip_chart_clause(heading: str):
    """The heading without its "(chart ...)" clause, which repeats the app side's version markers."""
    return re.sub(r"\s*\(chart[^)]*\)", "", heading)


def heading_has_app_version(heading: str):
    """Whether a "### ..." Changes heading shows an app-version pair.

    The app version follows the name as "<old> → <new>", "<new> (unchanged)" or "<new> (new)".
    The "(chart ...)" clause uses the same markers for the chart side, so it is stripped first:
    "openbao v2.5.5 (new) (chart 0.28.4, unchanged)". A chart-only stub heading
    ("### openbao 0.28.4") has none of the markers."""
    without_chart_clause = strip_chart_clause(heading)
    return (
        "→" in without_chart_clause
        or "->" in without_chart_clause
        or "(new)" in without_chart_clause
        or "(unchanged)" in without_chart_clause
    )


def sidecar_tag(index: ChartImageIndex, sidecar_path: ValuesPath):
    """The version pinned at a sidecar's values-tree path (which ends in the real image key), in `index`.

    Not actual_app_version: its fallback appends ".image.tag", which picks the wrong image
    when the key isn't "image" (keycloak-operator's job pins both "image" and "initImage")."""
    tag = index.paths.get(sidecar_path)
    return version_of(tag) if tag else None


@dataclass
class RowMatch:
    """Which kind of component a row identifies; at most one of the first three fields is not None.

    native_image is set with native_key when the row names one of the native's
    primary images by values path (an images-manifest "# Changes:" item such as
    "kiss-eck.eck-kibana.image"): its versions are that image's, not the first pin's."""

    sidecar_path: tuple[str, ...] | None
    dep: ChartDependency | None
    native_key: str | None
    native_image: tuple[str, ...] | None = None


def _match_row(
    row_name: str, chart_dir: Path | None, canonical_names: Mapping[str, ValuesPath], deps: list[ChartDependency]
):
    """RowMatch for row_name."""
    sidecar_path = canonical_names.get(row_name)
    if sidecar_path is not None:
        return RowMatch(sidecar_path, None, None)
    component = match_component(row_name, deps, native_components(chart_dir))
    if isinstance(component, str):
        path = tuple(row_name.split("."))
        names_subpath = path[0] == component and len(path) > 1
        is_image = names_subpath and is_primary_rel_path(component, ".".join(path[1:]), chart_dir)
        return RowMatch(None, None, component, path if is_image else None)
    return RowMatch(None, component, None)


def _target_result(resolution: ResolutionContext, match: RowMatch) -> ResolvedRow:
    """resolve_component_row's result with target fields resolved and baseline fields None."""
    chart_dir, values, index = resolution.chart_dir, resolution.target.values, resolution.target_index
    if match.sidecar_path is not None:
        row = _empty_row(match, "sidecar", ".".join(match.sidecar_path))
        row["top_level_key"] = match.sidecar_path[0]
        row["image_path"] = match.sidecar_path
        row["target_app"] = sidecar_tag(index, match.sidecar_path)
        return row
    if match.dep is not None:
        values_key = values_key_of(match.dep)
        row = _empty_row(match, "dependency", values_key)
        row["image_path"] = pinned_app_path(values, values_key, match.dep["name"], chart_dir)
        row["target_chart"] = str(match.dep["version"])
        row["target_app"] = actual_app_version(
            values, values_key, match.dep["name"], chart_dir=chart_dir, dep=match.dep
        )
        return row
    # Native component: no chart version; its own top-level key is also its image key.
    native_key = match.native_key
    if native_key is None:
        msg = "an unmatched row has no target result"
        raise ValueError(msg)
    row = _empty_row(match, "native", native_key)
    if match.native_image is None:
        row["image_path"] = pinned_app_path(values, native_key, native_key, chart_dir)
        row["target_app"] = actual_app_version(values, native_key, native_key, chart_dir)
    else:
        row["image_path"] = match.native_image
        row["target_app"] = sidecar_tag(index, match.native_image)
    return row


def _empty_row(match: RowMatch, kind: Literal["sidecar", "dependency", "native"], values_key: str) -> ResolvedRow:
    """A ResolvedRow of `kind` for `match` with only its keys set."""
    return {
        "kind": kind,
        "dep": match.dep,
        "sidecar_path": match.sidecar_path,
        "image_path": None,
        "values_key": values_key,
        "top_level_key": values_key,
        "target_chart": None,
        "target_app": None,
        "baseline_resolved": None,
        "baseline_chart": None,
        "baseline_app": None,
    }


def _sidecar_baseline_app(resolution: ResolutionContext, sidecar_path: tuple[str, ...]) -> str | None:
    """A sidecar's baseline app version (sidecar_baseline_version)."""
    chart_dir, deps, values = resolution.chart_dir, resolution.target.deps, resolution.target.values
    baseline = resolution.image_indexes.baseline_values
    return sidecar_baseline_version(
        BaselineLookup(chart_dir, deps, values, resolution.baseline.values, baseline.paths, baseline.repo_groups),
        sidecar_path,
        resolution.upgrade_docs_baseline,
    )


def _historical_dependency_app(resolution: ResolutionContext, values_key: str, chart_name: str) -> str | None:
    """A dependency's or native component's app version from past images-<version>.yaml manifests, or None."""
    chart_dir, deps, values = resolution.chart_dir, resolution.target.deps, resolution.target.values
    for pin in pin_paths_for(chart_name, chart_dir):
        app = historical_path_app_version(
            chart_dir, deps, values, (values_key, *tuple(pin.path.split("."))), resolution.upgrade_docs_baseline
        )
        if app is not None:
            return app
    return None


def _dependency_baseline_result(resolution: ResolutionContext, values_key: str, dep: ChartDependency):
    """(baseline_resolved, baseline_chart, baseline_app) for a dependency.

    baseline_resolved is whether the Chart.yaml dependency existed at the baseline ref.
    A dependency new since then still gets a baseline_app when its image is in a
    past images-<version>.yaml manifest: the image may predate the dependency."""
    baseline_dep = dep_for_values_key(resolution.baseline.deps or [], values_key)
    if baseline_dep is None:
        return False, None, _historical_dependency_app(resolution, values_key, dep["name"])
    baseline_chart = str(baseline_dep["version"])
    chart_dir = resolution.chart_dir
    baseline_values = resolution.baseline.values
    # The dependency existed at the baseline but its values.yaml image block may not have
    # (brppersonenmock), so fall back to past images-<version>.yaml manifests too.
    # Use the baseline's chart name: a chart renamed under the same alias
    # (openobject -> objecten) registers image paths under its old name.
    # With chart_dir and the baseline dep, a blank baseline tag resolves to that chart's
    # vendored appVersion (openbao's server.image.tag in 4.9.2).
    baseline_app = actual_app_version(baseline_values, values_key, baseline_dep["name"], chart_dir, baseline_dep)
    if baseline_app is None and baseline_values:
        baseline_app = _historical_dependency_app(resolution, values_key, baseline_dep["name"])
    return True, baseline_chart, baseline_app


def _native_baseline_app(resolution: ResolutionContext, native_key: str):
    """A native component's baseline app version (no dependency to check existence against)."""
    baseline_values = resolution.baseline.values
    baseline_app = actual_app_version(baseline_values, native_key, native_key, resolution.chart_dir)
    if baseline_app is None and baseline_values:
        baseline_app = _historical_dependency_app(resolution, native_key, native_key)
    return baseline_app


def native_image_baseline_app(
    chart_dir: Path | None,
    baseline_deps: list[ChartDependency],
    baseline_values: YamlMapping | None,
    path: tuple[str, ...],
) -> str | None:
    """The baseline version of a native component's image block `path`, when that
    values key was a dependency at the baseline; else None.

    The dependency's registered pin under the same parent is the image's old
    pin, e.g. "eck-kibana.version" for "eck-kibana.image": each image keeps its
    own baseline, not the component's first pin."""
    baseline_dep = dep_for_values_key(baseline_deps, path[0])
    if baseline_dep is None:
        return None
    parent = list(path[1:-1])
    for pin in pin_paths_for(baseline_dep["name"], chart_dir):
        if pin.path.split(".")[:-1] == parent:
            version = text_at(baseline_values, f"{path[0]}.{pin.version_key}")
            if isinstance(version, str) and version:
                return version.split("@")[0]
    return None


def _add_baseline_result(resolution: ResolutionContext, match: RowMatch, result: ResolvedRow):
    """Fill result's baseline fields in place; only called when resolution.baseline.deps is set."""
    if match.sidecar_path is not None:
        _set_baseline_app(result, _sidecar_baseline_app(resolution, match.sidecar_path))
    elif match.dep is not None:
        resolved, baseline_chart, baseline_app = _dependency_baseline_result(
            resolution, result["values_key"], match.dep
        )
        result["baseline_resolved"] = resolved
        result["baseline_chart"] = baseline_chart
        result["baseline_app"] = baseline_app
    elif match.native_key is not None:
        _add_native_baseline_result(resolution, match.native_key, match.native_image, result)


def _set_baseline_app(result: ResolvedRow, baseline_app: str | None) -> None:
    """Set baseline_app; resolved when both app versions are known."""
    result["baseline_app"] = baseline_app
    result["baseline_resolved"] = result["target_app"] is not None and baseline_app is not None


def _add_native_baseline_result(
    resolution: ResolutionContext, native_key: str, native_image: ValuesPath | None, result: ResolvedRow
) -> None:
    """_add_baseline_result for a native component, or one of its primary images."""
    # A native component that was a dependency under the same values key at the
    # baseline is read as that dependency, keeping its chart as baseline_chart.
    baseline_dep = dep_for_values_key(resolution.baseline.deps or [], native_key)
    if baseline_dep is None:
        baseline_app = _native_baseline_app(resolution, native_key)
    else:
        _, baseline_chart, baseline_app = _dependency_baseline_result(resolution, native_key, baseline_dep)
        result["baseline_chart"] = baseline_chart
    if native_image is not None:
        baseline_app = _native_image_baseline(resolution, native_image)
    _set_baseline_app(result, baseline_app)


def _native_image_baseline(resolution: ResolutionContext, native_image: ValuesPath) -> str | None:
    """A native primary image's baseline version: its own pin, else its native version pin."""
    return sidecar_tag(resolution.image_indexes.baseline_values, native_image) or native_image_baseline_app(
        resolution.chart_dir, resolution.baseline.deps or [], resolution.baseline.values, native_image
    )


def resolve_component_row(
    row_name: str, canonical_names: Mapping[str, tuple[str, ...]], resolution: ResolutionContext
) -> UnmatchedRow | ResolvedRow:
    """Resolve a "Component versions" row name to its component and target/baseline versions.

    The single resolver shared by fix_component_version_table and check_docs_consistency,
    so fixer and checker cannot drift apart.

    canonical_names is lib.chart.canonical_sidecar_row_names(...)'s {row name: values path} map.
    `resolution.baseline.deps = None` skips baseline resolution (`baseline_resolved` stays None).

    A None baseline_app means the component is absent from the baseline ref and is the
    authoritative "(new)" signal; images-baseline.yaml (ACR digest provenance) is never used.
    Sidecars first try the same repository elsewhere in baseline_values (the same function the
    table row uses) and past images-<version>.yaml manifests.

    Returns:
      {"kind": "unmatched"} when row_name matches no dependency, canonical sidecar name or
          native component. A sidecar-shaped name missing from canonical_names never falls
          through to a dependency match (see match_component).
      {"kind": "sidecar" | "dependency" | "native",
       "dep": <Chart.yaml dependency> or None (sidecar/native),
       "sidecar_path": <tuple> or None (dependency/native),
       "values_key": ..., "top_level_key": ...,
       "target_chart": ... or None (always None for sidecar/native),
       "target_app": ... or None,
       "baseline_resolved": None (baseline not requested) | bool,
       "baseline_chart": ... or None,
       "baseline_app": ... or None}"""
    match = _match_row(row_name, resolution.chart_dir, canonical_names, resolution.target.deps)
    if match.sidecar_path is None and match.dep is None and match.native_key is None:
        return {"kind": "unmatched"}

    result = _target_result(resolution, match)
    if resolution.baseline.deps is not None:
        _add_baseline_result(resolution, match, result)

    return result


def is_resolved_row_unchanged(resolved: ResolvedRow) -> bool:
    """Whether a row's app and chart versions both equal the baseline's (nothing to document).

    False when the baseline was not requested or not resolved. Shared by checker and fixer."""
    if resolved["baseline_resolved"] is not True:
        return False
    return normalize_version(resolved["target_app"]) == normalize_version(resolved["baseline_app"]) and (
        normalize_version(resolved["target_chart"]) == normalize_version(resolved["baseline_chart"])
    )


def row_digest_change(resolved: ResolvedRow, resolution: ResolutionContext) -> DigestChange | None:
    """path_digest_change of the row's own image path (ResolvedRow.image_path); None without one."""
    path = resolved["image_path"]
    return None if path is None else path_digest_change(resolution.image_indexes.pin_sides, path)


class OwnVersionChange(NamedTuple):
    """A component key's own chart and primary app versions (resolve_own_version_change)."""

    dep: ChartDependency | None
    chart_name: str
    old_chart: str | None
    new_chart: str
    old_app: str | None
    new_app: str | None
    unchanged: bool


def resolve_own_version_change(
    key: str,
    target_state: ComponentState,
    baseline_state: BaselineState,
    chart_dir: Path | None,
    upgrade_docs_baseline: str | None = None,
) -> OwnVersionChange | None:
    """The OwnVersionChange of a changed component key. `unchanged` is True when both its own chart
    and primary app version are identical: the change is elsewhere (e.g. a
    new sidecar, which gets its own row), so no row is needed for it.

    None for a key that is neither a Chart.yaml dependency nor a native
    component. Shared by add_missing_component_rows and
    check_docs_consistency so they agree on which keys need a row."""
    chart_versions = component_chart_versions(chart_dir, key, target_state.deps, baseline_state.deps)
    if chart_versions is None:
        return None
    dep, chart_name = chart_versions.dep, chart_versions.chart_name
    old_chart, new_chart = chart_versions.old_chart, chart_versions.new_chart
    # The same resolver as the key's table row, so a row added here can't contradict it.
    resolved = resolve_component_row(
        key, {}, ResolutionContext(chart_dir, target_state, baseline_state, upgrade_docs_baseline)
    )
    if resolved["kind"] == "native":
        # A native component that was a chart at the baseline: that chart going away is a change.
        old_chart = resolved["baseline_chart"]
    chart_unchanged = (new_chart == "-" and old_chart is None) or (
        old_chart is not None and normalize_version(old_chart) == normalize_version(new_chart)
    )
    old_app = None if resolved["kind"] == "unmatched" else resolved["baseline_app"]
    new_app = None if resolved["kind"] == "unmatched" else resolved["target_app"]
    # No own app version on either side (only sidecar images) is unchanged too:
    # a sidecar change gets its own row, not one for its parent.
    app_unchanged = normalize_version(old_app) == normalize_version(new_app)
    return OwnVersionChange(
        dep, chart_name, old_chart, new_chart, old_app, new_app, unchanged=chart_unchanged and app_unchanged
    )
