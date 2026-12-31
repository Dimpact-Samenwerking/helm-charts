---
applyTo: "charts/podiumd/values.yaml,charts/podiumd/Chart.yaml,charts/podiumd/templates/**,charts/podiumd/ci/**"
excludeAgent: "cloud-agent"
---

# Review: podiumd chart, values and templates

## Images

- Templates render images with `{{ include "podiumd.image" <image> }}` and a
  `registry`, `repository`, `tag` map in `values.yaml`. Flag a plain
  `"repo:tag"` string in a template.
- Tags in `values.yaml` are pinned as `"<tag>@sha256:<digest>"`. Flag a tag
  change without a new digest, and a tag without a digest. Exceptions:
  `keycloak.image`, `keycloak-operator.operator.image` and
  `keycloak-operator.operator.config.keycloakImage` carry the digest in a
  sibling `sha:` field, `eck-operator.image` and `omc.image` in `digest:`.
- A new or changed image tag has an entry with the same tag and digest in
  `charts/podiumd/docs/images/images-<version>.yaml` of the release.

## Resources

- Every container has CPU and memory `requests` and `limits`: Deployments,
  Jobs, init containers and sidecars in templates, and sub-chart components
  through the sub-chart's own key (for example `openzaak.resources`). A value
  left out on purpose has a comment naming its known issue, such as the
  memory-only limit of `zac.office_converter` (podiumd-chart-39).
- A new workload must run with `nodeSelector: kubernetes.azure.com/mode: user`,
  which aks-blue requires.

## Values

- No duplicate keys in `values.yaml`: a later key silently replaces an earlier
  one. No UTF-8 BOM at the start of the file.
- No real credentials in `values.yaml`. A security field defaults to `""` or
  to a placeholder (`changeme`, `dummy`, `<token>`) that the placeholder check
  in `templates/validations.yaml` refuses. A new required field gets a
  placeholder in `ci/lint-values.yaml`.
- A sub-chart key uses the dependency's `alias` from `Chart.yaml` when it has
  one.

## Keycloak

- A Keycloak client with redirect URIs in
  `templates/keycloak/podiumd-realm/_clients.tpl` has an entry in the
  `$oidcClients` render check of `templates/keycloak/podiumd-realm/config.yaml`, gated on the component's `.enabled`, and a
  `ci.podiumd.test` URL in `ci/lint-values.yaml`. Its redirect URL has no
  `example.nl` default: it stays `""` and the example goes in its `# --`
  comment.
- A realm security change (token lifespans, brute force, password policy,
  sessions) is logged in
  `charts/podiumd/docs/apps/keycloak/keycloak-security-updates.md`. ClamAV
  security changes go in `docs/apps/clamav/clamav-security-updates.md`.

## Template layout

- A component with several templates has its own folder
  `templates/<component>/`. Flag a new template of such a component outside
  it, a file name with the component prefix (`templates/keycloak/keycloak-cr.yaml`),
  a Job file whose name does not end in `-job.yaml`, and a helper or render
  guard of the component in the shared `_helpers.tpl` or `validations.yaml`.
- Templated YAML belongs in `templates/`, split into named `_*.tpl` parts when
  large; flag templated YAML moved to `files/` and rendered with `tpl`.

## Jobs

- `create-required-*` seeding jobs can run twice without harm, or are guarded
  by the `global.configuration` flags.
