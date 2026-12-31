# Copilot Instructions — Dimpact Helm Charts

Single source of truth for AI assistant guidance.

---

## General Rules

### Check repo updates before work

Before any changes in ANY local repo (this or external like ZAC), check last `git fetch`/`git pull`. If >1 day old, run `git fetch` (or `git pull` on working branch) first, report new commits on current branch or upstream. Avoid stale code.

### Where CVE numbers may appear

Partners read Jira and this repository. A CVE number, and anything that
contains one, stays out of Jira, commit messages, PR titles and bodies,
docs, templates, values, release notes and Slack. The rule holds for new
text; the upgrade guides and release notes of released versions are frozen
and keep the CVE numbers they have.

- Allowed: the image-scanner's issues, scan results and knowledge base, the
  files of the private PodiumD-Known-Issues repository (inside the file), and
  the SSC ticket.
- A change for a security mitigation gives the functional reason only: it
  does not name the CVE, and does not give the vulnerable component version
  as the reason. The generated version tables (old and new versions in the
  upgrade guides and the `docs/images/images-*.yaml` manifests) stay as they
  are.
- Docs, release notes and Slack show security findings only as counts per
  severity, and name no security known issue. PR titles, commit messages and
  Jira may carry a known issue's component number (`open-zaak-21`,
  `keycloak-1`, `cve-review-12`), never a CVE number. The `release-notes`
  skill follows this: its "Security findings" table gives counts per
  severity, without component names.
