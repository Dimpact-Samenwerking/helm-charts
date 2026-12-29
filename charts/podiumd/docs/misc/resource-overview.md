# PodiumD Resource Overview

Resource requests and limits for all chart components. Values reflect the chart defaults (podiumd `values.yaml` combined with sub-chart defaults). Limits marked `-` are not set — the container is burstable.

## Legend

| Symbol | Meaning |
|--------|---------|
| — | Not set (burstable / best-effort) |
| *needs settings* | No defaults exist; must be configured per environment |
| ⚠️ **Increase for production** | Default is sufficient for dev/test but expected to be insufficient under production load |
| `(op)` | Managed by an operator via CRD — not a plain Helm `resources:` field. See section notes for how to configure. |

## PodDisruptionBudget (PDB)

PDBs prevent all pods of a workload from being evicted simultaneously during node maintenance. They are only meaningful for components running **2 or more replicas**.

**PDBs created by operators** (no chart setting needed):

- `redis-ha-replication`: `maxUnavailable: 1` (redis-operator, `redis-operator.redis-ha.pdb`)
- `zac-solr-solrcloud`: `maxUnavailable: 25%` (Solr Operator, SolrCloud `availability.podDisruptionBudget`); with 3 Solr pods one at a time
- `zac-solr-solrcloud-zookeeper`: `maxUnavailable: 1` (ZooKeeper operator, ZookeeperCluster `maxUnavailableReplicas`); 3 ZooKeeper pods by default, so one at a time; an environment with one ZooKeeper pod is not blocked
- `kiss-es-default`, `openinwoner-elasticsearch-es-default`: set by the ECK Operator from the node count and cluster health, and adjusted when `count` changes: one pod at a time while green, no eviction while red; with one node (Open Inwoner's default) `minAvailable: 0`. KISS runs 3 nodes by default

**PDBs rendered by the chart or its sub-charts:**

| Component | PDB | Values |
|-----------|-----|--------|
| openzaak, opennotificaties, objecten, openklant, openformulieren, openinwoner, openarchiefbeheer, openbeheer, openvtb, referentielijsten | `maxUnavailable: 1` | `<component>.pdb` (on by default; with one replica it allows the eviction, so a drain is never blocked) |
| Frank!Gateway gateway, dashboard, shim, oauth2-proxy (per instance) | `maxUnavailable: 1` | `frankgateway.podDisruptionBudget` (on by default; only for a workload with more than one replica) |
| Frank!Gateway etcd | `maxUnavailable: 1` | `frankgateway.etcd.podDisruptionBudget` (on by default, 3 replicas; only with more than one etcd replica) |
| OpenBao | `maxUnavailable: 1` | OpenBao chart, HA mode |
| keycloak | `maxUnavailable: 1` | `keycloak.podDisruptionBudget.enabled` (off by default; only with more than one instance) |

**No PDB:**

- contact-web (KISS). The kiss chart's PDB selector also matches the contact-*-sync CronJob pods, which makes it block node drains; it needs a vendor fix (see `kiss` in `values.yaml`).
- PABC. The pabc chart's PDB selector also matches the pod of its migrations Job, as with KISS; PABC runs one replica anyway (see the proposal below).
- ZAC, ITA and OMC: their charts in this release have no PDB template.

> Components with a single replica (ClamAV, ZAC, workers, beats, nginx sidecars, operators) should **not** have a PDB with `minAvailable: 1` — it would block node drains entirely. `maxUnavailable: 1` never blocks a drain, but protects only a workload with 2 or more replicas.

### Proposal for production (podiumd-chart-8)

A node drain or a cluster-autoscaler scale-down evicts a single-replica pod, and the component is down until the new pod is Ready. Production should run each user-facing component with 2 replicas and `maxUnavailable: 1`. The table lists what blocks it per component.

| Component | Today (chart defaults) | Production proposal | Blocked by |
|-----------|------------------------|---------------------|------------|
| Open Zaak, Open Notificaties, Objecten, Open Klant, Open Formulieren, Open Inwoner | 2 web replicas, PDB | as today | nothing; Celery beat has its own `beat.replicaCount` and stays at 1 |
| Open Beheer, Open VTB | 2 web replicas, PDB | as today | nothing |
| Open Archiefbeheer, Referentielijsten | 1 replica, PDB | 2 replicas | nothing known; the PDB protects from the second replica on |
| Keycloak | 2 instances, no PDB | `keycloak.podDisruptionBudget.enabled: true` | agreement with SSC (podiumd-chart-7) |
| PABC | 1 replica, no PDB | 2 replicas, PDB | shared ASP.NET Data Protection keys (the pabc chart has no setting for them); the chart's PDB selector also matches its migrations Job pod |
| ITA | 1 replica, no PDB | 2 replicas, PDB | shared ASP.NET Data Protection keys; no PDB template in the ITA chart |
| ZAC | 1 replica, no PDB | 2 replicas, PDB | ZAC session handling: no session affinity or shared sessions; the zac chart in this release has no PDB template (a later zac chart has one) |
| KISS contact-web | 2 replicas, no PDB | PDB | vendor fix of the kiss chart's PDB selector (see above) |
| OMC | 1 replica, no PDB | 2 replicas, PDB | no PDB template in the OMC chart |

---

## Keycloak

Default replicas: **2**

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit | Notes |
|-----------|-------------|-------------|-----------|-----------|-------|
| keycloak `(op)` | 500m | 1700Mi | 1000m | 2Gi | Set via `keycloak.resources` → `spec.resources` in Keycloak CR |

Resources for the main Keycloak container are set via `spec.resources` in the Keycloak CR — this is the supported field provided by the operator. The operator's built-in defaults (when nothing is set) are `1700Mi` request and `2Gi` limit (memory only, no CPU). The chart now explicitly sets these via `keycloak.resources` to also add a CPU request of `500m`.

> ⚠️ **Increase for production**: Suggested memory request `2Gi`, limit `3Gi` for environments with many realms or high SSO load. CPU limit intentionally not set (burstable).

**PDB**: `maxUnavailable: 1` with `keycloak.podDisruptionBudget.enabled: true` (off by default; only with more than one instance). See [PodDisruptionBudget](#poddisruptionbudget-pdb).

### Keycloak Operator

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| keycloak-operator | 100m | 128Mi | 500m | 768Mi |
| job: ensurePodiumdAdminUser | 50m | 64Mi | 200m | 128Mi |
| job: ensureOperatorSa | 50m | 64Mi | 200m | 128Mi |
| job: importPodiumdRealm (kc-config-cli) | 50m | 256Mi | 2 | 512Mi |
| job: importMasterRealm (kc-config-cli) | 50m | 256Mi | 2 | 512Mi |
| job: repairClientScopes (kcadm.sh) | 50m | 256Mi | 2 | 512Mi |

Values keys: `keycloak-operator.operator.resources` (operator pod), `keycloak-operator.jobs.resources` (curl/python/psql job containers), `keycloak-operator.jobs.configCliResources` (kc-config-cli — Spring Boot JVM, needs more memory), `keycloak-operator.jobs.repairClientScopes.resources` (kcadm.sh — JVM).

> Operator memory limit was raised 256Mi → 768Mi (IN-2233: OOMKilled with
> excessive restarts across clusters at 256Mi).

---

## Redis Operator

Redis HA runs **3 replicas** by default (StatefulSet).

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit | Notes |
|-----------|-------------|-------------|-----------|-----------|-------|
| redis-operator | 100m | 128Mi | 500m | 256Mi | |
| redis-ha `(op)` | 100m | 256Mi | 500m | 512Mi | Set via `redis-operator.redis-ha.resources` → RedisReplication CRD |
| redis-ha exporter `(op)` | 10m | 32Mi | 100m | 64Mi | Set via `redis-operator.redis-ha.redisExporter.resources` → RedisReplication CRD (only with `redisExporter.enabled`) |
| redis-ha init busybox `(op)` | 10m | 16Mi | 50m | 32Mi | Set via `redis-operator.redis-ha.initContainerResources` → RedisReplication CRD |
| redis-ha-s sentinel `(op)` ×3 | 10m | 32Mi | 100m | 64Mi | Set via `redis-operator.redis-ha.sentinel.resources` → RedisReplication CRD (only with more than one Redis pod) |
| redis-ha-labeller ×2 | 10m | 32Mi | 100m | 64Mi | `redis-operator.redis-ha.sentinel.labeller.resources` (only with the sentinels) |

> ⚠️ **Increase for production**: Redis holds all Celery task queues and Django caches. Under production load 128Mi per pod may be tight if many tasks are queued simultaneously. Suggested: memory request `256Mi`, limit `512Mi`.

*The operator's PodDisruptionBudget (`redis-operator.redis-ha.pdb`, `maxUnavailable: 1`) protects the Redis pods, and `redis-ha-sentinel` the sentinels: a node drain evicts one at a time.*

---

## Open Zaak

Default replicas: **2** (web), **1** (worker, beat, nginx)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| openzaak | 250m | 512Mi | — | — |
| openzaak-worker | 200m | 1Gi | — | — |
| openzaak-beat | 10m | 160Mi | — | — |
| nginx | 10m | 16Mi | — | — |

> ⚠️ **Increase for production**: The web pod holds Django in-memory state; production zaak volumes can be large. Suggested: CPU request `250m`, memory request `512Mi`. Worker can reach peak usage during bulk document processing — consider `200m / 1Gi`.

**PDB**: `maxUnavailable: 1` for the web deployment, rendered by default (`openzaak.pdb`). See [PodDisruptionBudget](#poddisruptionbudget-pdb).

---

## Open Notificaties

Default replicas: **2** (web), **1** (worker, beat), **1** (RabbitMQ)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| opennotificaties | 100m | 256Mi | — | — |
| opennotificaties-worker | 50m | 386Mi | — | — |
| opennotificaties-beat | 50m | 128Mi | — | — |
| rabbitmq | 300m | 256Mi | — | — |

> ⚠️ **Increase for production**: RabbitMQ memory of 256Mi is low; under high notification throughput it will hit the memory high-watermark and throttle publishers. Suggested: `300m / 512Mi` request, `500m / 1Gi` limit. Worker may also need `100m / 512Mi` under load.

**PDB**: `maxUnavailable: 1` for the web deployment, rendered by default (`opennotificaties.pdb`). See [PodDisruptionBudget](#poddisruptionbudget-pdb).

---

## Objecten

Deployed via the `openobject` chart (aliased to `objecten`), merging the former
separate Objecten + Objecttypen deployments into one — see
`docs/apps/objecten/objecten-BASICS.md` / `docs/apps/objecten/openobject-migration.md`.

Default replicas: **2** (web), **1** (worker)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| objecten | 100m | 256Mi | — | — |
| objecten-worker | 50m | 192Mi | — | — |

**PDB**: `maxUnavailable: 1` for the web deployment, rendered by default (`objecten.pdb`). See [PodDisruptionBudget](#poddisruptionbudget-pdb).

---

## Open Archiefbeheer

Default replicas: **1** (all components)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| openarchiefbeheer | 250m | 256Mi | — | — |
| openarchiefbeheer-worker | 100m | 256Mi | — | — |
| openarchiefbeheer-beat | 50m | 128Mi | — | — |
| openarchiefbeheer-nginx | 10m | 16Mi | — | — |Suggested: worker `100m / 256Mi`, beat `50m / 128Mi`, nginx `10m / 16Mi`.

---

## Open Klant

Default replicas: **2** (web), **1** (worker, nginx)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| openklant | 100m | 300Mi | — | — |
| openklant-worker | 50m | 200Mi | — | — |
| openklant-nginx | 10m | 16Mi | — | — |

**PDB**: `maxUnavailable: 1` for the web deployment, rendered by default (`openklant.pdb`). See [PodDisruptionBudget](#poddisruptionbudget-pdb).

---

## Open Formulieren

Default replicas: **2** (web), **1** (worker, beat, nginx)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| openformulieren | 250m | 1Gi | — | — |
| openformulieren-worker | 200m | 1Gi | — | — |
| openformulieren-beat | 10m | 160Mi | — | — |
| nginx | 10m | 16Mi | — | — |
| job: openformulieren-configure-clamav (opt-in) | 50m | 128Mi | 200m | 256Mi |
| job: openformulieren-configure-customer-interactions (opt-in) | 50m | 128Mi | 200m | 256Mi |

> ⚠️ **Increase for production**: Form submissions can involve PDF generation and file uploads. Suggested: web `250m / 1Gi`, worker `200m / 1Gi`.

**PDB**: `maxUnavailable: 1` for the web deployment, rendered by default (`openformulieren.pdb`). See [PodDisruptionBudget](#poddisruptionbudget-pdb).

---

## Open Inwoner

Default replicas: **2** (web), **1** (worker, beat, celery-monitor, nginx)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| openinwoner | 200m | 1Gi | — | — |
| openinwoner-worker | 200m | 640Mi | — | — |
| openinwoner-beat | 50m | 128Mi | — | — |
| openinwoner-celery-monitor | 50m | 64Mi | — | — |
| nginx | 30m | 8Mi | — | — |
| openinwoner-search-index (init) | — | — | — | — |
| job: openinwoner-configure-clamav (opt-in) | 50m | 128Mi | 200m | 256Mi |

*openinwoner-search-index init container has no resource settings — needs settings.*

**PDB**: `maxUnavailable: 1` for the web deployment, rendered by default (`openinwoner.pdb`). See [PodDisruptionBudget](#poddisruptionbudget-pdb).

### Open Inwoner — Elasticsearch (ECK, per environment)

Configured per environment via `openinwoner.eck-elasticsearch.nodeSets`. The nodeSets come from the environment's values, so the chart sets no resources: give the `elasticsearch` container CPU and memory requests and limits in its `podTemplate` (example in `values.yaml`). Without them ECK sets only 2Gi memory and no CPU.

| Environment | Replicas | CPU Request | Mem Request | CPU Limit | Mem Limit | Notes |
|-------------|----------|-------------|-------------|-----------|-----------|-------|
| ontw-dim1 | 1 | 200m | 1536Mi | 1000m | 1536Mi | `(op)` — set by ECK via nodeSet podTemplate |
| **production (recommended)** | **3** | **500m** | **4Gi** | **2000m** | **4Gi** | `(op)` — set by ECK via nodeSet podTemplate |

> ⚠️ **Increase for production**: A single ES node is a SPOF for search. 3 nodes recommended for production (minimum for a proper quorum). ES JVM heap is automatically set to half of the memory limit, so `4Gi` limit → `2Gi` heap — the standard recommendation for general workloads. Memory request and limit should match to avoid OOM eviction.

**PDB**: set by ECK from the node count and cluster health: `minAvailable: 0` with one node (the default); with more nodes one pod at a time while green. No setting needed. See [PodDisruptionBudget](#poddisruptionbudget-pdb).

---

## KISS Elastic (ECK Operator)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit | Notes |
|-----------|-------------|-------------|-----------|-----------|-------|
| elastic-operator (manager) | 100m | 150Mi | 1000m | 1Gi | |
| elasticsearch | 250m | 2Gi | 2000m | 2Gi | `kiss-eck.eck-elasticsearch.nodeSets[].podTemplate`; memory as the ECK default |
| kibana | 100m | 1Gi | 1000m | 2Gi | `kiss-eck.eck-kibana.podTemplate`; about 700 MiB measured, V8 heap capped at 768 MiB (`NODE_OPTIONS`), the limit leaves room for Reporting's Chromium |
| enterprise-search `(op)` | — | 4Gi | — | 4Gi | Set by ECK operator; configure via EnterpriseSearch CR |
| elastic-internal-init-filesystem (init) `(op)` | 100m | 50Mi | 100m | 50Mi | Set by ECK operator |

*Enterprise Search (disabled since KISS 3.0.0) has no CPU request. An environment that overrides `kiss-eck.eck-elasticsearch.nodeSets` must repeat the `podTemplate` containers, because a list replaces the chart default: `scripts/migrate-eck-resources-4.10.0.py` adds them.*

> ⚠️ **Increase for production**: the KISS Elasticsearch and Kibana defaults above set CPU requests below their limits, which puts the pods in the Burstable QoS class (eviction candidates under node pressure). Suggested for production: ES `500m / 4Gi` (request = limit for Guaranteed QoS), Kibana `200m / 1Gi` (limit 2Gi), Enterprise Search `500m / 4Gi`.

**PDB**: set by ECK from the node count and cluster health: `minAvailable: 2` for the 3-node cluster while green. See [PodDisruptionBudget](#poddisruptionbudget-pdb).

---

## KISS

Default replicas: **2** (contact-web frontend), **1** (adapter, syncJobs)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit | Notes |
|-----------|-------------|-------------|-----------|-----------|-------|
| kiss (frontend) | 100m | 256Mi | — | — | `kiss.resources` |
| adapter (podiumd-adapter) | 10m | 100Mi | — | — | |
| syncJob: kennisbank | 50m | 128Mi | — | — | `kiss.settings.syncJobs.kennisbank.resources` |
| syncJob: smoelenboek (medewerkers) | 50m | 128Mi | — | — | `kiss.settings.syncJobs.smoelenboek.resources` |
| syncJob: vac | 50m | 128Mi | — | — | `kiss.settings.syncJobs.vac.resources` |
| syncJob: website | — | — | — | — | `kiss.settings.syncJobs.website[*].resources` |
| syncJob: sharepoint | — | — | — | — | `kiss.settings.syncJobs.sharepoint[*].resources` |

*website and sharepoint syncJob resources default to `{}` (configured per environment as needed).*

**PDB**: none for contact-web until the vendor fixes the kiss chart's PDB selector. See [PodDisruptionBudget](#poddisruptionbudget-pdb).

---

## ZAC

Default replicas: **1** (all components)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| zac | 100m | 2Gi | — | 2Gi |
| opa (sidecar) | 10m | 20Mi | — | — |
| init-solr-zac-core (init) | 50m | 256Mi | — | — |
| nginx | 50m | 64Mi | — | — |
| office-converter | 100m | 512Mi | — | — |
| signaleren (CronJob) | — | — | — | — |

*signaleren (CronJob) has no resource settings — needs settings.* Suggested: `100m / 256Mi`.

> ZAC chart 1.0.338 defaults: memory request and limit 2Gi, `ephemeral-storage` request and limit 4Gi; the heap is 75% of the memory limit. Raise the limit, not `-Xmx`, for more heap. Suggested for production: `500m` CPU request, no CPU limit. Office converter is CPU-intensive for large DOCX/PDF; consider `500m / 1Gi` on production.

### ZAC — Solr (Operator managed)

Default replicas: **3** (SolrCloud), **3** (Zookeeper)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit | Notes |
|-----------|-------------|-------------|-----------|-----------|-------|
| solr-operator | 100m | 128Mi | 500m | 256Mi | `zac.solr-operator.resources` |
| solrcloud-node `(op)` | 500m | 1Gi | 2000m | 2Gi | `zac.solr-operator.solr.resources` → SolrCloud CRD |
| zookeeper-operator | 50m | 64Mi | 200m | 128Mi | `zac.solr-operator.zookeeper-operator.resources` |
| zookeeper `(op)` | 100m | 256Mi | 500m | 512Mi | `zac.solr-operator.zookeeper-operator.zookeeper.resources` → SolrCloud CRD |

> JVM heap is set via `javaMem` in the ZAC chart (default `Xms512m Xmx768m`). The `solr.resources` and `zookeeper.resources` fields (added in ZAC chart 1.0.204) map to the SolrCloud CRD.
>
> ⚠️ **Increase for production**: Default JVM heap of 512–768Mi is suitable for dev. Production with large ZAAK indices should use `Xms1g Xmx2g`. Container memory limit must be ~1.5× the heap to account for off-heap usage. Suggested: `1000m / 3Gi` per SolrCloud node. Zookeeper: `200m / 512Mi`.

**PDB**: managed by the operators: `maxUnavailable: 25%` for SolrCloud (one pod at a time with 3), `maxUnavailable: 1` for ZooKeeper. See [PodDisruptionBudget](#poddisruptionbudget-pdb).

---

## ZGW Office Addin

Default replicas: **1** (all components)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| frontend | 50m | 64Mi | — | — |
| backend | 100m | 256Mi | — | — |

---

## ITA

Default replicas: **1** (all components)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| internetaakafhandeling-web | — | — | — | — |
| ita-poller (CronJob) | — | — | — | — |

> Since ITA **3.2.0** the subchart exposes real Kubernetes `resources` fields:
> `ita.web.resources` (web deployment) and `ita.poller.resources` (poller
> CronJob); branding moved to its own `web.styling` block. Both default to
> `{}` — the podiumd chart sets no values yet, hence the empty rows. Set them
> per environment.
> (Historical: pre-3.2.0 the subchart had no `resources` field at all and
> `web.resources` was repurposed for branding — that limitation no longer
> applies.)

---

## ClamAV

Default replicas: **1** (StatefulSet)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| clamav | 250m | 2Gi | 1000m | 3Gi |

ClamAV loads its entire virus database into memory (~900Mi). The 2Gi request reflects this well. No PDB — single instance.

---

## API Proxy

Default replicas: **1**

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| nginx | 100m | 128Mi | 500m | 256Mi |

---

## Frank!Gateway

Three traffic-class instances (`inway`, `outway`, `internal`), each at **2**
replicas, sharing one **3**-member etcd. Figures below are per container;
multiply by replicas and by the number of enabled classes.

Requests were set from 7-day peaks measured on jim00 with all three classes
live at QA traffic levels, not carried over from the single-gateway setup.

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| frankgateway (per instance) | 100m | 384Mi | 1 | 1Gi |
| wait-for-etcd (init) | 10m | 16Mi | 100m | 64Mi |
| etcd (per member) | 50m | 192Mi | 500m | 512Mi |
| seed Job | 25m | 32Mi | 250m | 128Mi |
| ssl-sync CronJob | 25m | 32Mi | 250m | 128Mi |
| client-cert-sync CronJob | 25m | 32Mi | 250m | 128Mi |

*The next release retires etcd (with its `wait-for-etcd` init container) and
the `client-cert-sync` CronJob — see
[Changing in the next release](../apps/frankgateway/frankgateway-BASICS.md#changing-in-the-next-release).*

*The gateway memory request is 384Mi and deliberately **not** the 256Mi the
single gateway used: that number sat below the observed peak, which is how a
pod gets evicted first under node memory pressure while looking correctly sized
on paper. CPU is 100m against a measured 8m peak — QA traffic says nothing
about what the inway sees in production, and a request-path proxy is the wrong
place to be stingy with the guaranteed share. ⚠️ **Revisit both once a
production environment has run for a week.***

---

## BRP Personen Mock

Default replicas: **1**

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| brp-personen-mock | 10m | 150Mi | — | — |

*Test environments only.*

---

## PABC

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| pabc | 10m | 384Mi | 200m | 768Mi |

*Enabled by default since PodiumD 4.8.0 (`pabc.enabled: true`); needs an
external database — see [enabling-pabc.md](../apps/pabc/enabling-pabc.md).
Opt out with `pabc.enabled: false`.*

---

## Open VTB

Optional (`openvtb.enabled`, default off). Default replicas: **2**.

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| openvtb | 100m | 256Mi | 500m | 768Mi |
| job: openvtb-config | 50m | 256Mi | 500m | 512Mi |
| openvtb-worker (x1) | 50m | 320Mi | 500m | 512Mi |
| openvtb-beat (x1) | 10m | 256Mi | 200m | 384Mi |

Measured on johnb00: about 260Mi per pod at rest (uWSGI, 2 processes x 2 threads). Worker and beat measured on minikube
(2026-11-19): 295 MiB and 224 MiB.

---

## Setup-configuration checks

Pre-upgrade hook per Maykin-style component with zgw_consumers services
(`setupConfigurationChecks.zgwServices.enabled`, default on).

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| job: `<release>-<app>-service-check` (pre-upgrade) | 10m | 32Mi | 200m | 64Mi |

Values key: `setupConfigurationChecks.zgwServices.resources`.

---

## OMC (NotifyNL)

| Container | CPU Request | Mem Request | CPU Limit | Mem Limit |
|-----------|-------------|-------------|-----------|-----------|
| omc | 250m | 128Mi | 500m | 512Mi |

*Disabled by default (`enabled: false`). Values reflect sub-chart defaults.*
