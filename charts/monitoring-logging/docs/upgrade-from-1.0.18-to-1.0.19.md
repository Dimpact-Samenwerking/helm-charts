# Upgrade guide: monitoring-logging 1.0.18 → 1.0.19

## Summary of changes

Subchart dependency bumps (`Chart.yaml`), picked after individually testing
every available bump with `helm dependency update` + `helm template` diffs
against a baseline render:

- `prometheus-pushgateway`: 3.6.0 → 3.8.0.
- `alloy`: 1.6.2 → 1.12.1.
- `kube-prometheus-stack`: 83.0.0 → 90.0.0.

`loki` (6.55.0, latest 7.3.0) and `opentelemetry-collector` (0.147.1, latest
0.172.1) were deliberately **not** bumped here — see "Deferred" below.

## Why

None of `prometheus-pushgateway`, `alloy`, or `kube-prometheus-stack` change
any image this chart pins explicitly, so the render diff is template/CRD-only.

- `prometheus-pushgateway` 3.8.0: only chart-version labels and a whitespace
  no-op change. No functional diff.
- `alloy` 1.12.1: DaemonSet pod template gains a `K8S_NODE_NAME` env var,
  explicit `imagePullPolicy`, and a hardened `securityContext` (drop `ALL`
  capabilities, `runAsNonRoot`, seccomp `RuntimeDefault`). Pure improvement,
  nothing removed or renamed.
- `kube-prometheus-stack` 90.0.0: bundled prometheus-operator CRDs move from
  the v0.90.1 to v0.93.1 schema (additive fields only — same `group`
  (`monitoring.coreos.com`) and `version` (`v1`) for every CRD, nothing
  removed/renamed). Built-in alerting rules got minor content updates
  (renamed a couple of alert summaries, added `runbook_url` annotations).
  Prometheus's own self-scrape auth moved from the automounted
  `bearerTokenFile` to a dedicated long-lived token `Secret` — new resource,
  same effect. All images we pin explicitly (prometheus, prometheus-operator,
  admission-webhook, kube-webhook-certgen, config-reloader, node-exporter,
  kube-state-metrics) are unaffected since we override every one of them.

## Action required

**`kube-prometheus-stack`'s CRDs must be applied manually before/with this
upgrade** — `helm upgrade` never touches CRDs already installed on a cluster.
Apply the updated CRDs from the vendored chart before rolling out this
release:

```bash
for f in charts/kube-prometheus-stack-90.0.0/charts/crds/crds/*.yaml; do
  kubectl apply -f "$f"
done
```

(Extract from `charts/monitoring-logging/charts/kube-prometheus-stack-90.0.0.tgz`
after `helm dependency update`, or pull the same files from
`https://github.com/prometheus-operator/prometheus-operator/tree/v0.93.1/example/prometheus-operator-crd`.)

No other action required — `alloy` and `prometheus-pushgateway` bumps are
drop-in.

## Traefik PodMonitor: optional relabeling

`traefikMonitor` gains `relabelings` and `metricRelabelings`, passed through to the
PodMonitor's `podMetricsEndpoints`. Use them to add labels to the Traefik metrics,
for example the backend namespace taken from Traefik's `service` label, instead of
deploying a second monitor on Traefik (which stores every series twice). See
`docs/prometheus-scraping.md` § Traefik.

No action required: both default to `[]`, which renders the PodMonitor exactly as
before.

## Grafana sends HSTS

Grafana now sends `Strict-Transport-Security: max-age=31536000` (IN-3162):
`grafana."grafana.ini".security.strict_transport_security: true` with
`strict_transport_security_max_age_seconds: "31536000"`. The value is quoted on
purpose: unquoted, the Grafana chart renders it as `3.1536e+07`.

No action required. An environment whose edge already sets HSTS keeps working:
the edge's value replaces Grafana's.

## node-exporter: no distroless image