- In Jira, refer to an advisory by its Jira key (for example IN-3991) or its
  known-issue number, and describe it by product and date ("the Open Zaak
  advisory of 2026-12-18").
- Jira keeps old versions of a description in the issue history: a CVE number
  that was ever saved there stays readable. Check the text before saving.

---

## Repository Layout

```
charts/
  podiumd/            # Umbrella — 25+ sub-chart deps (main)
  kiss/               # Standalone KISS (customer interaction)
  monitoring-logging/ # Observability (Loki, Promtail, Prometheus, Grafana)
  vngreferentielijsten/ # VNG reference data
  beproeving/         # Pilot/experimental
  brp-personen-mock/  # BRP mock API for testing
```

---

## Common Commands

Dependency ops → from `charts/podiumd/`. Lint/template → repo root.
Required Helm repos in `Chart.yaml`. Add all at once: `charts/podiumd/scripts/add-helm-repos.sh` before `helm dependency update`.

```bash
# Update/build deps (from charts/podiumd/)
helm dependency update && helm dependency build

# Lint — always use CI values file
helm lint charts/podiumd -f charts/podiumd/ci/lint-values.yaml

# Render all templates (dry-run, skip JSON schema)
helm template podiumd charts/podiumd -f charts/podiumd/ci/lint-values.yaml --skip-schema-validation

# Render single template
helm template podiumd charts/podiumd -f charts/podiumd/ci/lint-values.yaml --skip-schema-validation -s templates/<template.yaml>

# Render with env values (full validation)
helm template podiumd charts/podiumd -f <values-file.yaml> -n podiumd

# Deploy / upgrade
helm upgrade --install podiumd charts/podiumd -f <values-file.yaml> -n <namespace>
```

**Lint notes:**
- Always `-f charts/podiumd/ci/lint-values.yaml` — default `values.yaml` has no real credentials: security fields are blank or a placeholder (`changeme`, `dummy`, `<token>`) that the placeholder check in `templates/validations.yaml` refuses, so the render fails without real values.
- `--skip-schema-validation` needed for `helm template` — KISS subchart JSON schema requires fields not in CI values.
- Keep `charts/podiumd/ci/lint-values.yaml` up to date with placeholders for new required fields.

No dedicated Helm test manifests. Use `-s templates/<template.yaml>` to validate individual resources. `kiss.schema.json` = JSON Schema validation for `values.yaml` (Helm 3.11+).

---

## Architecture

### `charts/podiumd` — Umbrella Chart

Does NOT define app containers directly. It:
- Declares 25+ upstream charts as deps in `Chart.yaml`
- Wires shared config across sub-charts via `values.yaml`
- Enables/disables via `<component>.enabled` booleans + `tags.*` groups
- ~30 custom templates for cross-cutting concerns:
  - `keycloak/` — Keycloak: the CR, DB creds, the bootstrap Jobs (`ensure-*-job.yaml`), and per realm (`master-realm/`, `podiumd-realm/`) the ConfigMap, Secret and import Job; the podiumd realm config is split into `_*.tpl` parts
  - `api-proxy-*.yaml` — nginx Deployment/Service/ConfigMap proxying BAG, BRP, KVK Dutch gov APIs
  - `adapter-*.yaml` — KISS adapter Deployment/Service/ConfigMap/Secret
  - `*-storage.yaml` — PVCs for stateful apps (Azure CSI driver)
  - `create-required-*.yaml` — Python seeding jobs (scripts in ConfigMaps); must be idempotent or guarded by `global.configuration` flags
  - `_helpers.tpl` — Shared label/name/image helpers
  - A component with several templates gets its own folder `templates/<component>/`: file names without the component prefix, a Job's file name ending in `-job.yaml`, the component's helpers in its own `_helpers.tpl` (names keep the `podiumd.<component>.` prefix), its render guards in its own `validations.yaml`, and large templated YAML split into named `_*.tpl` parts. `files/` holds only static content (scripts, JSON)
  - `serviceaccount.yaml` — Shared ServiceAccount for seeding jobs

**Key sub-charts**: OpenZaak, OpenKlant, OpenFormulieren, OpenInwoner, OpenNotificaties, Objecten (the `openobject` chart, aliased `objecten` — merges the former separate Objecten+Objecttypen), KISS, ZAC, Keycloak Operator, ClamAV, Redis Operator, more.

**Component tags:**
- `tags.contact: true` — KISS-related
- `tags.zaak: true` — ZAC-related

**Shared config pattern:**
- `global.settings.databaseHost` — shared PostgreSQL host injected into all sub-charts
- `global.configuration.enabled` / `global.configuration.overwrite` — controls init/seeding jobs

**Persistent storage:** Stateful apps use `*-storage.yaml` PVC templates. Azure CSI driver params (`volumeAttributeShareName`, `volumeAttributeResourceGroup`, `nodeStageSecretRefName`) under `persistentVolume.*` in `values.yaml`.

**Some deps use `alias`** to shorten names (e.g. `openformulieren` aliased from upstream). Check `Chart.yaml` for aliases before referencing sub-chart values keys.

**Vendored charts:** the dependency versions are pinned in `Chart.yaml`. `charts/podiumd/charts/*.tgz` and `Chart.lock` are gitignored and local only: `helm dependency update` downloads them, and CI does the same. Scripts in `bin/` that render the chart re-vendor stale dependencies themselves (`bin/README-release-process.md` § Vendored sub-charts).

**Inspecting vendored `.tgz`:** Prefer inspection without extracting — `tar -xzOf <chart>.tgz <path>` reads a file to stdout. If you must extract `.tgz` or checkout chart dir, **always delete both extracted dir AND original `.tgz` from `charts/podiumd/charts/` when done.** Helm prefers extracted dirs over `.tgz` — leaving extracted charts causes `helm template`/`lint`/`upgrade` to silently use extracted (possibly modified) version instead of pinned package → breaks deployments.

### Keycloak Migration (Active)
Transitioning Bitnami Keycloak + Infinispan → **Hostzero Keycloak Operator**:
- **New (default)**: `keycloak-operator.enabled: true` — manages Keycloak via `Keycloak` CRD (`keycloak/cr.yaml`)
- **Legacy (deprecated)**: `keycloak.enabled: true` + `infinispan.enabled: true`
- Both use SAME PostgreSQL database; realm data preserved
- Key `keycloak.*` values (e.g. `externalDatabase`, `secretsName`, `config`, `image`) shared by both
- Migration guide: `charts/podiumd/docs/apps/keycloak/migrating-to-keycloak-operator.md`
- Cleanup script: `charts/podiumd/scripts/cleanup-keycloak-and-infinispan.sh`

### API Proxy
nginx proxy (`apiproxy.*` in values) for 3 Dutch gov APIs:
- **BAG** — Building and Address Registry (iConnect / Kadaster)
- **BRP** — Personal Records Database
- **KVK** — Chamber of Commerce (Search, Basic Profile, Branch Profile)

Supports optional mTLS (`nginxCertsSecret`) + response URL rewriting via nginx `sub_filter`. See `charts/podiumd/docs/apps/apiproxy/api-proxy-url-rewriting.md`.

---

## Key Conventions

### Resource Requests and Limits
Every container in every template **MUST** declare `requests` + `limits` for CPU/memory:
- All custom templates (Deployments, Jobs, init containers, sidecars)
- Sub-chart components wired via `values.yaml`

Wire sub-chart resources via sub-chart's documented key (e.g. `openzaak.resources`, `keycloak-operator.operator.resources`). Document defaults + chart limitations in `charts/podiumd/docs/misc/resource-overview.md`. If sub-chart doesn't expose `resources` key, note there + raise with upstream. A request or limit left out on purpose gets a comment naming its known issue (e.g. the memory-only limit of `zac.office_converter`, podiumd-chart-39).

### Image References
All images in podiumd templates use `{{ include "podiumd.image" <image> }}` with `{registry, repository, tag}` map in `values.yaml`. NEVER embed plain `"repo:tag"` strings in templates.

On aks-blue envs, all images pulled from env-specific ACR (set via `global.imageRegistry`). Tags defined by chart defaults — env values files only contain repository overrides, not tags.

### Keycloak Client URLs
Every Keycloak client with redirect URIs in `keycloak/podiumd-realm/_clients.tpl` must have an entry in the `$oidcClients` render check of `keycloak/podiumd-realm/config.yaml`, gated on the component's `.enabled` (and the client's own `keycloak.config.clients.<name>.enabled` flag where it has one). Adding a client means adding that entry and a `ci.podiumd.test` URL in `ci/lint-values.yaml`. NEVER give the URL an `example.nl` default in `values.yaml`: keep it `""` and put the example in the `# --` comment.

