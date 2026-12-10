"""State types shared by check_docs_consistency's phase helpers."""

from dataclasses import dataclass
from dataclasses import field
from functools import cached_property
from pathlib import Path

from lib.chart.chart_state import BaselineState
from lib.chart.chart_state import ComponentState
from lib.chart.repo_and_path_resolution import RepoGroupKey
from lib.chart.values_tree_primitives import ValuesPath
from lib.settings import DigestPinningException
from lib.upgradedoc.chart_image_index import ChartImageIndex
from lib.upgradedoc.removed_items import RemovedItem
from lib.upgradedoc.removed_items import removed_items
from lib.upgradedoc.string_and_parsing_basics import TableRow

# A component as resolve_component_identity names it: ("dep", values_key)
# or ("sidecar", values-tree path).
ComponentIdentity = tuple[str, str | ValuesPath]


@dataclass
class Findings:
    """check_docs_consistency's "checked" and "mismatched" accumulators."""

    checked: list[str]
    mismatches: list[str]


@dataclass
class DocQuery:
    """Which doc set to look for (podiumd_version, upgrade_docs_baseline, is_bare_version) and where."""

    doc_dir: Path
    podiumd_version: str
    upgrade_docs_baseline: str | None
    is_bare_version: bool
    # False for a side path: images-<version>.yaml belongs to the upgrade_docs path.
    owns_images_manifest: bool = True


@dataclass
class StateImages:
    """The ChartImageIndex of the current and the baseline state; baseline is empty without a baseline_ref."""

    current: ChartImageIndex
    baseline: ChartImageIndex


@dataclass
class DocsCheckContext:
    """Read-only chart/baseline state for every phase helper, built by _build_docs_check_context.

    `current`/`baseline` are the Chart.yaml/values.yaml trees of the target and the baseline.
    """

    chart_dir: Path
    current: ComponentState
    baseline: BaselineState
    baseline_ref: str | None
    doc_query: DocQuery
    images: StateImages
    actual_changed_keys: set[str]

    @cached_property
    def removed_items_by_name(self) -> dict[str, RemovedItem]:
        """The components and images removed vs the baseline; none without a baseline_ref."""
        if not self.baseline_ref:
            return {}
        return {item.name: item for item in removed_items(self.images.current, self.images.baseline)}


@dataclass
class DocScanState:
    """The selected upgrade doc: its path, parsed rows, canonical sidecar/shared-image names and removed items."""

    doc_path: Path
    rows: list[TableRow]
    canonical_names: dict[str, ValuesPath]
    removed: dict[str, RemovedItem] = field(default_factory=dict[str, RemovedItem])


@dataclass
class RowContext:
    """doc_path/baseline_ref for _check_component_rows' per-row sub-checks."""

    doc_path: Path
    baseline_ref: str | None


@dataclass
class RowLookup:
    """canonical_names/stale_names for _check_component_rows.

    `stale_names` rows were already reported by find_wrong_dependency_claims,
    so they're skipped here rather than reported again.
    """

    canonical_names: dict[str, ValuesPath]
    stale_names: set[str]


@dataclass
class ComponentRowsResult:
    """_check_component_rows' outputs, consumed by the later checks of the same section."""

    mismatches: list[str]
    # Identity -> resolved app version for "dep" rows; Changes headings must show it.
    resolved_app_by_identity: dict[ComponentIdentity, str]
    # Identity -> baseline app version (None when new); catches headings with the right
    # version but the wrong "(new)"/"(unchanged)"/"X -> Y" wording.
    baseline_app_by_identity: dict[ComponentIdentity, str | None]


@dataclass
class ManifestEntryScan:
    """images_path/repo_map/sibling_fields for check_images_manifest_entry."""

    images_path: Path
    repo_map: dict[RepoGroupKey, ValuesPath]
    sibling_fields: dict[ValuesPath, DigestPinningException]
