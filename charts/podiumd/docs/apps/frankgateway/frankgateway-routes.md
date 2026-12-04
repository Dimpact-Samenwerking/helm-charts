# Frank!Gateway — routes come from values

The chart ships **no routes**. Every environment's `podiumd.yaml` is the
complete list of what each traffic class serves; nothing is read from files in
the chart, and there is no deploy-side route tooling. This page is the
reference for writing that list, and it carries the bodies that used to ship
as chart defaults so an environment can copy them.

## The shape

```yaml
frankgateway:
  instances:
    outway:
      routes:
        apiproxy-bag:                         # <- the APISIX route id
          uri: "/lvbag/individuelebevragingen/v2/*"
          labels: { managed-by: iac }
          upstream:
            scheme: https
            pass_host: rewrite
            upstream_host: api.bag.kadaster.nl
            nodes: { "api.bag.kadaster.nl:443": 1 }
            type: roundrobin
```

- `frankgateway.instances.<class>.routes` is a map of **route id → route
  body**. The body is the APISIX Admin API route object, verbatim, written as
  YAML; the seed Job renders it to JSON and `PUT`s it to
  `/apisix/admin/routes/<id>` on that class. Anything APISIX accepts there is
  valid here — plugins, `hosts`, `methods`, `upstream_id`, and so on.
- The id must match `^[a-zA-Z0-9._-]+$` (it is also a ConfigMap key). A body
  that carries its own `id` must agree with the key.
- **Routes are per instance.** `frankgateway.routes` at the shared level is
  rejected: the shared block deep-merges into every class, so a route placed
  there would be seeded into inway, outway and internal alike.
- Put `labels: { managed-by: iac }` on every route you write. It is what
  `seed.prune` uses to tell your routes from ones made by hand through the
  Admin API.

## How a route reaches etcd

