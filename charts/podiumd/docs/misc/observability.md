# Observability — OpenTelemetry & Prometheus

This document describes how metrics and tracing are configured across the podiumd chart components.

---

## Component Overview

| Component | OTEL mechanism | Prometheus scrape | Enabled via |
|---|---|---|---|
| openzaak | `settings.otel.*` | ❌ OTEL only → collector | `values-enable-observability.yaml` |
| openklant | `settings.otel.*` | ❌ OTEL only → collector | `values-enable-observability.yaml` |
| openformulieren | `settings.otel.*` | ❌ OTEL only → collector | `values-enable-observability.yaml` |
| opennotificaties | `settings.otel.*` | ❌ OTEL only → collector | `values-enable-observability.yaml` |
| objecten | `settings.otel.*` | ❌ OTEL only → collector | `values-enable-observability.yaml` |
| openinwoner | `settings.otel.*` | ❌ OTEL only → collector | `values-enable-observability.yaml` |
| openarchiefbeheer | `settings.otel.*` | ❌ OTEL only → collector | `values-enable-observability.yaml` |
| referentielijsten | `settings.otel.*` | ❌ OTEL only → collector | `values-enable-observability.yaml` |
| openvtb | `settings.otel.*` | ❌ OTEL only → collector | `values-enable-observability.yaml` |
| zac | `javaOptions`: `-Dotel.sdk.disabled=false`, `-Dotel.exporter.otlp.endpoint`, `-Dotel.metrics.exporter=otlp`, `-Dotel.service.name` | ❌ OTEL only → collector | `values-enable-observability.yaml` |
| keycloak | `additionalOptions: metrics-enabled` | ✅ ServiceMonitor port 9000 `/metrics` (auto by keycloak-operator) | built-in |
| redis-operator | — | ✅ pod annotations port 8080 `/metrics` | `values-enable-observability.yaml` |
| redis-ha | redis_exporter sidecar | ✅ PodMonitor port 9121 | `values-enable-observability.yaml` |
| solr-operator | — | ✅ pod annotations port 8080 `/metrics` | `values-enable-observability.yaml` |
| zookeeper-operator | — | ❌ metrics bound to `127.0.0.1:6000` (not scrapeable from outside the pod; the chart cannot set `--metrics-bind-address`) | — |
| clamav | clamav_exporter sidecar | ✅ port 9906 + ServiceMonitor | `values-enable-observability.yaml` |
| eck-operator | `config.metrics.port` + `podMonitor.enabled` | ✅ PodMonitor port 8080 `/metrics` | `values-enable-observability.yaml` |
| frankgateway (APISIX) | `frankgateway.metrics.enabled` + `metrics.serviceMonitor.enabled` | ✅ ServiceMonitor, prometheus plugin as global rule | `values-enable-observability.yaml` |
| openbao | `openbao.serverTelemetry.serviceMonitor.enabled` | ✅ metrics-only listener port 9101 `/v1/sys/metrics`: ServiceMonitor (active) + PodMonitor `openbao-standby` | `values-enable-observability.yaml` |
| traefik | — | ✅ PodMonitor port 9100 `/metrics` (monitoring chart) | `monitoring-logging` chart |
| otel-collector | — | ✅ ServiceMonitor port 8888 `/metrics` (monitoring chart) | `monitoring-logging` chart |
| api-proxy | — | ❌ plain nginx, no metrics endpoint | requires template changes |
| solr (SolrCloud) | — | ❌ not yet configured | see todo below |
| zookeeper (cluster) | — | ❌ not yet configured | see todo below |
| elasticsearch (ECK) | — | ❌ no native endpoint | see todo below |
| kibana (ECK) | — | ❌ no native endpoint | see todo below |

The Maykin Django apps do **not** expose a direct Prometheus scrape endpoint. Metrics are pushed via OTLP to a collector, which forwards to Prometheus.

Shared collector endpoint:

```text
http://monitoring-opentelemetry-collector.monitoring.svc.cluster.local:4317
```

