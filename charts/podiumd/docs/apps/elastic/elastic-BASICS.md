# Elastic (ECK stack) — Basics

## Management summary

PodiumD uses Elasticsearch as its search engine. The KISS contact application
searches knowledge-base articles and websites through it, and Open Inwoner uses
it to let residents search the portal. Instead of running these search clusters
by hand, PodiumD ships one central "operator" (Elastic Cloud on Kubernetes,
ECK) that automatically creates and maintains the Elasticsearch clusters inside
the Kubernetes cluster. It needs no database and no public web address — it is
only reachable by the other PodiumD applications. Footprint is significant:
the two search clusters together use roughly 6–8 GB of memory in a typical
environment, so plan node capacity accordingly.

## What it is

Upstream: [Elastic Cloud on Kubernetes (ECK)](https://github.com/elastic/cloud-on-k8s),
deployed via Elastic's official Helm charts from `https://helm.elastic.co`:

- **`eck-operator`** (chart 3.4.0, image `elastic/eck-operator:3.4.0`) — the
  central operator, one `elastic-operator` StatefulSet (1 pod) that watches the
  release namespace (`eck-operator.managedNamespaces`, default `[podiumd]` — set
  this to the namespace you deploy into; see
  [deploying-to-a-custom-namespace.md](../../misc/deploying-to-a-custom-namespace.md)) and
  reconciles all `Elasticsearch` and `Kibana` custom resources there
  (`EnterpriseSearch` CRDs remain installed but no KISS CR is deployed since
  KISS 3.0.0). The chart also installs the 12 `*.k8s.elastic.co` CRDs
  (`installCRDs: true`, annotated `helm.sh/resource-policy: keep`).
- **`kiss-eck`** (PodiumD's own template `templates/kiss-eck.yaml`, values under
  `kiss-eck.eck-*`) — renders the KISS custom resources: `Elasticsearch` named
  `kiss` (nodeSet `default`, 3 nodes → StatefulSet `kiss-es-default`) and
  `Kibana` `kiss` (pod `kiss-kb-*`). Each resource has a digest-pinned image
  block (`kiss-eck.eck-elasticsearch.image`, `…eck-kibana.image`,
  `…eck-enterprise-search.image`); `spec.version` is the tag's version part.
  On an environment with an ACR, override only `image.repository`, as for every
  other image. `EnterpriseSearch` is disabled since KISS 3.0.0 — KISS
  queries the `search-*` Elasticsearch indices directly; websites are crawled
  by the Elastic Open Crawler running as a CronJob per site.
- **`openinwoner-elasticsearch`** — a second `Elasticsearch` CR (version
  **9.2.0**) rendered by the `openinwoner` subchart
  (`openinwoner.eck-elasticsearch`), 1 node on ontw/dim1 and 2 on accp,
  reconciled by the same central operator. The openinwoner subchart bundles its
  own `eck-operator`; it MUST stay disabled (`openinwoner.eck-operator.enabled:
  false`) or two operators fight over the same namespace.

Runtime components in the `podiumd` namespace: `elastic-operator-0`
(operator), `kiss-es-default-{0,1,2}` (ES data/master/ingest nodes),
`kiss-kb-*` (Kibana),
`openinwoner-elasticsearch-es-default-{0..n}` (Open Inwoner ES nodes).

Enablement: the current chart enables the stack by default —
`eck-operator.enabled: true` (dependency condition) and `kiss-eck.enabled: true`
(template condition, with `kiss-eck.eck-*.enabled` per resource) are set in
`values.yaml`, and a default render emits the operator and the KISS
`Elasticsearch` and `Kibana` CRs (`EnterpriseSearch` is off by default). Note the legacy line `tags:
eck-operator.enabled: false` at the top of `values.yaml`: it is a stale flat
tag key that does not match the Chart.yaml tag name (`eck-operator`), and Helm
conditions override tags anyway — the `eck-operator.enabled` condition is what
actually decides. Environments that already run a standalone `elastic-operator`
release should set `eck-operator.enabled: false` and keep it
(see the migration runbook).

## Required resources

### Database

None. Elasticsearch stores its indices on its own PVCs; there is no PostgreSQL
database, Secret or ConfigMap contract for this stack.

### Storage

Yes — but **not** the usual `podiumd-standard` Azure Files pattern. The ECK
operator creates one `ReadWriteOnce` PVC per Elasticsearch node from the CR's
`volumeClaimTemplates`:

- `elasticsearch-data-kiss-es-default-{0,1,2}` (KISS)
- `elasticsearch-data-openinwoner-elasticsearch-es-default-{0..n}` (Open Inwoner)

The chart leaves `volumeClaimTemplates` unset for KISS, so the ECK default
applies (a 1Gi `elasticsearch-data` claim per node on the cluster default
StorageClass); the commented examples in `values.yaml` show how to set an
explicit size/class (e.g. `managed-csi`, 8Gi) per environment. **Warning:**
`volumeClaimTemplates` is immutable on the underlying StatefulSet — during
upgrades keep it identical to the existing PVCs; resizing requires a manual
StatefulSet recreate or snapshot/restore (see the migration runbook).

Kibana and the operator itself are stateless (no PVC).

### Routing / exposure (NGINX Gateway Fabric)

Cluster-internal only — no HTTPRoute and no public hostname. Other apps reach
the stack via the ECK-generated ClusterIP services:

- `kiss-es-http.<namespace>.svc.cluster.local:9200` (HTTPS, ECK self-signed cert)
- `kiss-kb-http.<namespace>.svc.cluster.local:5601` (Kibana) — the chart wires
  this by the bare service name `kiss-kb-http:5601` so it follows the namespace
- `openinwoner-elasticsearch-es-http.<namespace>.svc.cluster.local:9200`
  (HTTP — self-signed TLS is disabled for this CR in the chart)

### Other dependencies

- **Consumers:** KISS connects via `kiss.settings.elastic.baseUrl` /
  `username` (default `elastic`) / `password` (Secret `kiss-es-elastic-user`);
  the Elastic Open Crawler writes website content directly to the `search-*`
  Elasticsearch indices. Open Inwoner's web/worker pods use the
  `openinwoner-elasticsearch` cluster for portal search
  (`openinwoner-search-index` init container builds the index). The KISS sync
  jobs (`kiss-elastic-sync`) feed the structured knowledge base.
- **Credentials:** ECK generates the built-in `elastic` superuser password in
  Secrets `kiss-es-elastic-user` and
  `openinwoner-elasticsearch-es-elastic-user`.
- **CRDs / RBAC:** the 12 `*.k8s.elastic.co` CRDs are cluster-scoped, so the
  deploying identity needs cluster-scope RBAC (SSC pipeline: `useClusterAdmin:
  true`). Clusters with pre-4.8.0 CRDs need the one-time adoption script
  `charts/podiumd/scripts/pre-upgrade-prep-4.8.0.sh` before the first deploy.
- **Observability (optional):** `values-enable-observability.yaml` enables the
  operator `podMonitor` (requires the Prometheus Operator `PodMonitor` CRD).
- No Redis, no Keycloak client, no Open Zaak / Open Notificaties registration.

## CPU and memory

Chart defaults (from `values.yaml` and `docs/misc/resource-overview.md`; `(op)` =
injected by the ECK operator, tunable via the CR's `podTemplate`):

| Container | CPU request | Mem request | CPU limit | Mem limit | Notes |
|---|---|---|---|---|---|
| elastic-operator (manager) | 100m | 150Mi | 1000m | 1Gi | |
| kiss elasticsearch (x3) `(op)` | not set (burstable) | 2Gi | not set | 2Gi | via `kiss-eck.eck-elasticsearch` nodeSet podTemplate |
| kiss kibana `(op)` | not set (burstable) | 1Gi | not set | 1Gi | via Kibana CR podTemplate |
| elastic-internal-init-filesystem (init) `(op)` | 100m | 50Mi | 100m | 50Mi | set by operator |
| openinwoner elasticsearch (ontw-dim1, 1 node) | 200m | 1536Mi | 1000m | 1536Mi | per-env via `openinwoner.eck-elasticsearch.nodeSets` |

**Observed usage** (kubectl top, 2026-07-10): on ontw the ES data nodes sit at
16–27m / 1674–1744Mi each (x3), Kibana at
11m / 630Mi, the operator at 4m / 69Mi and the Open Inwoner ES node at
14m / 1509Mi. accp is nearly identical (ES ~1750Mi x3,
kiss-kb 688Mi, operator 123Mi, OIP ES x2 at 1563–1594Mi). Memory sits close to
the request/limit (JVM heap is sized from the limit), CPU is near-idle at
dev/accp load — treat CPU as baseline, not peak.

**Increase for production** (flagged in `resource-overview.md`): the KISS ES and Kibana containers have only memory limits and no CPU
requests, putting them in the Burstable QoS class (eviction candidates under
node pressure). Suggested production settings: ES `500m / 4Gi`
(request = limit for Guaranteed QoS), Kibana `200m / 1Gi`. For Open Inwoner ES, production recommendation is 3 nodes at
`500m / 4Gi` request, `2000m / 4Gi` limit — a single node is a SPOF for
search. PDBs are managed by ECK, which follows the node count and cluster
health: one pod at a time while green, so `minAvailable: 2` for KISS's 3
nodes, and `minAvailable: 0` for a single node (Open Inwoner's default).

## Integrating Elastic (ECK) as a new app

The operator is shared: a new PodiumD application that needs its own search
cluster does not install another operator, it only adds an `Elasticsearch`
custom resource (the Open Inwoner pattern).

1. **Ensure the central operator is enabled** for the environment:
   `eck-operator.enabled: true` with `eck-operator.managedNamespaces` set to the
   namespace where the new CR will live (default `[podiumd]`). On
   clusters with pre-existing ECK CRDs, run
   `charts/podiumd/scripts/pre-upgrade-prep-4.8.0.sh --context <ctx>` once
   before deploying; verify afterwards with
   `kubectl get crd -o name | grep -c 'k8s.elastic.co'` (must print 12).
2. **Add an `Elasticsearch` CR.** Either give the app's subchart an
   `eck-elasticsearch` dependency (as `openinwoner` does) or render it from a
   PodiumD template with an image block (as `templates/kiss-eck.yaml` does). Set `fullnameOverride` /
   CR name deliberately — it determines the StatefulSet, PVC, Service and
   Secret names (`<name>-es-<nodeset>`, `elasticsearch-data-<name>-es-<nodeset>-N`,
   `<name>-es-http`, `<name>-es-elastic-user`) — and pin the version explicitly:
   `version` for an `eck-elasticsearch` dependency, or `image.tag`
   (`<version>@sha256:<digest>`) for a template like `kiss-eck.yaml`, which
   takes `spec.version` from the tag and refuses a `version` key.
3. **Configure `nodeSets` per environment**: `count` (1 for dev, 3 for
   production HA), `node.roles`, `node.store.allow_mmap: false` (required on
   AKS without vm.max_map_count tuning), pod resources in `podTemplate`
   (without `ES_JAVA_OPTS`, Elasticsearch sizes its heap to half the memory
   limit; if set, keep it at most half), and an explicit `volumeClaimTemplates` (size + storageClass).
   Keep the nodeSet name stable (`default`) — renaming it makes ECK build a
   new StatefulSet and rebalance all data.
4. **Wire the consumer app** to `<name>-es-http:9200` (or `<name>-es-http.<namespace>.svc.cluster.local:9200`)
   with the `elastic` user password from Secret `<name>-es-elastic-user`
   (disable `http.tls.selfSignedCertificate` in the CR if the client cannot
   handle ECK's self-signed cert, as openinwoner does).
5. **No DNS/HTTPRoute step** — keep the cluster internal.
6. **Verify:** the `Elasticsearch` CR reports health `green`
   (`kubectl get elasticsearch -n podiumd`), the PVCs are bound, and the
   operator stays up — check `kubectl get pod elastic-operator-0 -n podiumd`
   restart count after 5+ minutes (the missing-CRD failure mode crashloops on
   a ~2 minute cycle and can intermittently pass a `helm --wait`).

## Related documents

- [migrating-to-eck-stack.md](migrating-to-eck-stack.md) — runbook for the
  4.8.0 move from the legacy `kisselastic` subchart to the central
  `eck-operator` + `kiss-eck` (eck-stack) charts: resource-name preservation,
  volumeClaimTemplates pitfalls, one-time CRD adoption, validation and
  rollback.