`kube-prometheus-stack` 90.0.0 turns on node-exporter's distroless image, which
appends `-distroless` to the tag. The pinned `v1.9.1` has no distroless variant
(those start at v1.11.0), so without a fix node-exporter cannot pull its image
(`ImagePullBackOff` on every node). The chart sets
`kube-prometheus-stack.prometheus-node-exporter.image.distroless: false`.

No action required. When you raise the node-exporter tag to v1.11.0 or later, you
can turn distroless back on.

## Resource requests for sidecars and Loki components

These containers had no CPU or memory requests, so the scheduler reserved nothing
for them:

| Values key | Container(s) | Requests | Limits |
|---|---|---|---|
| `grafana.sidecar.resources` | `grafana-sc-dashboard`, `grafana-sc-datasources` | 10m / 96Mi | 100m / 256Mi |
| `loki.sidecar.resources` | `loki-sc-rules` | 10m / 96Mi | 100m / 256Mi |
| `loki.memcachedExporter.resources` | the exporter next to chunks-cache and results-cache | 10m / 32Mi | 50m / 64Mi |
| `loki.compactor.resources` | compactor (Distributed mode) | 50m / 128Mi | 1 / 1Gi |
| `loki.ruler.resources` | ruler (Distributed mode) | 20m / 128Mi | 500m / 512Mi (as the querier) |
| `grafana.initChownData.resources` | `init-chown-data` (init container of Grafana) | 10m / 16Mi | 100m / 64Mi |
| `kube-prometheus-stack.prometheusOperator.admissionWebhooks.patch.resources` | `create` and `patch` (admission webhook hook Jobs) | 10m / 32Mi | 100m / 64Mi |
| `alloy.configReloader.resources` | `config-reloader` (sidecar of Alloy) | 10m / 50Mi (as before) | 100m / 128Mi |

The sidecar values follow the use measured on QA (about 70Mi for each Grafana
sidecar, 82Mi for `loki-sc-rules`). The limits of the compactor, the ruler,
`init-chown-data`, the admission webhook Jobs and the Alloy `config-reloader`
are not measured: watch them for OOMKills after the upgrade.

No action required, except for an environment that sets its own `resources`
for these keys. Helm merges the maps: an environment that sets only `requests`
gets these limits as well, and a request above the limit (for example a
compactor `requests.memory: 2Gi`) makes Kubernetes reject the pod. Set
`limits` next to such `requests`. The pods restart once.

## Traefik PodMonitor and dashboard off by default, NGINX Gateway Fabric dashboard

`traefikMonitor.enabled` now defaults to `false`. The PodiumD edge is NGINX
Gateway Fabric, so the PodMonitor found no Traefik pods and left Prometheus
with an empty scrape pool (`podMonitor/<namespace>/<release>-traefik`). The
`kubernetes-pods` job already scrapes NGF through its pod annotations (port
9113). See `docs/prometheus-scraping.md` § NGINX Gateway Fabric.

The same switch now picks the edge dashboard in folder PodiumD_Metrics:

| `traefikMonitor.enabled` | Dashboard |
|---|---|
| `false` (default) | NGINX Gateway Fabric (new) |
| `true` | Traefik Official Kubernetes Dashboard |

The NGINX Gateway Fabric dashboard shows the data plane (requests per second,
connections by state, dropped connections) and the control plane (time to turn
Kubernetes changes into NGINX configuration). Open-source NGINX exposes no
status codes or latency, so the dashboard has none.

No action for an environment on NGINX Gateway Fabric: the Traefik dashboard
disappears and the NGINX Gateway Fabric dashboard appears.

Action for an environment that still runs Traefik at the edge, such as the
podiumd-infra QA environments: set `traefikMonitor.enabled: true`, or the
Traefik metrics stop and the Traefik dashboard disappears.

## Grafana relinks users whose Keycloak account was recreated

`grafana."grafana.ini".auth.oauth_allow_insecure_email_lookup` now defaults to
`true`. Grafana links an OAuth login to a Grafana user through the Keycloak user
id (`sub`), so deleting a user in Keycloak and creating them again locks that
user out for good: the new id matches no `user_auth` row, the fallback lookup by
e-mail is off by default, and creating the user fails because the old row still
holds that e-mail. Grafana then shows "User sync failed" on every attempt while
Keycloak reports a successful login. With the fallback on, the next login
relinks the existing user.