---

## Enabling Observability

Use `values-enable-observability.yaml` alongside your environment values file:

```bash
helm upgrade podiumd charts/podiumd \
  -f values.yaml \
  -f values-enable-observability.yaml \
  -f values-<env>.yaml \
  -n podiumd
```

### Per environment (SSC, ExternalsPodiumD)

SSC deploys with one values file per environment, `applications/gemeenten/<gemeente>/<env>/podiumd.yml`
in ExternalsPodiumD, and does not pass `values-enable-observability.yaml`. To enable observability there,
copy the blocks you need from the overlay into that file.

**Check the collector first.** The Maykin apps and ZAC push to the collector of the `monitoring-logging`
chart. It must run before you enable them:

```bash
kubectl --context <cluster> -n monitoring get deploy monitoring-opentelemetry-collector
```

**Copy only what you need.** The overlay turns on everything at once. Each part has its own side effects:

| Part of the overlay | Side effect |
|---|---|
| Maykin apps (`settings.otel`) | Rolling restart of each app: the ConfigMap checksum on its Deployments changes. No new images. |
| ZAC (`javaOptions`) | Replaces the `zac.javaOptions` of the environment. Merge it with an existing override by hand. |
| redis-ha, ClamAV | New exporter sidecar images: add the ACR overrides below. |
| OpenBao | All OpenBao pods restart. With the Shamir seal, unseal each pod right after the deploy. |
| ServiceMonitors and PodMonitors | Need the Prometheus Operator CRDs (see below). |

For only the metrics of the Maykin apps, copy the Maykin part. Leave out the apps that the
environment does not run.

**YAML anchors stay in their own file.** The overlay defines `&maykinOtel` once and the apps use it as
`*maykinOtel`. An alias works only in the same file, and only after its anchor. When you copy the blocks
into `podiumd.yml`, copy the `_maykinOtel` and `_otelEndpoint` keys too and put them above their first
use. Or put the anchor on the first app in the file:

```yaml
openzaak:
  settings:
    otel: &maykinOtel
      disabled: false
      exporterOtlpEndpoint: "http://monitoring-opentelemetry-collector.monitoring.svc.cluster.local:4317"
      exporterOtlpProtocol: grpc
      exporterOtlpMetricsInsecure: true
      metricExportInterval: 60000
      metricExportTimeout: 10000

openformulieren:
  settings:
    otel: *maykinOtel
```

When the app with the anchor moves or goes, the anchor goes with it. Otherwise the file is no longer
valid YAML and the deploy fails.

**Check after the deploy.**

1. The ConfigMap of each app has `OTEL_SDK_DISABLED: "False"` and `OTEL_EXPORTER_OTLP_ENDPOINT` set:

   ```bash
   kubectl --context <cluster> -n podiumd get configmap openformulieren \
     -o jsonpath='{.data.OTEL_SDK_DISABLED} {.data.OTEL_EXPORTER_OTLP_ENDPOINT}{"\n"}'
   ```

2. Within a few minutes the metrics are in Prometheus (Grafana, Explore). The service name becomes
   the `job` label, for example `openforms`, `openforms-scheduler`, `openforms-worker-celery`,
   `openzaak`, `openklant`, `opennotificaties`, `openobject` (Objecten) and `openinwoner-web`.
   Metrics to look for (checked on test-dimp):

   | App | Metrics |
   |---|---|
   | All | `http_server_duration_milliseconds_*` (web pods), `<app>_auth_user_count` (Open Inwoner: `oip_accounts_user_count`) |
   | Open Zaak, Open Notificaties, Objecten | `http_client_duration_milliseconds_*` |
   | Open Formulieren | `openforms_form_count`, `openforms_form_component_count`, `openforms_plugin_usage_count`, `openforms_submission_step_saves_total` |
   | Open Notificaties | `opennotificaties_notificatie_publishes_total` |
   | Objecten | `openobject_object_creates_total`, `openobject_object_deletes_total` |

   `openforms_form_count` comes from the scheduler (`job="openforms-scheduler"`), so it appears only once
   that pod runs with the new settings.

