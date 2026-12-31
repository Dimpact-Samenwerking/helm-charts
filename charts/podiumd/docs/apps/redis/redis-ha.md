# Redis HA — Operator Bug, Label Drift, and Mitigation

## Background

The Redis HA setup uses the [OT-CONTAINER-KIT redis-operator](https://github.com/OT-CONTAINER-KIT/redis-operator) (`quay.io/opstree/redis-operator`) to manage a 3-node Redis replication StatefulSet (`redis-ha`). A Kubernetes Service (`redis-ha-master`) routes writes to the current master by selecting pods labelled `redis-role=master`.

## Known Bug: redis-operator 0.24.0 — empty pod name crash loop

**Affects:** `redis-operator` v0.24.0 and earlier.

**Upstream fix:** [PR #1720](https://github.com/OT-CONTAINER-KIT/redis-operator/pull/1720) — merged 2026-03-26, **released in `0.25.0`** (2026-05-13) and confirmed still present in `0.27.0`, the version currently pinned in `Chart.yaml`.

**Symptoms:** The operator logs repeat every ~60 seconds:

```text
"Error in getting Redis pod IP"
"error":"resource name may not be empty"
stacktrace: getRedisServerIP @ internal/k8sutils/redis.go:50
             CreateMasterSlaveReplication
             reconcileRedis
```

**Root cause:** When all three Redis pods restart simultaneously (e.g. during a Helm upgrade that updates the StatefulSet), `GetRedisReplicationRealMaster()` returns an empty string because at that moment no pod yet has connected slaves (`connected_slaves:0`). That empty string is passed to `getRedisServerIP("")`, which calls the Kubernetes API with an empty resource name and fails.

**Effect:** The operator cannot set up replication topology or apply `redis-role` labels to pods. The `redis-ha-master` Service ends up with no endpoints, causing all dependent apps (openzaak, opennotificaties, kiss, zac, etc.) to hang on first Redis connection and fail their startup/readiness probes.

**Upstream fix summary (PR #1720):** Adds a fallback chain — if the live Redis check returns empty, fall back to `status.masterNode` from the `RedisReplication` CR, then fall back to `masterNodes[0]`.

**Current mitigation:** The `redis-ha-label-master` CronJob described below.

---

## The `redis-ha-label-master` CronJob (since 4.6.4)

`templates/redis-ha-label-master.yaml` defines a CronJob that runs every 2 minutes. Each run:

1. Reads the authoritative master from `RedisReplication.status.masterNode`
2. Compares it to every pod currently carrying `redis-role=master`
3. If exactly that pod carries it — exits immediately (`Labels correct: <pod> is master. Nothing to do.`)
4. If they differ — applies `redis-role=master` to the CR master pod and `redis-role=slave` to the others

With `masterReadinessCheck` on (the default since 4.10.0) the CronJob is also the only thing that
removes a stale master label. After a failover the old master can keep `redis-role=master` for a
while; the readiness check makes it NotReady, and redis-operator v0.27.0 skips pods that aren't
Ready when it fixes role labels. Keep the CronJob enabled as long as the readiness check is on.
With Sentinel (below, the default since 4.11.0 with more than one Redis pod) the chart renders no
CronJob: the sentinel labeller removes stale master labels instead.

Unlike the previous one-shot Job, the CronJob:

- Always reconciles from the CR — no early-exit based on an existing label
- Runs continuously, so label drift is corrected within 2 minutes
- Uses `backoffLimit: 0` and `restartPolicy: Never` — a failed run is discarded; the next scheduled run retries

### Pre-4.6.4 history (one-shot Job)

Before 4.6.4 a Helm post-install/post-upgrade Job handled labelling. It had two gaps:

**Gap 1 — Early exit on existing label:** The job skipped labelling if any pod already carried `redis-role=master`, which silently failed when the label was on the wrong pod or had drifted.

**Gap 2 — One-shot execution (TTL 10 min):** After the job completed and was cleaned up by its `ttlSecondsAfterFinished: 600`, no ongoing process re-applied labels if the operator later failed. This was observed on 2026-04-17:

- Helm upgrade ran → one-shot job applied labels correctly → job TTL'd
- Operator's reconciliation loop continued failing silently
- Pod restarts caused labels to drift; `redis-ha-master` Service lost its endpoint
- All Redis-dependent apps failed to start

**Manual recovery applied (2026-04-17):**

```bash
MASTER_IP=$(kubectl get pod redis-ha-0 -n podiumd -o jsonpath='{.status.podIP}')
kubectl exec -n podiumd redis-ha-1 -c redis-ha -- redis-cli REPLICAOF $MASTER_IP 6379
kubectl exec -n podiumd redis-ha-2 -c redis-ha -- redis-cli REPLICAOF $MASTER_IP 6379
kubectl label pod redis-ha-0 -n podiumd redis-role=master --overwrite
kubectl label pod redis-ha-1 -n podiumd redis-role=slave --overwrite
kubectl label pod redis-ha-2 -n podiumd redis-role=slave --overwrite
```

---

## Known Bug: redis-operator 0.26.x — replication loop after an unreachable pod

**Affects:** `redis-operator` v0.26.0 (PodiumD 4.9.x).

**Upstream fix:** [PR #1843](https://github.com/OT-CONTAINER-KIT/redis-operator/pull/1843)
("skip unreachable RedisReplication pods during role discovery", issue #1842), released in
`0.27.0`, the version in PodiumD 4.10.0.

**Symptoms:** the operator logs these two lines about every 16 seconds, for hours or days:

```text
"Skipping replication reconfiguration because the current master could not be identified"
"Creating redis replication by executing replication creation commands"
```

Every round re-runs `REPLICAOF` on the pods. Each Celery worker blocked on its broker (all
Maykin workers use `redis-ha-master`) then exits with:

```text
Unrecoverable error: ResponseError('UNBLOCKED force unblock from blocking operation, instance state changed (master -> replica?)')
```

So all workers restart over and over. On test-rott (4.9.5, operator v0.26.0) this ran from
17 October 2026 06:58 UTC until the `redis-ha` pods were recreated on 20 October: the
Objecten worker restarted 637 times, Open Archiefbeheer 502, Open Klant 495, Open Zaak 436
and Open Notificaties 131.

**Root cause:** in v0.26.0 one Redis pod that Kubernetes reports as Ready but that does not
answer over Redis (for example after a node fault) makes the role discovery fail, so the
operator never finds the master and keeps reconfiguring replication.

**Mitigation in 4.9.x:** delete the `redis-ha` pods so they restart together, or upgrade to
4.10.0.

---

## Automatic failover (since 4.11.0)

Until 4.11.0 redis-ha had no automatic failover (podiumd-chart-24): when the master pod went,
the operator promoted no replica and waited until the StatefulSet had recreated that pod. After
a pod deletion that took seconds; after a node failure several minutes (5 minutes toleration,
then the zonal disk attaches elsewhere), and every app that writes to Redis failed meanwhile.

With more than one Redis pod and `redis-operator.redis-ha.sentinel.enabled: true` (the default),
the chart adds:

- **Three sentinels** in the `RedisReplication` (`spec.sentinel`; StatefulSet `redis-ha-s`,
  headless Service `redis-ha-s-hl`, image `quay.io/opstree/redis-sentinel`). The operator points
  them at the master. When the master does not answer for 5 seconds
  (`sentinel.downAfterMilliseconds`), a majority of them promotes the replica with the most
  data and points the other pods at it. The sentinels address the pods by hostname, so a
  recreated pod with a new IP is found again; the Redis pods announce their hostname only with
  the operator's `GenerateConfigInInitContainer` feature gate (on in the chart), so the render
  fails when Sentinel is on and the gate off. The sentinels need the redis-operator 0.27.0 CRDs
  or newer; Helm does not upgrade CRDs, so a cluster applies them by hand (the 0.28.1 CRDs:
  [upgrade guide 4.10.4 → 4.10.5, step A1](../../_UPGRADE_PATHS/4.10.4-to-4.10.5-upgrade.md#a1-update-the-redis-operator-crds)).
  The operator's preStop hook on the Redis pods asks
  the sentinels for a failover before a master stops (drain, rollout), so a planned stop loses
  no writes. The sentinels spread over the nodes and have their own PodDisruptionBudget
  (`redis-ha-sentinel`, `maxUnavailable: 1`).
- **The labeller** (Deployment `redis-ha-labeller`, two pods, preferably on different nodes,
  `templates/redis-ha-labeller.yaml` with `files/redis-ha/labeller.sh`). The operator moves the
  `redis-role` labels, and so `redis-ha-master`, only once every Redis and sentinel pod is Ready
  again: after a node failure that is again minutes. Every 2 seconds the labeller asks the
  sentinels for the master; when a majority names a pod, it first removes `redis-role=master`
  from every other pod and then labels that pod master. `redis-ha-master` therefore never
  selects two pods. While no majority agrees it only removes the master label from pods that
  report `role:slave` themselves (otherwise `masterReadinessCheck` keeps such a pod NotReady and
  a rollout can stall on it). It also points a replica at the master when the replica has
  followed another address for 10 seconds, link up or down (the operator links
  replicas by IP and leaves relinking to the sentinels, which do not know a replica that never
  reached the master they monitor). It replaces the `redis-ha-label-master` CronJob, whose master
  (`status.masterNode`) is stale during a failover and could label a returning old master.
- **Fencing of the old master.** Sentinel promotes the replica before it turns the old master
  into a replica, and the old master took writes in between (about 2.5 s on minikube, lost
  when it rejoined). The labeller listens to every sentinel: when the failover leader starts
  choosing a replica (`+failover-state-select-slave`, again at
  `+failover-state-send-slaveof-noone`) it pauses writes on the old master
  (`CLIENT PAUSE WRITE`), and lifts the pause when the failover is aborted. At
  `+promoted-slave` (again at `+switch-master`) it moves the labels, once the new master reports
  `role:master` itself, closes the old master's app connections, makes it a replica of the new
  one and lifts the pause. It closes the
  connections first: `REPLICAOF` answers a client blocked in `BRPOP` with `UNBLOCKED`, which
  Celery treats as fatal. It reaches the old master by pod IP: a terminating pod has already
  lost its DNS name in the headless Service. A write in flight
  waits, then fails on the closed connection instead of being lost, and the apps reconnect
  through `redis-ha-master` to the new master. A pod that still reports `role:master` 10 s
  after the sentinels named another is fenced the same way, again on every pass until it
  confirms `REPLICAOF`.

Hosting-standard exception: the sentinel pods have no readiness or liveness probe and a
writable root filesystem. redis-operator 0.27 offers neither a probe nor a volume for them
(`spec.sentinel`), and the image writes `/etc/redis/sentinel.conf` at start. They run as uid
1000, non-root, with all capabilities dropped, `RuntimeDefault` seccomp, requests and limits.

The apps keep connecting to `redis-ha-master:6379`; they need no Sentinel client.
`masterReadinessCheck` stays: an old master that returns as a replica closes the app
connections it still holds (podiumd-chart-28).

Expected outage of the writes, per failure:

| Failure | Outage | Writes lost |
| --- | --- | --- |
| Master pod stopped by Kubernetes (drain, rollout, `kubectl delete pod` without `--force`) | 1 to 3 seconds (minikube, and a node drain on a 3-node AKS cluster): the preStop failover; writes wait during the switch | none: the old master is paused before the promotion |
| Master process or container dies (OOM kill), master node fails, forced pod deletion, master pod stopped together with a sentinel | about 10 seconds: 5 s until the sentinels call it down, the failover, the labeller (9 s measured; a failed node adds up to 3 s of timeouts per check) | the writes the replicas had not received yet: [Writes lost at a failover](#writes-lost-at-a-failover) |
| Network partition that cuts the master off from the sentinels' majority | as above for apps on the majority side | also the writes that apps on the master's side still send to the old master; they are dropped when it rejoins as a replica |
| A replica or one sentinel | none | none |
| Two of three nodes, or two sentinels | no failover: Redis is down until a pod returns, as before 4.11.0 | as above |

Every master change shows in the labeller's log (`kubectl --context "$CTX" -n "$NS" logs deploy/redis-ha-labeller`):
`master change: <pod> is master behind redis-ha-master (labelled master before: <pod>)`, with
the time. The sentinels log `+switch-master`.
A failover logs that line a few times within seconds, once per sentinel event. While a
sentinel is replaced the labeller may log `no master agreed by 2 of 3 sentinels`, and
`2 of 3 sentinels agree again on master <pod>, after <n>s without agreement` when the
majority is back.

After node maintenance, check that the sentinels are on three nodes again
(`kubectl --context "$CTX" -n "$NS" get pods -l role=sentinel -o wide`), and the two labeller
pods on two nodes (`kubectl --context "$CTX" -n "$NS" get pods
-l app.kubernetes.io/name=redis-ha-labeller -o wide`): on one node that also holds the master,
a failure of that node leaves nothing to move `redis-ha-master` until the operator does,
minutes later. The spread is a preference
(`whenUnsatisfiable: ScheduleAnyway`), so a sentinel that a drain moved stays on its new node
after the uncordon, next to another sentinel; a failure of that node then leaves one sentinel,
and no failover. Delete one of the two (`kubectl --context "$CTX" -n "$NS" delete pod
redis-ha-s-<n>`, or one labeller pod; on aks-blue through the pipeline) and it is recreated on
another node. The spread is not required
(`DoNotSchedule`), because a cluster with fewer schedulable nodes than sentinels, or with
tainted node pools that the sentinels cannot use, would then leave a sentinel Pending, and the
operator updates nothing while a sentinel is not Ready.

With one Redis pod (for example minikube scaled down) there is nothing to fail over to: the chart
renders no sentinels and no labeller, and the CronJob stays. The operator does not delete the
sentinels when `spec.sentinel` goes away (Sentinel turned off, or back to one pod), so the
CronJob deletes StatefulSet `redis-ha-s` and Service `redis-ha-s-hl` on its next run, and it
labels only the Redis pods (`role: replication`), not sentinel pods that are still there.
Turning Sentinel off restarts the Redis pods once: the operator removes the preStop failover
hook and the hostname settings from them. Going from 3 pods back to 1 recreates `redis-ha-0`:
Redis is down for about 35 s (minikube), and the old pod logs `FailedPreStopHook`: its preStop
hook (still the Sentinel one) asks the sentinels for a failover while they are being removed,
and the operator's `redis-cli` call has no timeout, so it waits until the grace period ends.

### Writes lost at a failover

Redis acknowledges a write as soon as the master has it, and sends it to the replicas
afterwards (asynchronous replication). When the master goes without warning, the writes it
acknowledged but had not sent on yet are gone after the takeover: the new master never had them.

- **When:** an unannounced master loss: the Redis process or container is killed (OOM kill), the
  master's node fails, the pod is deleted with `--force`, or the master pod is stopped together
  with a sentinel (its preStop failover needs the sentinels). In a network partition the writes
  that apps still send to the old master are lost as well (table above).
- **Not:** a drain, a rollout or a plain `kubectl delete pod`. The preStop hook fails over first,
  and the old master is paused before the promotion, so the replicas have every write.
- **How much:** what the replicas were behind, usually well under a second of writes. A chaos
  test on a 3-node AKS cluster (master pod and one sentinel deleted) lost 1 of 275 writes that
  `redis-ha-master` had acknowledged; the replicas were 327 and 4,929 bytes behind.

What a lost write means for the apps:

- **Cache:** the entry is missing and the app fetches it again; only that request is slower.
- **Sessions** kept in Redis: the user logs in again.
- **Celery broker:** a task message that was just queued can be lost, and that task does not
  run. A periodic task runs again at its next beat; a one-off task is not retried.

`min-replicas-to-write` and `min-replicas-max-lag` do not close the window: they only refuse
writes when no replica has answered within the lag (seconds), so a write acknowledged within
that lag can still be lost, and they add a write outage when the replicas are gone. Only a client
that waits for the replicas (Redis `WAIT`) or a durable broker would close it. None of the apps
does that, and the chart cannot add it.

## Password (since 4.11.0)

redis-ha and its sentinels require the password in the Secret
`redis-ha-auth` (key `password`). The chart generates it once and keeps it
across upgrades; `redis-operator.redis-ha.auth.password` sets an own one, at
least 16 letters and digits, because the apps put it in their Redis URLs.

- The operator reads it through `kubernetesConfig.redisSecret` (Redis, the
  exporter, the readiness probe and the sentinels' `auth-pass`) and
  `sentinel.redisSecret` (the sentinels' own port).
- Each Maykin app's `podiumdEnvVars` sets `REDIS_PASSWORD` from the Secret, then
  its cache and Celery addresses with `$(REDIS_PASSWORD)`, through the helper
  `podiumd.redisHa.withPassword` on its own `settings.cache` and
  `settings.celery` values. Kubernetes expands `$(REDIS_PASSWORD)` because the
  entry comes earlier in the same list.
- The labeller sends `AUTH` before each command; the Frank!Gateway dashboard's
  oauth2-proxy gets `OAUTH2_PROXY_REDIS_PASSWORD`.
- An environment's own entries go in `<app>.extraEnvVarsAppend`; the app's
  `extraEnvVars` merges them with `podiumdEnvVars`, so they never need to
  repeat the redis-ha entries.

To use redis-cli in a Redis pod: `redis-cli` reads `REDISCLI_AUTH`, which the
operator sets in the pod.

## Failover safeguards (since 4.10.0)

Three settings under `redis-operator.redis-ha` limit what a failover does to the apps:

| Value | Default | Effect |
| --- | --- | --- |
| `topologySpreadConstraints` | `maxSkew: 1` on `kubernetes.io/hostname` and on `topology.kubernetes.io/zone` (since 4.11.0), `ScheduleAnyway` | The Redis pods go to different nodes and zones where possible. `ScheduleAnyway` does not guarantee it: with fewer nodes or zones than pods, or a zonal disk that keeps a pod in its zone, one node or zone fault can take out more than one pod. |
| `pdb` | `enabled: true`, `maxUnavailable: 1` | The operator creates a PodDisruptionBudget: a node drain evicts one Redis pod at a time. |
| `masterReadinessCheck.enabled` | `true` | A pod labelled `redis-role=master` that reports `role:slave` itself is NotReady, so it drops out of the `redis-ha-master` Service (IN-2961). A pod that reports `role:slave` also closes its client connections older than 10 seconds (podiumd-chart-28, below). |

Why the readiness check: the operator sets the new `redis-role=master` label before it removes
the old one. For about half a minute the `redis-ha-master` Service then also points at a
replica, and apps that connect in that window write to a read-only replica (IN-2869). The
check reads the pod's own labels from a downward API volume (`/etc/podinfo/labels`, refreshed
by the kubelet) and compares them with `INFO replication`. A correctly labelled replica is never
NotReady, so StatefulSet rolling updates are not blocked. Without any genuine master the
Service has no endpoints, and apps get a connection error instead of a rejected write.

A connection an app already holds stays when the pod drops out of the Service. On a fresh
install that is the common case (podiumd-chart-28): the operator sets up replication only once
all pods are Ready, and before that it labels every Ready pod `redis-role=master`, because each
is a standalone master. Apps that start early connect through `redis-ha-master` to a pod that
then becomes a replica, and every write over that connection fails with `READONLY`; django-redis
hides the error (`IGNORE_EXCEPTIONS`). So the check also closes, on a pod that reports
`role:slave`, every client connection older than 10 seconds (`CLIENT KILL TYPE normal MAXAGE
10`), and the apps reconnect through `redis-ha-master`. No app uses a replica, and the
operator's, the exporter's and the probe's own connections are younger than that. Holding the
apps back until replication is up is not possible from this chart: their charts have no init
containers. (IN-2962 asks Maykin to reconnect on `READONLY`.)

The spread only applies where the scheduler has a choice. The Redis volumes are zonal disks,
created in the zone of a pod's first node, so an existing pod restarts in the zone of its disk.
When the cluster loses the other nodes of that zone (an autoscaler scale-down), all Redis pods can
end up on one node (podiumd-chart-79). The zone spread (4.11.0) only places new disks; to move an
existing one, recreate a replica with a new volume as described in the 4.10.5 → 4.11.0 upgrade
guide, step E6.

The scheduler only spreads over nodes that carry every topology key of the pod's spread items.
On a multi-node cluster whose nodes have no `topology.kubernetes.io/zone` label, it therefore
ignores the hostname item too; there, set both `topologySpreadConstraints` lists to the hostname
item only. AKS sets the zone label on every node.

---

## Upgrade path

The `redis-operator` subchart has carried PR #1720 since `0.25.0` (see above) — the chart is now on `0.27.0`, so this is no longer pending. The label-master CronJob is a **candidate for removal**
(`redis-operator.redis-ha.labelMasterCronJob.enabled: false`), but this has not been verified in
practice yet: before disabling it, confirm in a test environment that the operator self-heals
correctly after a simultaneous pod restart of all three `redis-ha` pods (e.g. during a Helm upgrade
that touches the StatefulSet). Once verified, disable the CronJob and remove this doc's "Known Bug"
framing (fold the historical context into a changelog note instead).

With `masterReadinessCheck` enabled and Sentinel off, the CronJob must stay: it is what removes
the master label from an old master that the readiness check made NotReady (see above). With
Sentinel on, the labeller does that, and the chart renders no CronJob.

Track: [https://github.com/OT-CONTAINER-KIT/redis-operator/releases](https://github.com/OT-CONTAINER-KIT/redis-operator/releases)