Existing users keep working, so no action is required to upgrade.

`docs/grafana-auth.md` § Recreated Keycloak accounts lists the preconditions
this relies on. One of them is not met in the `podiumd` realm: users may edit
their own e-mail address, so the address of a deleted account can be claimed,
and the fallback then links the claimer to that account's Grafana user.
PodiumD accepts that: it needs an authenticated user in the realm, the target
account has to be gone, and only a departed colleague's dashboards and teams
carry over — roles and admin rights come from the token on every login. An
environment that disagrees can make `email` admin-only in the realm's user
profile, or set `oauth_allow_insecure_email_lookup: false` and repair
recreated accounts by hand.

## Frank!Gateway alert panels through the dashboard sidecar

The Grafana provider `frankgateway-alerts` is gone (podiumd-chart-61). It was
always defined, while its ConfigMap is off by default, so Grafana logged three
errors every 30 s (`Cannot read directory`, about 8,600 lines a day). The
dashboard sidecar now loads the alert panels: the ConfigMap carries the label
`grafana_dashboard: "1"` and the annotation `grafana_folder: PodiumD_Metrics`,
and `grafana.sidecar.dashboards` sets `folderAnnotation: grafana_folder` and
`provider.foldersFromFilesStructure: true`. The panels stay in folder
PodiumD_Metrics, and edits to them can still be saved in the UI
(`provider.allowUiUpdates: true`, as the removed provider had).

No action required. The switch is unchanged:
`grafana.dashboardsConfigMaps.frankgateway-alerts` turns the panels on. A
dashboard ConfigMap of the environment's own with the `grafana_dashboard` label
and no `grafana_folder` annotation stays in the General folder.

## ZooKeeper metrics and dashboard

New `zookeeperMonitor` (on by default): a `PodMonitor` that scrapes the
Prometheus metrics of every ZooKeeper pod the ZooKeeper operator runs (label
`kind: ZookeeperMember`, port `metrics`, 7000), and the dashboard "ZooKeeper
(PodiumD)" in folder PodiumD_Metrics: members up, leader and synced followers,
outstanding requests, latency, connections, znodes and watches, fsync time,
file descriptors, JVM heap and server uptime. In PodiumD these pods are the ensemble
of ZAC's Solr, which was not scraped before.

No action required. Where the podiumd chart runs with `networkPolicies.enabled`,
its NetworkPolicy `podiumd-zac-zookeeper` already allows port 7000 from the
monitoring namespace. To turn it off: `zookeeperMonitor.enabled: false`.

## Deferred (tracked as backlog items, not folded in here)

- **`loki` 6.55.0 → 7.3.0**: the chart's default MinIO images silently
  change from `quay.io/minio/{minio,mc}` to `docker.io/pgsty/{minio,mc}` (a
  third-party fork, since MinIO Inc. restricted free image access). This
  chart currently only pins `tag` for `loki.minio.image`/`mcImage`, not
  `registry`/`repository`, so the bump would silently start pulling from an
  unvetted registry. Needs triage on which MinIO image source to standardize
  on before bumping.
- **`opentelemetry-collector` 0.147.1 → 0.172.1**: the chart's
  `service.telemetry.metrics` config-building helper that turned our
  `resource:` map into `with_resource_constant_labels` (host.name,
  k8s.namespace.name, k8s.node.name, etc. as labels on the collector's own
  self-metrics) was removed upstream with no automatic replacement — those
  labels silently disappear from the collector's self-monitoring metrics.
  Low blast radius (only the collector's own health metrics, not the
  log/metric/trace pipeline itself), but needs an explicit values.yaml fix to
  preserve parity before bumping.
- **Verify this chart with verify-podiumd**: the podiumd chart's verify script
  does not check this chart yet. Assessment, plan and effort (about 1.5 to 2.5
  days) in [verify-tooling-assessment.md](verify-tooling-assessment.md).