---

## ACR image overrides for observability

Enabling `values-enable-observability.yaml` introduces two additional exporter sidecars not present in the base install. Environments that pull images from an Azure Container Registry must override both repositories in their `values-<env>.yaml`. Replace `<acr>` with your registry hostname (e.g. `acrprodmgmt.azurecr.io`).

| Exporter | Component | Original URL |
|---|---|---|
| redis_exporter | `redis-operator.redis-ha` sidecar on every redis-ha pod | `quay.io/opstree/redis-exporter:v1.82.0` |
| clamav_exporter | `clamav` sidecar | `docker.io/sergeymakinen/clamav_exporter:v2.1.14` |

```yaml
redis-operator:
  redis-ha:
    redisExporter:
      image:
        registry: <acr>
        repository: opstree/redis-exporter
        # tag inherits from chart default (v1.82.0)

clamav:
  metrics:
    image:
      repository: <acr>/sergeymakinen/clamav_exporter
      # tag inherits from chart default (v2.1.2)
```

> **Note:** `clamav.metrics.image.repository` embeds the registry (no separate `registry` field). Prefix with `<acr>/` and omit the original `docker.io/` prefix.

No new images are introduced by enabling OTEL for the Maykin apps, ZAC, keycloak-operator, solr-operator, zookeeper-operator, or eck-operator — they all reuse images already pulled by the base install. ZAC's bundled `opentelemetry-collector` subchart stays off: ZAC (WildFly, MicroProfile Telemetry) gets its OTel settings as system properties in `javaOptions`. Enabling that subchart would deploy a collector pod, because its chart ignores `replicaCount: 0`.

The shared receiving collector (`monitoring-opentelemetry-collector.monitoring.svc.cluster.local:4317`) lives in the `monitoring-logging` chart. Its ACR overrides are documented in `charts/monitoring-logging/docs/upgrade-from-<prev>-to-<version>.md`.

---

## Prerequisites — Prometheus Operator CRDs