This describes 4.9.3 and earlier. The next release retires etcd — see
[Changing in the next release](frankgateway-BASICS.md#changing-in-the-next-release).

APISIX runs in traditional (etcd) mode and reads no route files; the only way
in is the Admin API. The chart's **seed hook** does that: one
post-install/post-upgrade Job per class, `frankgateway-<class>-seed`, with the
rendered bodies in the ConfigMap of the same name. It runs after the gateway
pods are up (it waits for the class's Admin API), and it does, in order:

1. the routes — one idempotent `PUT` per id; zero routes is a valid state and
   the Job still succeeds,
2. **prune** (only when `frankgateway.seed.prune: true`) — every route in etcd
   that carries `managed-by: iac` but is not in this render is deleted; routes
   without the label are never touched,
3. the prometheus `global_rule`, so per-route metrics exist for every route,
4. the data-plane certificate sync, when `tls.sslSync` is on.

`PUT`s overwrite, so every deploy re-applies the full set and a hand-edited
route is put back to what values say. Settings live under `frankgateway.seed`
(`enabled`, `prune`, `job.image`, `job.nodeSelector`, `job.backoffLimit`,
`job.ttlSecondsAfterFinished`), and can be overridden per instance like every
shared key.

Check a run with `kubectl -n podiumd logs job/frankgateway-<class>-seed`: it
prints one `seed: routes/<id> -> 2xx` line per route, and the Admin API's answer
when one is rejected. The chart's NOTES also list any enabled class that has no
routes at all — such a class answers 404 to everything.

## Adding, changing, removing

Helm layers values files key by key, so with `-f base.yaml -f env.yaml`:

- **add or override** a route: define the id in the later file;
- **change one field** of a route from an earlier file: only that field —
  maps merge key by key;
- **remove** a route from the render: set `routes.<id>: null` in the later file;
- **remove it from etcd too**: that needs `seed.prune: true` — off by default,
  so a route dropped from values lingers in etcd until you turn it on or delete
  it by hand.

## Reference bodies

These are the routes the chart shipped before 4.9.1. Copy what your
environment needs; nothing here is applied unless you do.

### outway — external registries (API keys from OpenBao)

The key is fetched **at request time** from OpenBao by
`openbao-secret-header.lua` and set as an upstream header; the value never
appears in the route, in etcd or in git — see
[`frankgateway-BASICS.md`](frankgateway-BASICS.md). The route needs no
`Accept-Crs`: the seed Job's global rule `lvbag-accept-crs` sets
`epsg:28992` on every request under `/lvbag/` that has none (open-zaak-23).
The KVK routes use the
KvK **test** dataset (`/test/` prefix); drop the `proxy-rewrite` for production.

```yaml
frankgateway:
  instances:
    outway:
      routes:
        apiproxy-bag:
          uri: "/lvbag/individuelebevragingen/v2/*"
          name: apiproxy-bag
          labels: { managed-by: iac }
          plugins:
            serverless-pre-function:
              phase: rewrite
              functions:
                - 'local set_secret_header = require("openbao-secret-header") return set_secret_header({ path = "frankgateway", field = "bag_api_key", header = "X-Api-Key" })'
          upstream:
            scheme: https
            pass_host: rewrite
            upstream_host: api.bag.kadaster.nl
            nodes: { "api.bag.kadaster.nl:443": 1 }
            type: roundrobin
        # The three KVK routes differ only in uri and name: one definition,
        # merged three ways with a YAML anchor (Helm's loader resolves it).
        apiproxy-kvk-basic:
          <<: &kvkRoute
            labels: { managed-by: iac }
            plugins:
              proxy-rewrite:
                regex_uri: ["^/(.*)", "/test/$1"]
              serverless-pre-function:
                phase: rewrite
                functions:
                  - 'local set_secret_header = require("openbao-secret-header") return set_secret_header({ path = "frankgateway", field = "kvk_api_key", header = "apikey" })'
            upstream:
              scheme: https
              pass_host: rewrite
              upstream_host: api.kvk.nl
              nodes: { "api.kvk.nl:443": 1 }
              type: roundrobin
          uri: "/api/v1/basisprofielen*"
          name: apiproxy-kvk-basic
        apiproxy-kvk-branch:
          <<: *kvkRoute
          uri: "/api/v1/vestigingsprofielen*"
          name: apiproxy-kvk-branch
        apiproxy-kvk-search:
          <<: *kvkRoute
          uri: "/api/v2/zoeken*"
          name: apiproxy-kvk-search
```

### internal — app to app

For a ZGW API prefer `pass_host: rewrite` with `upstream_host` set to the
application's **public** FQDN: those APIs emit absolute self-referencing URLs,
and a caller cannot resolve a cluster-local one.

```yaml
frankgateway:
  instances:
    internal:
      routes:
        apiproxy-brp:
          uri: "/haalcentraal/api/brp/*"
          name: apiproxy-brp
          labels: { managed-by: iac }
          upstream:
            scheme: http
            pass_host: rewrite
            upstream_host: brp-personen-mock
            nodes: { "brp-personen-mock:5010": 1 }
            type: roundrobin
        internal-openzaak:
          uri: /*
          labels: { managed-by: iac }
          upstream:
            scheme: http
            pass_host: rewrite
            upstream_host: openzaak.<env>.<domain>
            nodes: { "openzaak-nginx.podiumd.svc.cluster.local:80": 1 }
            type: roundrobin
```

### inway — the front door

An inway route matches the environment's own public hostname, which is why it
could never have been a chart file. The re-encrypting front door (NGF with a
`BackendTLSPolicy`) delivers the request with that host intact.

```yaml
frankgateway:
  instances:
    inway:
      routes:
        inbound-openzaak:
          uri: /*
          host: openzaak.<env>.<domain>
          labels: { managed-by: iac }
          upstream:
            type: roundrobin
            scheme: http
            pass_host: pass
            nodes: { "openzaak-nginx.podiumd.svc.cluster.local:80": 1 }
```

## Coming from 4.9.0 or earlier

- `frankgateway.routes.extra` → `frankgateway.instances.<class>.routes`;
  `frankgateway.routes.seed` / `routes.job` → `frankgateway.seed.enabled` /
  `seed.job`. The render fails, naming the key, if the old ones are still set.
- The five routes the chart used to ship (BAG, KVK×3, BRP) are **no longer
  applied by the chart**. Copy them from this page into your values, or the
  next deploy leaves them as they are in etcd (unlabelled from the chart's point
  of view they are not, so `seed.prune` would remove them — turn it on only
  once values are complete).
- The hook objects were renamed from `frankgateway-<class>-apply-routes` /
  `-routes` to `-seed`. Hook ConfigMaps are not release-tracked, so the old
  ones stay behind once: `kubectl -n podiumd delete configmap -l app.kubernetes.io/component=frankgateway-routes`.

## Client certificates from OpenBao (outbound mTLS)

> **Temporary by design — a bridge.**
> Everything in this section and the next (the `client-cert-sync` CronJob,
> `openbao-client.lua`, `openbao-consumer-auth.lua`, and the request-time
> header function for API keys) exists because Frank!Gateway 1.1.0 ran
> APISIX 3.16, where a `$secret://` reference cannot carry an upstream client
> certificate and is unsafe for consumer credentials. Frank!Gateway 1.3.1 runs
> APISIX 3.21, which supports OpenBao references for both certificates and API
> keys; once that is tested on a cluster the sync workaround stops: the
> CronJob and the Lua go, the OpenBao layout
> (`<mount>/frankgateway/…`) and the reader token stay. Do not build on the Lua
> modules' interfaces; treat them as a bridge. See
> [Changing in the next release](frankgateway-BASICS.md#changing-in-the-next-release).

Some external APIs want the gateway to present a client certificate (BRP / Haal
Centraal with a PKIoverheid certificate, an ESB, KvK production). The
certificate and key live in **OpenBao and nowhere else**; the chart pulls them
into an APISIX SSL object that the route references.

```yaml
frankgateway:
  instances:
    outway:
      clientCertificates:
        brp:                                    # -> SSL object id client-brp
          openbaoPath: frankgateway/client-certs/brp
      routes:
        apiproxy-brp:
          uri: "/haalcentraal/api/brp/*"
          labels: { managed-by: iac }
          upstream:
            scheme: https
            pass_host: rewrite
            upstream_host: brp.example.nl
            nodes: { "brp.example.nl:443": 1 }
            type: roundrobin
            tls:
              client_cert_id: client-brp          # the SSL object above
```

The upstream's own certificate is checked for every route of the instance by
`frankgateway.upstreamTls.verify`, not per route: APISIX's
`upstream.tls.verify` only applies to Kafka upstreams. An upstream under a
private CA needs that CA trusted, see
[Trusting a private upstream CA](#trusting-a-private-upstream-ca).

- **OpenBao:** `bao kv put <mount>/frankgateway/client-certs/brp cert=@chain.pem key=@key.pem`
  — `cert` is the PEM leaf plus intermediates, `key` the PEM private key.
- **Sync:** for every instance with `clientCertificates`, the chart renders a
  CronJob `frankgateway-<class>-client-cert-sync` (schedule
  `frankgateway.clientCertSync.schedule`, default every 5 minutes) that reads
  each path with the gateway's reader token and `PUT`s
  `/apisix/admin/ssls/client-<name>` (`type: client`) when the certificate
  changed. The seed Job runs the same sync first, before the routes — APISIX
  rejects a route whose `client_cert_id` does not exist yet.
- **Rotation:** `bao kv put` the new material; it is live within one schedule
  tick, no deploy. Check `kubectl -n podiumd get jobs | grep client-cert-sync`
  and the latest one's log (`unchanged`, or `ssls/client-brp -> 200`).
- **Failure:** if OpenBao cannot be read and an SSL object already exists, the
  sync keeps it and exits 2 — a retained failed CronJob run, and at deploy time
  a warning rather than a failed install. No object to fall back on is a hard
  failure, and the dependent route is rejected: nothing is served with a
  missing certificate.
- **Validation:** a route whose `client_cert_id` names no `clientCertificates`
  entry of its instance fails the render.

### Trusting a private upstream CA

With `upstreamTls.verify: true` (the default) the gateway trusts the system CA
bundle of its image. An upstream whose certificate comes from a private CA
(PKIoverheid Private Services, Staat der Nederlanden Private Root, a
supplier's own CA) then fails with a 502 and `upstream SSL certificate verify
error` in the gateway log. Trust that CA instead of turning `verify` off,
preferably in the chart-wide list, which every component can use:

```yaml
global:
  trustedCAs:
    # CAs shipped in the chart, files/trusted-cas/<name>.pem ...
    bundled:
      - staat-der-nederlanden-private-root-ca-g1
    # ... and/or an environment's own PEM.
    pem: |
      -----BEGIN CERTIFICATE-----
      ...
      -----END CERTIFICATE-----
```

Or for one gateway instance only:

```yaml
frankgateway:
  instances:
    outway:
      upstreamTls:
        # The CA apiproxy trusts today (key defaults to ca.crt) ...
        caBundleSecretRef:
          name: api-proxy-certs
        # ... and/or the PEM itself.
        caBundle: |
          -----BEGIN CERTIFICATE-----
          ...
          -----END CERTIFICATE-----
```

- **How:** APISIX takes one trust file (`apisix.ssl.ssl_trusted_certificate`).
  The `copy-conf` init container writes the image's system bundle plus these
  CAs to `conf/upstream-ca-bundle.pem`, and the config points at it, for both
  nginx (`proxy_ssl_trusted_certificate`) and Lua
  (`lua_ssl_trusted_certificate`). Public upstreams keep working.
- **Change:** a change of `global.trustedCAs`, `caBundle` or the Secret
  reference restarts the gateway pods. A change of the Secret's content does not; restart the
  Deployment after it.
- **Not from OpenBao:** a CA certificate is public, and the file must exist
  before APISIX starts, so reading it from OpenBao would only make OpenBao a
  start-up dependency.
- **Check:** `kubectl -n podiumd logs deploy/frankgateway-outway -c copy-conf`
  shows `upstream-ca-bundle.pem: /etc/ssl/certs/ca-certificates.crt + ...`.

### Why a sync job and not `$secret://`

On APISIX 3.16 (Frank!Gateway 1.1.0), a `$secret://` reference cannot carry
a certificate the gateway presents to an upstream — it is not resolved in
`upstream.tls.client_cert`/`client_key` or through `client_cert_id`. The exact
coverage is in
[`frankgateway-BASICS.md`](frankgateway-BASICS.md#why-the-certificate-is-not-fetched-from-openbao-like-the-api-keys-are).

## Consumer identities from OpenBao (inbound)

> **Temporary by design** — see the note at the top of the previous section.
> `openbao-consumer-auth.lua` is retired in the next release, along with the
> rest of the workaround. One behaviour of it must survive the replacement:
> the validity-period check on the client certificate (`validity`, IN-3445,
> decided on IN-3411). The front door does not check it, so the replacement
> Frank!Gateway OpenBao integration has to, or an expired certificate keeps
> its access until someone removes the fingerprint.

External parties authenticate to the inway with a **client certificate**. The
front door terminates TLS, which proves the caller holds the certificate's
private key, and forwards the certificate's identity in request headers; the
gateway maps that identity to a consumer name using a list kept in
**OpenBao**, at request time — the same mechanism the API keys use, so
onboarding or rotating a consumer needs no deploy. The design, and what was
measured on a real Application Gateway, is in
[`frankgateway-aag-client-certificates.md`](frankgateway-aag-client-certificates.md).

```yaml
frankgateway:
  instances:
    inway:
      routes:
        inbound-openzaak:
          uri: /*
          host: openzaak.<env>.<domain>
          labels: { managed-by: iac }
          plugins:
            serverless-pre-function:
              phase: access
              functions:
                - 'local consumer_auth = require("openbao-consumer-auth") return consumer_auth({ path = "frankgateway/consumers", allow = { "zaaksysteem-x" } })'
          upstream:
            type: roundrobin
            scheme: http
            pass_host: pass
            nodes: { "openzaak-nginx.podiumd.svc.cluster.local:80": 1 }
```

- **OpenBao:** one secret, one field per consumer, the value its certificate's
  SHA-1 fingerprint — or several, comma-separated, so old and new certificates
  overlap during a rotation:
  `bao kv patch <mount>/frankgateway/consumers zaaksysteem-x=ab12…ef,98fe…01`.
  Removing a field revokes the consumer. Changes are live within 300 s (the
  gateway's cache). The cache is per nginx worker, so inside those 300 s the
  old and the new list answer side by side; after 300 s every worker has the
  new one.
- **Options:** `path` (required), `header` (default `X-Client-Cert-Fingerprint`),
  `verificationHeader` (when set, must read `SUCCESS`; only behind a front
  door in strict mode, leave it unset in passthrough mode), `allow` (consumer names
  this route admits; omit to admit every known consumer), `stale_ttl` (seconds
  the last-good list is served while OpenBao is unreachable; default 3600, `0`
  to fail closed at once — the copy is per gateway pod, so one successful read
  since the pod started covers every worker in it), `validity` (default
  `true`: the certificate PEM in `certHeader` is parsed and the request
  refused outside its notBefore..notAfter; `false` only behind a front door
  that cannot forward the PEM), `certHeader` (default `X-Client-Cert`; the
  PEM, URL-encoded or plain, leaf first). Values are compared
  case-insensitively with colons and spaces removed, so forwarding the
  certificate **subject** instead and listing subject DNs works the same way;
  several DNs for one consumer are separated by `;`, because a DN contains
  commas itself.
- **Answers:** 401 without an identity or with an unknown one, 403 for a known
  consumer not in `allow`, with `validity` 401 for a known, allowed consumer
  whose certificate is expired, not yet valid, missing from `certHeader`,
  unreadable or not the one the fingerprint names (`error` in the body says
  which), 503 when OpenBao is unreachable and no last-good list is within
  `stale_ttl`. On success the upstream receives `X-Consumer-Username`, and
  the JSON access log carries it as `consumer`. The seed Job's global rule
  `clear-consumer-username` removes a caller's own `X-Consumer-Username` on
  every route first, so the header and the log field only ever name a
  consumer the gateway authenticated; without an auth plugin `consumer` is
  empty.
- **What is and is not checked.** The fingerprint pins one certificate and the
  front door's TLS handshake proves possession of its private key, so a CA
  chain check would add no authentication and there is none: any CA, allow
  list in OpenBao (architecture decision, IN-3287). The validity period is
  checked here (`validity`) because nothing else on the path reads it: the
  front door runs in passthrough mode and forwards an expired certificate like
  any other, and a registered fingerprint would otherwise keep working until
  someone removes it. When the identity header is a SHA-1 fingerprint the PEM
  must be the certificate it names (a mismatch is a broken rewrite rule, not a
  caller); with a subject identity the PEM is checked for its validity period
  only. Revocation is still removal from OpenBao; there is no CRL or OCSP on
  the path. The gateway's own clock decides, so an expired certificate
  answers 401 from the minute it expires, not from the next cache refresh.
- **Only on the inway.** The function trusts the header. That is sound only
  behind a front door that completed the TLS handshake with that certificate
  and overwrites the header on every request, with the inway reachable through
  nothing else
  (`networkPolicies.ingressNamespace`); the render refuses the function on any
  other class.

### What the front door must send

For the Azure Application Gateway that fronts the environments (owned by the
hosting partner): mutual authentication in **passthrough** mode on the API
listener's SSL profile (the client certificate is requested, not validated:
any CA; architecture decision IN-3287), and a **rewrite rule set** on that
listener's routing rule that writes these request headers from server
variables. The same headers are removed on every other listener.

| Header | Server variable | As the inway receives it (measured on ontw-dim1) |
|---|---|---|
| `X-Client-Cert` | `{var_client_certificate}` | the leaf certificate only, also when the client sent a chain; PEM, URL-encoded (`%20`, `%0A`, `%2B`, `%2F`, `%3D`), about 1.9 KB for an RSA 2048 leaf — read by `validity` |
| `X-Client-Cert-Fingerprint` | `{var_client_certificate_fingerprint}` | **SHA-1**, 40 hex characters, lower case, no colons — the value to list in OpenBao |
| `X-Client-Cert-Subject` | `{var_client_certificate_subject}` | subject DN, comma-separated without spaces, country first (`C=NL,O=…,CN=…`); optional, for subject-based matching |
| `X-Client-Cert-Issuer` | `{var_client_certificate_issuer}` | issuer DN, same format; informational |

Without a client certificate all four headers are absent, and a header of that
name sent by the caller is dropped. `X-Client-Cert-Verification` is not sent in
passthrough mode, so `verificationHeader` stays unset.

In passthrough mode the Application Gateway checks nothing about the
certificate: one from an unknown CA, an expired one and a server-only one are
all forwarded. The consumer list in OpenBao and the validity check on the
inway are the only gates. Measured on ontw-dim1 (IN-3411); the full
measurement is in
[`frankgateway-aag-test-round-ontw-dim1.md`](frankgateway-aag-test-round-ontw-dim1.md#header-contract).

Application Gateway cannot pass TLS through (it is a terminating proxy), so the
existing chain stays as it is: it re-encrypts to NGINX Gateway Fabric, which
re-encrypts to the inway on 9443 (`BackendTLSPolicy`); on ontw-dim1 that last
hop was plain HTTP on 9080 during the test round. Nothing on the AKS side
changes for mTLS traffic; only the headers are new. Because the gateway sets
them on every request, a caller cannot forge one — provided the inway is not
reachable by any other path.

### Why not APISIX consumers with `$secret://` keys

It would be the idiomatic way, and it is the way to go now that Frank!Gateway
1.3.1 runs APISIX 3.21 (from 3.18 on), once it is tested on a cluster. On 3.16
the consumer path caches a resolved key for up to an hour,
and a failed OpenBao read leaves the literal `$secret://…` string as the key —
silently. `key-auth` on the fingerprint header would also accept the same value
from the `?apikey=` query string, which cannot be disabled, and a fingerprint is
public. The request-time Lua fails closed, refreshes in 300 s, and reads only
the header it is told to.