### AKS-Blue Cluster Conventions
- **Never** `helm install/upgrade/delete` or `kubectl apply/delete` directly against aks-blue. All changes via CI/CD pipeline.
- Read-only ops OK: `kubectl get`, `logs`, `describe`, `helm status`, `helm template`. Always `--context <cluster-name>` with every `kubectl`.
- All workloads on aks-blue require `nodeSelector: kubernetes.azure.com/mode: user` — keycloak-operator, Keycloak CR pod template, all app workloads.

### Security Documentation
- Keycloak realm security changes (token lifespans, brute force, password policy, session settings) → log in `charts/podiumd/docs/apps/keycloak/keycloak-security-updates.md`.
- ClamAV security/config updates → log in `charts/podiumd/docs/apps/clamav/clamav-security-updates.md`.

### BOM Check
Before committing `values.yaml`, verify no UTF-8 BOM (bytes `0xEF 0xBB 0xBF`) — breaks YAML tooling:

```powershell
$bytes = [System.IO.File]::ReadAllBytes("charts/podiumd/values.yaml")
if ($bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF) {
    [System.IO.File]::WriteAllBytes("charts/podiumd/values.yaml", $bytes[3..($bytes.Length-1)])
    Write-Host "BOM removed"
} else { Write-Host "No BOM - OK" }
```

### Duplicate Key Detection
Before committing `values.yaml`, run dup key check — catches silent data-loss:

```powershell
# Working tree (before git add)
pwsh charts/podiumd/scripts/check-duplicate-keys.ps1

# Staged (after git add, before git commit)
pwsh charts/podiumd/scripts/check-duplicate-keys.ps1 -Staged
```

List-item hits (`value:`, `mountPath:`) = false positives, ignore.

### Markdown

