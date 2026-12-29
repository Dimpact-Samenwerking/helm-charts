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
  body**. The body is the APISIX route object, written as YAML; the chart
  writes it as JSON into that class's `apisix.json`. Everything APISIX accepts
  in a route is valid here — plugins, `hosts`, `methods` and so on — except a
  reference to another APISIX object (`upstream_id`, `service_id`,
  `plugin_config_id`, a `consumer_group_id`): those objects cannot exist, so the
  render fails. Write the upstream and the plugins in the route itself.
- The id must match `^[a-zA-Z0-9._-]+$`. A body that carries its own `id` must
  agree with the key.
- **Routes are per instance.** `frankgateway.routes` at the shared level is
  rejected: the shared block deep-merges into every class, so a route placed
  there would be served by inway, outway and internal alike.
- `labels: { managed-by: iac }` in the examples is optional. The seed Job used
  it up to 4.10.x; nothing reads it now, and leaving it in does no harm.

## How a route reaches the gateway

The render writes the routes of a class to `apisix.json` in the ConfigMap
`frankgateway-<class>-config`, together with the global rules (`lvbag-accept-crs`,
`clear-consumer-username` and, with metrics on, `prometheus-metrics`) and the
certificates. The gateway reads that file when it starts. A checksum of it on
the Deployment rolls the pods when it changes, one class at a time and only the
class that changed.

APISIX skips a route it cannot accept, writes an error to its log and serves the
rest. The startup probe therefore asks APISIX for every route by id. When one is
missing the new pod never becomes ready, the rollout stops and the old pods keep
serving the previous routes. To find the cause:

```bash
kubectl --context <ctx> -n <ns> get pods -l app.kubernetes.io/name=frankgateway-<class>
kubectl --context <ctx> -n <ns> describe pod <new pod>     # route <id> is not loaded
kubectl --context <ctx> -n <ns> logs <new pod> | grep 'failed to check'
```

To see what a running gateway serves:

```bash
kubectl --context <ctx> -n <ns> exec deploy/frankgateway-<class> -- \
  wget -qO- http://127.0.0.1:9092/v1/routes
```

The chart's NOTES also list any enabled class that has no routes at all — such a
class answers 404 to everything.

## Adding, changing, removing

Helm layers values files key by key, so with `-f base.yaml -f env.yaml`:

- **add or override** a route: define the id in the later file;
- **change one field** of a route from an earlier file: only that field —
  maps merge key by key;
- **remove** a route: delete it from the file that defines it. After the deploy
  the gateway answers 404 on it. `routes.<id>: null` in a later file does not
  work, the render refuses it.

## Reference bodies

These are the routes the chart shipped before 4.9.1. Copy what your
environment needs; nothing here is applied unless you do.

### outway — external registries (API keys from OpenBao)

The key is fetched **at request time** from OpenBao by
`openbao-secret-header.lua` and set as an upstream header; the value never
appears in the route or in git — see
[`frankgateway-BASICS.md`](frankgateway-BASICS.md). The route needs no
`Accept-Crs`: the global rule `lvbag-accept-crs` sets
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

- `frankgateway.routes.extra` → `frankgateway.instances.<class>.routes`. The
  render fails, naming the key, if the old one is still set.
- The five routes the chart used to ship (BAG, KVK×3, BRP) are **no longer
  applied by the chart**. Copy them from this page into your values, or the
  gateway answers 404 on them.

## Client certificates from OpenBao (outbound mTLS)

Some external APIs want the gateway to present a client certificate (BRP / Haal
Centraal with a PKIoverheid certificate, an ESB, KvK production). The
certificate and key live in **OpenBao and nowhere else**; the gateway reads them
itself, through a reference in the APISIX SSL object that the route names.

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
              verify: true                        # verify the upstream too
```

- **OpenBao:** `bao kv put <mount>/frankgateway/client-certs/brp cert=@chain.pem key=@key.pem`
  — `cert` is the PEM leaf plus intermediates, `key` the PEM private key.
- **Reading:** the SSL object `client-<name>` holds two references,
  `$secret://openbao/gateway/<path>/cert` and `…/key`. The gateway resolves them
  with its reader token when it opens a connection to the upstream.
- **Rotation:** `bao kv put` the new material; it is live within about
  10 minutes (two caches of 5 minutes each), no deploy and no restart. Until
  then the old and the new certificate are used side by side.
- **Failure:** while OpenBao cannot be read, a pod that has read the certificate
  before keeps using it, for as long as it runs. A pod that never read it, for
  example one that started during the outage, cannot present a certificate: the
  route answers an error and the log names the path. The other routes keep
  working, and the deploy does not fail on it.
- **Validation:** a route whose `client_cert_id` names no `clientCertificates`
  entry of its instance fails the render.

### Why the chart ships its own secret readers

APISIX's built-in `vault` reader expects the answer of a kv **v1** engine. The
OpenBao this chart configures uses kv **v2**, where the values sit one level
deeper, so the built-in reader finds nothing. APISIX loads a reader by name, and
the chart adds two in `files/frankgateway/secret/`: `openbao` (kv v1 and v2,
through `openbao-client.lua`) for client certificates, and `file` for the
mounted server certificate.

## Consumer identities from OpenBao (inbound)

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
  the JSON access log carries it as `consumer`. The global rule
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

### Why not APISIX consumers with `key-auth`

`key-auth` on the fingerprint header would also accept the same value from the
`?apikey=` query string, and a fingerprint is public. It has no check on the
certificate's validity period, and adding a consumer would need a deploy. The
request-time Lua reads only the header it is told to, fails closed, and picks up
a change in OpenBao within 300 s.