Some components use **ServiceMonitor** or **PodMonitor** custom resources (CRDs from the
[Prometheus Operator](https://github.com/prometheus-operator/prometheus-operator)) to declare
their scrape targets. These CRDs must be present in the cluster before applying
`values-enable-observability.yaml`, otherwise Helm will fail or the resources will be silently ignored.

| Component | Resource type | CRD required |
|---|---|---|
| keycloak-operator | `ServiceMonitor` | `monitoring.coreos.com/v1` (auto-created) |
| redis-ha | `PodMonitor` | `monitoring.coreos.com/v1` |
| clamav | `ServiceMonitor` | `monitoring.coreos.com/v1` |
| eck-operator | `PodMonitor` | `monitoring.coreos.com/v1` |
| solr (todo) | `ServiceMonitor` | `monitoring.coreos.com/v1` (created by solr-operator) |
| zookeeper (todo) | `ServiceMonitor` | `monitoring.coreos.com/v1` (manual) |
| elasticsearch (todo) | `ServiceMonitor` | `monitoring.coreos.com/v1` (via exporter chart) |

The remaining components (Maykin apps, ZAC, Keycloak, Redis, Solr/Zookeeper operators) use
OTEL push or plain pod annotations — **no CRDs required** for those.

### Checking if the CRDs are installed

```bash
kubectl get crd servicemonitors.monitoring.coreos.com
kubectl get crd podmonitors.monitoring.coreos.com
```

### Installing the CRDs (without the full Prometheus Operator)

If the cluster runs a standalone Prometheus (e.g. via `kube-prometheus-stack`) the CRDs are
already present. If not, install just the CRDs:

```bash
kubectl apply --server-side -f https://raw.githubusercontent.com/prometheus-operator/prometheus-operator/main/bundle.yaml
```

Or install only the CRD manifests from the operator's GitHub release.

> Until the CRDs are installed, keep `redis-operator.redis-ha.redisExporter.podMonitor.enabled: false`,
> `clamav.metrics.serviceMonitor.enabled: false`, and `eck-operator.podMonitor.enabled: false`
> (the defaults in `values.yaml`). `values-enable-observability.yaml` overrides all three to `true`.

---

## RBAC for ServiceMonitor / PodMonitor creation

Some components create `ServiceMonitor` or `PodMonitor` resources **at runtime** (dynamically, not at Helm
deploy time). These components are operators — they watch CRDs and create monitoring resources on behalf of
managed instances. Without the correct RBAC they fail silently or fail hard.

The podiumd chart ships two RBAC templates to cover this:

### `keycloak-operator-servicemonitor-rbac.yaml`

Rendered when `keycloak-operator.enabled: true`.

| Resource | Scope | Verbs | Purpose |
|---|---|---|---|
| `ClusterRole` + `ClusterRoleBinding` | cluster-wide | `get/list/watch` on `servicemonitors` | Allows the operator to probe whether the `monitoring.coreos.com` CRD is installed. Without this, the operator receives HTTP 403 instead of 404 when the CRD is absent and aborts reconciliation — no Keycloak pods start. |
| `Role` + `RoleBinding` | release namespace | `create/patch/update/delete` on `servicemonitors` | Allows the operator to create and manage the `ServiceMonitor` for Keycloak metrics. |

The `Role` + `RoleBinding` are rendered by default (`keycloak-operator.enableServiceMonitor: true`, since
4.10.0). A cluster without Prometheus (no `monitoring.coreos.com` ServiceMonitor CRD) can set
`keycloak-operator.enableServiceMonitor: false` to leave them out. When the CRD is installed they are
rendered regardless: the operator then manages a ServiceMonitor, and without the Role the Keycloak CR
stays `InProgress`.

### `eck-operator-podmonitor-rbac.yaml`

Rendered when `eck-operator.enabled: true` AND `eck-operator.podMonitor.enabled: true`.

| Resource | Scope | Verbs | Purpose |
|---|---|---|---|
| `Role` + `RoleBinding` | release namespace | `create/get/list/watch/patch/update/delete` on `podmonitors` | ECK operator dynamically creates PodMonitors for managed Elasticsearch, Kibana, and Enterprise Search instances when `spec.monitoring.metrics` is configured on those CRDs. The default ECK `ClusterRole` has no `monitoring.coreos.com` rules, so without this the ECK operator fails to manage scrape targets. |

The ServiceAccount name is always `elastic-operator` because the `eck-operator` chart ships with
`fullnameOverride: "elastic-operator"` as its default.

### Helm-managed monitors (no operator RBAC needed)

The following monitors are rendered as Helm templates at deploy time — Helm runs with the deploying
user's credentials (cluster-admin in typical setups), so no extra operator RBAC is required:

| Monitor | Template | Condition |
|---|---|---|
| `redis-ha` PodMonitor | `templates/redis-ha-podmonitor.yaml` | `redis-operator.redis-ha.redisExporter.podMonitor.enabled: true` |
| `clamav` ServiceMonitor | clamav subchart `servicemonitor.yaml` | `clamav.metrics.enabled: true` AND `clamav.metrics.serviceMonitor.enabled: true` |

> **ClamAV note:** The `clamav_exporter` sidecar and ServiceMonitor were added in clamav chart **v3.7.1**
> (the current version). Prior versions (≤ 3.2.0) had no metrics support. Both are enabled via
> `values-enable-observability.yaml`.

### Prometheus Operator discovery

The `kube-prometheus-stack` Prometheus Operator and Prometheus instance are configured to discover
monitors across **all namespaces** without label restrictions:

| Selector | Value | Effect |
|---|---|---|
| `serviceMonitorNamespaceSelector` | `{}` | All namespaces (incl. `podiumd`) |
| `podMonitorNamespaceSelector` | `{}` | All namespaces |
| `serviceMonitorSelector` | `{}` | All ServiceMonitors regardless of labels |
| `podMonitorSelector` | `{}` | All PodMonitors regardless of labels |

The Prometheus SA (`monitoring-kube-prometheus-prometheus`) has a cluster-wide `ClusterRole` with
`get/list/watch` on `pods`, `services`, `endpoints`, `endpointslices`, and `ingresses`, enabling it
to reach scrape targets in the `podiumd` namespace without any additional RBAC.

---

All Maykin subcharts share the same `settings.otel` schema:

```yaml
<component>:
  settings:
    otel:
      disabled: true
      exporterOtlpEndpoint: ""        # http://monitoring-opentelemetry-collector.monitoring.svc.cluster.local:4317
      exporterOtlpProtocol: grpc      # grpc or http/protobuf
      exporterOtlpMetricsInsecure: false
      exporterOtlpHeaders: []
      resourceAttributes: []
      metricExportInterval: 60000     # ms
      metricExportTimeout: 10000      # ms
```

The Maykin charts default `settings.otel.disabled` to `true`. All settings are applied via `values-enable-observability.yaml`.

---

## OTEL Configuration — ZAC

ZAC runs on WildFly with MicroProfile Telemetry, which reads the OpenTelemetry settings as system properties. `values-enable-observability.yaml` sets them in `javaOptions` and sends traces and metrics to the shared collector in the `monitoring` namespace:

```yaml
zac:
  # javaOptions replaces the zac chart's default, so repeat -XX:MaxRAMPercentage=75.0 and -Xlog
  # (without the percentage the JVM takes 25% of the memory limit); no -Xmx/-Xms.
  javaOptions: >-
    -XX:MaxRAMPercentage=75.0 -Xlog:gc::time,uptime
    -Dotel.sdk.disabled=false
    -Dotel.exporter.otlp.endpoint=http://monitoring-opentelemetry-collector.monitoring.svc.cluster.local:4317
    -Dotel.metrics.exporter=otlp
    -Dotel.service.name=zac
```

- Keep the ZAC chart's bundled `opentelemetry-collector` subchart off. Its chart ignores `replicaCount: 0` and deploys a collector pod anyway.
- Without `-Dotel.metrics.exporter=otlp`, ZAC exports traces only.
- What arrives in Prometheus (checked on QA): `job="zac"` (the service name becomes the `job` label, there is no `service_name` label), JVM metrics (`jvm_memory_*`, `jvm_gc_duration_seconds_*`, `jvm_thread_count`, `jvm_class_loaded_total`) and `http_client_request_duration_seconds_*` for ZAC's outgoing calls. ZAC exports no HTTP server metrics (`http_server_*`) with these settings.

---

## Prometheus Scraping — Keycloak

`additionalOptions` in `values.yaml` enables the metrics endpoint. The `keycloak-operator` chart automatically creates a `ServiceMonitor` in the `podiumd` namespace for port 9000 — no additional scrape configuration is required.

```yaml
keycloak:
  additionalOptions:
    - name: metrics-enabled
      value: "true"
```

> The ServiceMonitor is created automatically by the keycloak-operator chart when `metrics-enabled: true`. Do **not** add pod annotations for Prometheus scraping — the ServiceMonitor is the correct discovery method.

---

## Prometheus Scraping — ECK Operator

The ECK operator is a root-level dependency. Configured via `values-enable-observability.yaml`:

```yaml
eck-operator:
  config:
    metrics:
      port: "8080"
  podMonitor:
    enabled: true
    interval: 1m
    scrapeTimeout: 30s
```

---

eck-operator 3.x reads `config.metrics.port` and always ignores the deprecated `config.metricsPort`,
because `metrics.port` always has a value (its default is the string `"0"`): with only `metricsPort` the operator
exposes no metrics and no PodMonitor is rendered.

---

## Prometheus Scraping — OpenBao

`openbao.serverTelemetry.serviceMonitor.enabled: true` (or `openbao.global.serverTelemetry.prometheusOperator`), together with the `metrics` port in `openbao.server.extraPorts` and `openbao.server.service.extraPorts` (both in `values-enable-observability.yaml`; the render fails when the port is missing), adds a
`telemetry` stanza and a metrics-only listener on port 9101 (`metrics_only`,
`unauthenticated_metrics_access`) to `openbao.server.ha.config`. The listener serves only
`/v1/sys/metrics`; the API listener on 8200 keeps requiring a token for metrics, so a public OpenBao
route does not expose them. The subchart's ServiceMonitor scrapes the active node; the PodMonitor
`openbao-standby` (`templates/openbao-podmonitor.yaml`) scrapes the standbys, so a standby that sealed
itself is visible too. With `networkPolicies.enabled`, the monitoring namespace may reach 9101 only.

> Turning the flag on changes the server config, so all OpenBao pods restart. With the Shamir seal
> (`openbao.seal.static.key` empty) every pod comes back **sealed** while its readiness probe still
> reports ready (`sealedcode=200`): run `bao operator unseal` on each pod right after the deploy.
> With the static seal the pods unseal themselves.

---

## Todo — Remaining Metrics (application workloads)

### Solr (SolrCloud)

The `SolrPrometheusExporter` CRD is installed by the solr-operator. The ZAC chart's `solrcloud.yaml`
template does **not** expose a `prometheusExporter` field, so a standalone CR must be created manually.
The solr-operator will pick it up and create a ServiceMonitor automatically.

```yaml
apiVersion: solr.apache.org/v1beta1
kind: SolrPrometheusExporter
metadata:
  name: zac-solr-exporter
  namespace: podiumd
spec:
  solrReference:
    cloud:
      name: zac-solrcloud   # verify: kubectl get solrclouds -n podiumd
  numThreads: 4
  image:
    tag: 9.10.1   # match the SolrCloud version in values.yaml
```

Verify: `kubectl get servicemonitor -n podiumd --context <cluster> | grep solr`, then query `solr_` in Prometheus.

---

### Zookeeper (cluster)

Zookeeper 3.5+ has a built-in Prometheus metrics provider on port `7000`. The ZAC chart's
`solrcloud.yaml` template does **not** pass `spec.conf` to the `ZookeeperCluster` CR — this
requires either a ZAC chart change (upstream) or a manual one-time patch of the CR.

The `ZookeeperCluster` CRD supports a `spec.conf.additionalConfig` map. Patch the live CR:

```bash
kubectl patch zookeepercluster -n podiumd --context <cluster> <name> --type merge -p '{
  "spec": {
    "conf": {
      "additionalConfig": {
        "metricsProvider.className": "org.apache.zookeeper.metrics.prometheus.PrometheusMetricsProvider",
        "metricsProvider.httpPort": "7000",
        "metricsProvider.exportJvmInfo": "true"
      }
    }
  }
}'
```

A ServiceMonitor must be created manually (the pravega operator does not create one):

```yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: zookeeper
  namespace: podiumd
spec:
  selector:
    matchLabels:
      app: zookeeper   # verify: kubectl get pods -n podiumd --show-labels | grep zoo
  endpoints:
    - port: metrics
      path: /metrics
```

---

### Elasticsearch & Kibana (ECK)

ECK-managed Elasticsearch has no native Prometheus endpoint. Deploy `prometheus-community/elasticsearch-exporter`
as a separate release:

```yaml
elasticsearch-exporter:
  es:
    uri: http://kiss-es-http.podiumd.svc.cluster.local:9200   # verify: kubectl get svc -n podiumd | grep es-http
  serviceMonitor:
    enabled: true
    namespace: podiumd
```

Kibana does not have a widely-used standalone exporter. Options:

- Use Elastic Stack monitoring features (beats-based, writes to a monitoring cluster)
- Query Kibana's own `/api/stats` endpoint via a custom scrape job

Verify Elasticsearch: query `elasticsearch_` metrics in Prometheus.