Every `*.md` file under `charts/podiumd/` (except the helm-docs-generated `README.md`, `bin/`, vendored charts and past releases' upgrade docs) must pass pymarkdown with `verify-podiumd`'s settings before commit, with 0 findings: `pymarkdown -d md013,md014 -s 'plugins.md024.siblings_only=$!True' scan <files>`. Other Markdown gets no new findings. Write it correctly from the start: a language on every fenced block, blank lines around headings/lists/fences, no trailing spaces, no inline HTML (`<br/>`), no trailing punctuation in headings. In `docs/_UPGRADE_PATHS/*-upgrade.md`, only component version changes go as level-3 sections under "Changes" (each with a Component versions row); other changes get their own level-2 section. Claude Code: `/markdown-lint`.

### Git Workflow
Never commit or push automatically. Always wait for explicit user approval before `git commit` or `git push`.

---

## Release Process

### Production Releases (Automatic)
Trigger: push to `main` or `release/*`. Uses `helm/chart-releaser-action`. Applies to ALL charts.

### Snapshot Releases — Podiumd Only (Manual)
Trigger via **Release Snapshot Charts** workflow in Actions tab.
- Versions: `podiumd-<version>-<branch-name>-snapshot`
- Pre-release; auto-deleted after 3 weeks
- Only `charts/podiumd`

### Manual Release with Changelogs
**Release Charts met changelogs** workflow fetches upstream changelogs (Open Zaak, Open Formulieren, Open Klant, etc.) from GitHub + generates release notes.

### Images Manifest per Release
`charts/podiumd/docs/images/images-<version>.yaml` lists only the images that are new or changed against the previous release. It is **generated**: `update-component-version`, `update-image-version` and `fix-doc-consistency` (in `charts/podiumd/bin/`) write it, never by hand, and `verify-podiumd`'s Doc consistency step checks it by running `fix-doc-consistency` on a copy. Digests are the OCI image index digest (`Docker-Content-Digest`), resolved by those scripts.

Layout, as the writers produce it:
- A `# Changes:` list with one item per row of the upgrade guide's component table: `<component> <old> -> <new> (chart <old> -> <new>).`
- One entry per image (`name`, `url`, `version`, `digest`) under a header `# <component> <old> -> <new>`; a sidecar gets `#   sidecar: <parent> - <image> <old> -> <new>` and its own item.
- Lockstep images (several images that carry one component's app version, listed in `component_resolution.image_paths` of `charts/podiumd/etc/settings.yaml`: e.g. kiss frontend + elastic-sync, ita web + poller, zgw-office-addin frontend + backend) each get an entry with the component's header, and share the component's one Changes item.
- Entries of one component (with its sidecars) stand together without a blank line; one blank line separates components.

### Upgrade Notes per Release
`charts/podiumd/docs/_UPGRADE_PATHS/<prev>-to-<version>-upgrade.md` and `-values-deltas.md`: the writers above generate the component table, the `### <component> <old> → <new>` Changes blocks and their pin bullets; the checklist sections A–F, the reference sections and any text around the generated lines are written by hand and never touched by the writers. See the `/upgrade-guide` and `/upgrade-notes` skills.

### Reviewing generated docs
A generated layout (images manifest, component table, Changes blocks, pin bullets) is only a review finding when the checker (`verify-podiumd` Doc consistency) and the writer (`fix-doc-consistency`) disagree with each other or with `values.yaml`/`Chart.yaml`. A layout that differs from older, hand-written releases is not a finding; a change to the layout goes into the writers and the checker together (see `.claude/memory/reuse-existing-logic.md`), not into one doc.

---

## Dependency Management

Renovate (`renovate.json`) auto-opens PRs for upstream bumps. Manual sub-chart upgrade: bump version in `Chart.yaml`, run `helm dependency update` from `charts/podiumd/`. Commit only `Chart.yaml`: the `.tgz` packages and `Chart.lock` are gitignored.

## Helm Value Precedence (lowest → highest)
1. Subchart's own `values.yaml`
2. Parent chart's `values.yaml`
3. User-supplied `-f env-values.yaml`
4. `--set` flags

---

## Working with ZAC Repository

ZAC chart lives at `https://github.com/infonl/dimpact-zaakafhandelcomponent` (local clone: `C:\Users\johnb\IdeaProjects\dimpact-zaakafhandelcomponent`).

PRs/commits there — follow their conventions exactly:

- **Branch names**: `feature/PZ-XXX-short-description` — always PZ Jira ticket. External contributions without ticket can omit but keep `feature/` prefix.
- **PR title**: `<type>[optional scope]: <description>` (Conventional Commits). E.g. `fix(helm): use health endpoint for Solr liveness probe`.
- **PR body**: One line plain text describing change.
- **PR footer**: `Solves PZ-XXX` referencing Jira ticket. Omit for external contributions without ticket.
- **Commit messages**: Same `<type>[scope]: <description>` format. When squash-merging, copy PR body into squash description.
- **Chart version**: Bump `charts/zac/Chart.yaml` `version` (patch increment) with every chart change.
- **SPDX headers**: Modified source files need `SPDX-FileCopyrightText` / `SPDX-License-Identifier: EUPL-1.2+`. Don't add `INFO.nl` to header unless you are an INFO.nl developer.

Valid commit types: `feat`, `fix`, `chore`, `docs`, `refactor`, `test`, `ci`, `perf`, `style`.

---

## Key Files

| File | Purpose |
|------|---------|
| `charts/podiumd/Chart.yaml` | All dep versions + aliases; bump here to upgrade |
| `charts/podiumd/values.yaml` | Primary config (heavily commented) |
| `charts/podiumd/kiss.schema.json` | JSON Schema for values (Helm 3.11+) |
| `charts/podiumd/templates/_helpers.tpl` | Named templates for labels, names, image rendering |
| `charts/podiumd/docs/misc/resource-overview.md` | Resource requests/limits matrix |
| `charts/podiumd/docs/apps/keycloak/migrating-to-keycloak-operator.md` | Keycloak migration guide |
| `charts/podiumd/docs/apps/apiproxy/api-proxy-url-rewriting.md` | nginx URL rewriting for BAG/BRP/KVK proxies |
| `charts/podiumd/docs/apps/keycloak/keycloak-security-updates.md` | Keycloak realm security changelog |
| `charts/podiumd/docs/images/images-<version>.yaml` | Images manifest per release (new/changed only) |
| `charts/podiumd/docs/_UPGRADE_PATHS/<prev>-to-<version>-upgrade.md` | Upgrade guide per release |
| `charts/podiumd/scripts/cleanup-keycloak-and-infinispan.sh` | Pre-migration cleanup for legacy Keycloak/Infinispan |
| `charts/podiumd/scripts/patch-keycloak-entra-idp.ps1` | Patch Entra ID IDP settings on target cluster |
