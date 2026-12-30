{{/*
Expand the name of the chart.
*/}}
{{- define "podiumd.name" -}}
{{- default .Chart.Name .Values.nameOverride | trunc 63 | trimSuffix "-" }}
{{- end }}

{{/*
Create a default fully qualified app name.
We truncate at 63 chars because some Kubernetes name fields are limited to this (by the DNS naming spec).
If release name contains chart name it will be used as a full name.
*/}}
{{- define "podiumd.fullname" -}}
{{- if .Values.fullnameOverride }}
{{- .Values.fullnameOverride | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- $name := default .Chart.Name .Values.nameOverride }}
{{- if contains $name .Release.Name }}
{{- .Release.Name | trunc 63 | trimSuffix "-" }}
{{- else }}
{{- printf "%s-%s" .Release.Name $name | trunc 63 | trimSuffix "-" }}
{{- end }}
{{- end }}
{{- end }}

{{/*
Create chart name and version as used by the chart label.
*/}}
{{/*
Chart name+version for the helm.sh/chart label.

Truncated to 63 chars (the label-value limit), then stripped of any trailing
characters a label may not end with. The stock helm scaffold only trims "-",
which is not enough: a long snapshot version from a branch name can land the
cut on a "." and produce an invalid label, failing the whole release at
admission time with an error that points at whichever object happened to be
applied first (in practice a pre-upgrade hook Job) rather than at the version
string that actually caused it.
*/}}
{{- define "podiumd.chart" -}}
{{- $c := printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 -}}
{{- regexReplaceAll "[^a-zA-Z0-9]+$" $c "" -}}
{{- end }}

{{/*
Common labels
*/}}
{{- define "podiumd.labels" -}}
helm.sh/chart: {{ include "podiumd.chart" . }}
{{ include "podiumd.selectorLabels" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Selector labels
*/}}
{{- define "podiumd.selectorLabels" -}}
app.kubernetes.io/name: {{ include "podiumd.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Create the name of the service account to use
*/}}
{{- define "podiumd.serviceAccountName" -}}
{{- if .Values.serviceAccount.create }}
{{- default (include "podiumd.fullname" .) .Values.serviceAccount.name }}
{{- else }}
{{- default "default" .Values.serviceAccount.name }}
{{- end }}
{{- end }}

{{/*
Frontend labels
*/}}
{{- define "podiumd.labelsFrontend" -}}
helm.sh/chart: {{ include "podiumd.chart" . }}
{{ include "podiumd.selectorLabelsFrontend" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Frontend selector labels
*/}}
{{- define "podiumd.selectorLabelsFrontend" -}}
app.kubernetes.io/name: {{ include "podiumd.name" . }}-frontend
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Adapter labels
*/}}
{{- define "podiumd.labelsAdapter" -}}
helm.sh/chart: {{ include "podiumd.chart" . }}
{{ include "podiumd.selectorLabelsAdapter" . }}
{{- if .Chart.AppVersion }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
Adapter selector labels
*/}}
{{- define "podiumd.selectorLabelsAdapter" -}}
app.kubernetes.io/name: {{ include "podiumd.name" . }}-adapter
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end }}

{{/*
Common labels with an explicit app.kubernetes.io/name override — for
sub-components (e.g. frankgateway's shim/oauth2-proxy/etcd/dashboard) that
need a name distinct from the chart-wide default. Unlike labelsFrontend /
labelsAdapter above, the override name is a call-site argument rather than a
fixed suffix, and it replaces app.kubernetes.io/name outright instead of
relying on a second, later occurrence of the same key winning in rendered
YAML.
Usage: {{ include "podiumd.labelsNamed" (dict "context" $ "name" "frankgateway-shim") }}
*/}}
{{- define "podiumd.labelsNamed" -}}
helm.sh/chart: {{ include "podiumd.chart" .context }}
{{ include "podiumd.selectorLabelsNamed" . }}
{{- if .context.Chart.AppVersion }}
app.kubernetes.io/version: {{ .context.Chart.AppVersion | quote }}
{{- end }}
app.kubernetes.io/managed-by: {{ .context.Release.Service }}
{{- end }}

{{/*
Selector labels with an explicit app.kubernetes.io/name override — see
podiumd.labelsNamed.
*/}}
{{- define "podiumd.selectorLabelsNamed" -}}
app.kubernetes.io/name: {{ .name }}
app.kubernetes.io/instance: {{ .context.Release.Name }}
{{- end }}

{{/*
The Keycloak database, as the Keycloak CR's spec.db: keycloak.db with
keycloak.externalDatabase and keycloak.secretsName as fallbacks. Returns YAML.
*/}}
{{- define "podiumd.keycloak.db" -}}
{{- $kc := .Values.keycloak -}}
{{- $db := $kc.db | default dict -}}
{{- $ext := $kc.externalDatabase | default dict -}}
vendor: {{ coalesce $db.vendor $ext.vendor | quote }}
host: {{ coalesce $db.host $ext.host | quote }}
port: {{ coalesce $db.port $ext.port }}
database: {{ coalesce $db.database $ext.database | quote }}
usernameSecret:
  name: {{ coalesce ($db.usernameSecret | default dict).name $kc.secretsName | quote }}
  key: {{ default "database_username" ($db.usernameSecret | default dict).key | quote }}
passwordSecret:
  name: {{ coalesce ($db.passwordSecret | default dict).name $kc.secretsName | quote }}
  key: {{ default "database_password" ($db.passwordSecret | default dict).key | quote }}
{{- end -}}

{{/*
Shell function sa_ready: true when client keycloak-operator logs in to the
master realm with $CLIENT_SECRET and may list the realms (the admin role).
*/}}
{{- define "podiumd.keycloak.saReadyFunction" -}}
sa_ready() {
  SA_TOKEN=$(printf '%s' "$CLIENT_SECRET" | curl -s -X POST "http://keycloak-service:8080/realms/master/protocol/openid-connect/token" \
    --data-urlencode "grant_type=client_credentials" \
    --data-urlencode "client_id=keycloak-operator" \
    --data-urlencode "client_secret@-" \
    | sed -n 's/.*"access_token"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p')
  [ -n "$SA_TOKEN" ] && [ "$(curl -s -o /dev/null -w "%{http_code}" \
    -H "Authorization: Bearer $SA_TOKEN" "http://keycloak-service:8080/admin/realms")" = "200" ]
}
{{- end -}}

{{/*
Init container script of the realm import Jobs: waits until sa_ready holds,
the condition ensure-keycloak-operator-sa repairs. A token alone is not
enough: Keycloak 26.8.2+ answers 401 to admin calls whose token lacks client
scope kc-admin-api, and keycloak-config-cli then fails without saying why.
*/}}
{{- define "podiumd.keycloak.waitForOperatorSaScript" -}}
{{ include "podiumd.keycloak.saReadyFunction" . }}
echo "Waiting for client keycloak-operator to use the admin API..."
for i in $(seq 1 60); do
  if sa_ready; then echo "keycloak-operator SA can use the admin API."; exit 0; fi
  if [ -n "$SA_TOKEN" ]; then STATE="logs in, but GET /admin/realms is not 200"; else STATE="cannot log in"; fi
  echo "Attempt $i/60: keycloak-operator SA $STATE, retrying in 10s..."
  sleep 10
done
echo "Timed out: keycloak-operator SA $STATE."
echo "Job ensure-keycloak-operator-sa repairs this client (admin role, client scope kc-admin-api): see its log."
exit 1
{{- end -}}

{{/*
Renders a container image from a string or a dict with optional registry,
repository, tag, and sha. `sha` is a separate digest field (rather than
embedded in `tag` as "tag@sha256:digest") for an image object that needs
to share its repository/tag/digest with another image object of a
DIFFERENT shape via YAML anchor/alias (e.g. keycloak.image aliasing
keycloak-operator's own operator.config.keycloakImage, which the adfinis
chart's own template already renders as "tag@sha256:{{ .sha }}" using a
split field — embedding the digest in .tag there too would produce an
invalid double digest). Absent/empty for every other image object in
this chart, so this branch is a no-op everywhere else.
Usage: {{ include "podiumd.image" .Values.path.to.image }}
*/}}
{{- define "podiumd.image" -}}
{{- if kindIs "string" . -}}
{{- . -}}
{{- else -}}
{{- if .registry -}}{{ .registry }}/{{ end -}}
{{- .repository -}}:{{- .tag -}}
{{- if .sha -}}@sha256:{{ .sha }}{{- end -}}
{{- end -}}
{{- end -}}

{{/*
The major.minor version of an image reference ("26.8" for
quay.io/keycloak/keycloak:v26.8.1@sha256:...), from the tag after the last
"/"; empty for a digest-only reference or a tag without a version.
*/}}
{{- define "podiumd.imageMinorVersion" -}}
{{- $ref := regexReplaceAll "@.*$" (toString .) "" -}}
{{- $last := regexReplaceAll "^.*/" $ref "" -}}
{{- if contains ":" $last -}}
{{- regexReplaceAll "^v" (regexFind "^v?[0-9]+\\.[0-9]+" (regexReplaceAll "^[^:]*:" $last "")) "" -}}
{{- end -}}
{{- end -}}

{{/*
Frank!Gateway — object name for one gateway instance.

Every instance is named after its key: `frankgateway-<key>`. There is no
reserved key and no bare `frankgateway` name — the traffic-class split is the
only shape this chart renders. `nameOverride` wins if set.

Usage: {{ include "podiumd.frankgateway.instanceName" (dict "key" $key "instance" $inst) }}
*/}}
{{- define "podiumd.frankgateway.instanceName" -}}
{{- if .instance.nameOverride -}}
{{- .instance.nameOverride -}}
{{- else -}}
frankgateway-{{ .key }}
{{- end -}}
{{- end -}}

{{/*
Frank!Gateway — etcd prefix for one gateway instance.

All instances share the single etcd StatefulSet; isolation comes from the
prefix, because APISIX in traditional mode loads exactly the objects beneath
its configured prefix. One rule, no exception: `/frankgateway-<key>`,
overridable per instance with `etcdPrefix`.

Usage: {{ include "podiumd.frankgateway.etcdPrefix" (dict "key" $key "instance" $inst) }}
*/}}
{{- define "podiumd.frankgateway.etcdPrefix" -}}
{{- if .instance.etcdPrefix -}}
{{- .instance.etcdPrefix -}}
{{- else -}}
/frankgateway-{{ .key }}
{{- end -}}
{{- end -}}

{{/*
Frank!Gateway — effective values for one gateway instance.

Deep-merges the per-instance override over the shared `frankgateway` block, so
an instance only has to state what differs. `instances` is dropped from the
result to avoid carrying the whole map into every instance.

Returns YAML; consume with `fromYaml`:
  {{- $inst := include "podiumd.frankgateway.instanceValues"
        (dict "root" $ "key" $key "override" $override) | fromYaml }}
*/}}
{{- define "podiumd.frankgateway.instanceValues" -}}
{{- $shared := omit .root.Values.frankgateway "instances" -}}
{{- $merged := mergeOverwrite (deepCopy $shared) (deepCopy (.override | default dict)) -}}
{{- toYaml $merged -}}
{{- end -}}

{{/*
Frank!Gateway — topologySpreadConstraints for one workload.

Two replicas on the same node survive a pod crash but not a node drain, which
is the disruption that actually happens on AKS (node image upgrades, autoscaler
consolidation). Spread them.

`whenUnsatisfiable: DoNotSchedule`, i.e. a hard requirement, not a preference:
every environment this chart targets is multi-node, so co-located replicas are
a fault to surface rather than a compromise to accept. A replica that cannot be
placed on its own node stays Pending — visible, and on a cluster with the
autoscaler enabled, a trigger to add a node. `ScheduleAnyway` would instead
place both replicas on one node and leave a deployment that looks highly
available and is not.

An instance may replace the whole list via `topologySpreadConstraints`.

Usage: {{ include "podiumd.frankgateway.spread" (dict "name" $name "override" $fg.topologySpreadConstraints) }}
*/}}
{{- define "podiumd.frankgateway.spread" -}}
{{- with .override -}}
{{- toYaml . -}}
{{- else -}}
- maxSkew: 1
  topologyKey: kubernetes.io/hostname
  whenUnsatisfiable: DoNotSchedule
  labelSelector:
    matchLabels:
      app.kubernetes.io/name: {{ .name }}
{{- end -}}
{{- end -}}

{{/*
Frank!Gateway — workload hardening (WH-01).

podSecurity: pod-level fields. No FrankGateway pod talks to the Kubernetes API
(the scripts only use curl), so the ServiceAccount token is never mounted.
With securityContext.enabled the pod gets securityContext.pod plus an fsGroup
of the given user's gid, so a volume (etcd's PVC) is writable for it.

containerSecurity: container-level fields, securityContext.container plus the
numeric user and group from securityContext.users.<user>. Numeric, because
several images declare `root` or a user name, and runAsNonRoot needs a number
it can check. Which paths each container then needs writable is handled with
emptyDir mounts in the templates.

Usage:
  {{- include "podiumd.frankgateway.podSecurity" (dict "instance" $fg "user" "gateway") | nindent 6 }}
  {{- include "podiumd.frankgateway.containerSecurity" (dict "instance" $fg "user" "gateway") | nindent 10 }}
*/}}
{{- define "podiumd.frankgateway.podSecurity" -}}
automountServiceAccountToken: false
{{- if .instance.securityContext.enabled }}
{{- $u := index .instance.securityContext.users .user }}
securityContext:
  {{- toYaml (mergeOverwrite (deepCopy .instance.securityContext.pod) (dict "fsGroup" $u.gid)) | nindent 2 }}
{{- end }}
{{- end -}}

{{- define "podiumd.frankgateway.containerSecurity" -}}
{{- if .instance.securityContext.enabled }}
{{- $u := index .instance.securityContext.users .user }}
securityContext:
  {{- toYaml (mergeOverwrite (deepCopy .instance.securityContext.container) (dict "runAsUser" $u.uid "runAsGroup" $u.gid)) | nindent 2 }}
{{- end }}
{{- end -}}

{{/*
Frank!Gateway — etcd client endpoints, one per member.

Addresses the members individually through the headless Service rather than the
load-balanced client Service: an APISIX or dashboard client given a single
round-robin address has no way to fail over to a healthy member when the one it
dialled dies mid-connection — it just errors. Given the full list it does.

Usage: {{ include "podiumd.frankgateway.etcdEndpoints" (dict "root" $root "indent" 6) }}
*/}}
{{- define "podiumd.frankgateway.etcdEndpoints" -}}
{{- $root := .root -}}
{{- $ns := $root.Release.Namespace -}}
{{- range $i := until (int $root.Values.frankgateway.etcd.replicas) }}
- "http://frankgateway-etcd-{{ $i }}.frankgateway-etcd-headless.{{ $ns }}.svc.cluster.local:2379"
{{- end }}
{{- end -}}

{{/*
Frank!Gateway — Admin API credentials for one gateway instance.

Values override wins; otherwise the existing Secret is looked up so generated
keys stay stable across upgrades; otherwise random 32-char values are generated
on first install. The upstream public default keys are never used.

Derivation lives in a helper because both the config Secret and the gateway
Deployment's config checksum need the same values — computing them twice with
different logic would let the checksum drift from the config it describes.

The result is memoised for the duration of the render, in a dict hung off
.Values. Sharing the helper is not enough on its own: each call ran its own
`lookup` + `randAlphaNum` fallback, so on a FRESH install — where the lookup
finds nothing — the Secret and the checksum were computed from different
random values, and the next no-op `helm upgrade` rolled every pod for nothing.
Helm validates values against the schema before rendering, so the extra key
affects this pass and nothing else.

Returns YAML; consume with `fromYaml`:
  {{- $creds := include "podiumd.frankgateway.adminCreds"
        (dict "root" $ "instance" $inst "name" $name) | fromYaml }}
*/}}
{{- define "podiumd.frankgateway.adminCreds" -}}
{{- if not (hasKey .root.Values "__frankgatewayCredsAdmin") -}}{{- $_ := set .root.Values "__frankgatewayCredsAdmin" dict -}}{{- end -}}
{{- $cache := index .root.Values "__frankgatewayCredsAdmin" -}}
{{- if not (hasKey $cache .name) -}}
{{-   $admin := .instance.admin.adminKey | default "" -}}
{{-   $viewer := .instance.admin.viewerKey | default "" -}}
{{-   $existing := lookup "v1" "Secret" .root.Release.Namespace (printf "%s-admin-credentials" .name) -}}
{{-   if and (eq $admin "") $existing -}}
{{-     $admin = index $existing.data "admin" | default "" | b64dec -}}
{{-   end -}}
{{-   if and (eq $viewer "") $existing -}}
{{-     $viewer = index $existing.data "viewer" | default "" | b64dec -}}
{{-   end -}}
{{-   if eq $admin "" }}{{- $admin = randAlphaNum 32 }}{{- end -}}
{{-   if eq $viewer "" }}{{- $viewer = randAlphaNum 32 }}{{- end -}}
{{-   $_ := set $cache .name (dict "admin" $admin "viewer" $viewer) -}}
{{- end -}}
{{- $c := get $cache .name -}}
admin: {{ $c.admin | quote }}
viewer: {{ $c.viewer | quote }}
{{- end -}}


{{/*
Frank!Gateway — APISIX config.yaml body for one gateway instance.

Rendered from a helper rather than inline so the gateway Deployment can take a
checksum of *its own* instance's config: a range over instances in the config
template would otherwise give every Deployment the same whole-file checksum, so
a change to one instance would roll all of them.

Usage: {{ include "podiumd.frankgateway.config"
          (dict "root" $ "instance" $inst "name" $name "prefix" $prefix
                "admin" $admin "viewer" $viewer) }}
*/}}
{{- define "podiumd.frankgateway.config" -}}
{{- $fg := .instance -}}
apisix:
  node_listen: 9080
  enable_ipv6: false
  # Where `require("openbao-secret-header")` resolves from: the Lua shipped in
  # files/frankgateway/, mounted from the frankgateway-lua ConfigMap. Without
  # this the route's serverless function fails to load and every request
  # through it errors.
  extra_lua_path: "/usr/local/apisix/conf/lua/?.lua"
  {{- if $fg.tls.enabled }}
  # TLS data-plane listener; per-SNI certificates come from SSL objects
  # in etcd (seeded via the Admin API), not from mounted files.
  ssl:
    enable: true
    listen:
      - port: {{ $fg.tls.port }}
  {{- end }}

  # Control API: unauthenticated, and nothing in this chart uses it, so it
  # only listens on the pod's loopback (NW-15).
  enable_control: true
  control:
    ip: "127.0.0.1"
    port: 9092

deployment:
  admin:
    # Source addresses APISIX accepts on the Admin API, in addition to the
    # random admin key below (NW-05). Default: private ranges only (pod and
    # loopback addresses); set admin.allowFrom to the cluster's pod CIDR to
    # narrow it further. The NetworkPolicy limits port 9180 to the jobs that
    # call it.
    allow_admin:
      {{- toYaml $fg.admin.allowFrom | nindent 6 }}

    admin_key:
      - name: "admin"
        key: {{ .admin | quote }}
        role: admin
      - name: "viewer"
        key: {{ .viewer | quote }}
        role: viewer

  etcd:
    host:
      {{- include "podiumd.frankgateway.etcdEndpoints" (dict "root" .root) | nindent 6 }}
    prefix: {{ .prefix | quote }}
    timeout: 30

plugin_attr:
  prometheus:
    export_addr:
      ip: "0.0.0.0"
      port: 9091
    metrics:
      http_status:
        extra_labels:
          - upstream_addr: $upstream_addr
          - upstream_status: $upstream_status
          - soap_action: $soap_action
          {{- /* instance_name is NOT added here. The plugin can only attach
                 extra_labels to http_status, which would leave latency,
                 bandwidth and the nginx gauges unlabelled; it is stamped on
                 every series at scrape time by the ServiceMonitor's relabeling
                 instead (frankgateway-servicemonitor.yaml). */}}
# nginx does not pass the process environment to workers unless each variable
# is declared here, so the OpenBao Lua would see nil for all of them. Only the
# NAMES appear in this config; the token VALUE reaches the container from a
# Secret and never lands in etcd, git or a ConfigMap.
nginx_config:
  # The image links logs/error.log and logs/access.log to /dev/stderr and
  # /dev/stdout, but the logs emptyDir (readOnlyRootFilesystem) hides those
  # links: write to the streams directly, so kubectl logs, Loki and Alloy
  # keep the gateway logs and nothing grows in the emptyDir.
  error_log: /dev/stderr
  http:
    access_log: /dev/stdout
    client_max_body_size: {{ $fg.buffering.clientMaxBodySize | quote }}
    # Pod-wide memory for files/frankgateway/openbao-client.lua's last-good
    # copies. Lua state is otherwise per nginx worker (worker_processes auto:
    # one per CPU), so a last-good value known to one worker would be unknown
    # to the seven next to it, and an OpenBao outage would 503 on exactly the
    # workers that had not served a request yet. Verified on jim00: half the
    # inway requests failed with the per-worker table. 1m holds thousands of
    # consumer lists; the values are small JSON strings.
    custom_lua_shared_dict:
      openbao-last-good: 1m
  {{- if $fg.accessLog.jsonFormat }}
    # Structured JSON access logs: one object per request, json-escaped, so
    # Loki/Alloy pipelines can filter on fields (host/uri/status/upstream/
    # latency) instead of regex-parsing the combined format. instance_name
    # identifies which traffic class served the request once the gateway is
    # split, so one Loki query can separate inway from outway from internal.
    access_log_format_escape: json
    access_log_format: '{"time":"$time_iso8601","instance_name":"{{ .name }}","client":"$remote_addr","method":"$request_method","host":"$host","uri":"$uri","query":"$args","status":$status,"bytes_sent":$body_bytes_sent,"request_time":$request_time,"upstream_addr":"$upstream_addr","upstream_status":"$upstream_status","upstream_response_time":"$upstream_response_time","request_id":"$request_id","referer":"$http_referer","user_agent":"$http_user_agent","consumer":"$http_x_consumer_username"}'
  {{- end }}
  # nginx's default temp paths sit under /usr/local/apisix, which is read-only
  # with readOnlyRootFilesystem; /tmp is an emptyDir (WH-01).
  http_configuration_snippet: |
    client_body_temp_path /tmp/client_body_temp;
    proxy_temp_path /tmp/proxy_temp;
    fastcgi_temp_path /tmp/fastcgi_temp;
    uwsgi_temp_path /tmp/uwsgi_temp;
    scgi_temp_path /tmp/scgi_temp;
    # Stream upstream responses instead of spooling up to 1 GiB per response
    # into the size-limited /tmp emptyDir.
    proxy_max_temp_file_size 0;
  {{- if (dig "upstreamTls" "verify" true $fg) }}
  # Check https upstream certificates (frankgateway.upstreamTls.verify). The
  # image already sets proxy_ssl_trusted_certificate to the system CA bundle
  # and sends the upstream host as SNI.
  http_server_configuration_snippet: |
    proxy_ssl_verify on;
    proxy_ssl_verify_depth 5;
  {{- end }}
  main_configuration_snippet: |
    env OPENBAO_TOKEN;
    env OPENBAO_ADDR;
    env OPENBAO_MOUNT;
    env OPENBAO_KV;
    env OPENBAO_FAIL_MODE;
{{- end -}}

{{/*
Frank!Gateway — DNS names the data-plane certificate must cover.

The in-cluster Service names are always included, because that is what a
re-encrypting front door connects to and what its BackendTLSPolicy validates
against. Anything else (a public hostname on this hop) comes from
tls.certManager.extraDnsNames.

Returns a YAML list.

Usage: {{ include "podiumd.frankgateway.certDnsNames" (dict "root" $root "instance" $fg "name" $name) }}
*/}}
{{- define "podiumd.frankgateway.certDnsNames" -}}
{{- $ns := .root.Release.Namespace -}}
- {{ .name | quote }}
- {{ printf "%s.%s.svc" .name $ns | quote }}
- {{ printf "%s.%s.svc.cluster.local" .name $ns | quote }}
{{- range .instance.tls.certManager.extraDnsNames }}
- {{ . | quote }}
{{- end }}
{{- end -}}

{{/*
Frank!Gateway — issuerRef for the data-plane Certificate.

An explicitly named issuer wins. Otherwise, when the chart renders the
OpenBao-backed Issuer, point at that one — so enabling it is a single flag
rather than a flag plus a name that has to match.

Returns YAML (name/kind/group).

Usage: {{ include "podiumd.frankgateway.certIssuerRef" (dict "instance" $fg) }}
*/}}
{{- define "podiumd.frankgateway.certIssuerRef" -}}
{{- $cm := .instance.tls.certManager -}}
{{- if $cm.issuerRef.name -}}
name: {{ $cm.issuerRef.name }}
kind: {{ $cm.issuerRef.kind }}
group: {{ $cm.issuerRef.group }}
{{- else -}}
name: frankgateway-openbao
kind: Issuer
group: cert-manager.io
{{- end -}}
{{- end -}}

{{/*
Frank!Gateway — name of the Secret holding the data-plane certificate.

Explicit sslSync.secretName wins; otherwise the cert-manager Secret when that
is enabled; otherwise <instance>-tls, supplied out-of-band.

Usage: {{ include "podiumd.frankgateway.tlsSecretName" (dict "instance" $fg "name" $name) }}
*/}}
{{- define "podiumd.frankgateway.tlsSecretName" -}}
{{- $tls := .instance.tls -}}
{{- if $tls.sslSync.secretName -}}
{{- $tls.sslSync.secretName -}}
{{- else if $tls.certManager.secretName -}}
{{- $tls.certManager.secretName -}}
{{- else -}}
{{ .name }}-tls
{{- end -}}
{{- end -}}

{{/*
Frank!Gateway — the sh that PUTs the data-plane certificate into etcd as an
APISIX SSL object.

Shared verbatim by the deploy-time routes Job and the renewal CronJob, so the
two can never drift into disagreeing about what "the certificate is installed"
means.

Usage: {{ include "podiumd.frankgateway.sslSyncScript" (dict "root" $root "instance" $fg "name" $name) }}
*/}}
{{- define "podiumd.frankgateway.sslSyncScript" -}}
{{- $fg := .instance -}}
{{- $name := .name -}}
{{- $snis := $fg.tls.sslSync.snis -}}
{{- if not $snis -}}
{{- $snis = include "podiumd.frankgateway.certDnsNames" (dict "root" .root "instance" $fg "name" $name) | fromYamlArray -}}
{{- end -}}
set -eu
CRT=/tls/tls.crt
KEY=/tls/tls.key

# The Secret is mounted optional: on a first install cert-manager may not have
# issued yet, and an environment supplying its own certificate may not have
# created it. Absent material is not a failure — the next run picks it up.
if [ ! -s "${CRT}" ] || [ ! -s "${KEY}" ]; then
  echo "ssl-sync: no certificate material at /tls, nothing to do"
  exit 0
fi

{{ include "podiumd.frankgateway.adminWait" (dict "name" $name) }}

# PEM -> JSON string: the only character needing escaping is the newline, since
# PEM is base64 plus dashes. Nothing is echoed — the private key must not reach
# a pod log.
cert=$(awk '{printf "%s\\n", $0}' "${CRT}")
key=$(awk '{printf "%s\\n", $0}' "${KEY}")
umask 077
printf '{"cert":"%s","key":"%s","snis":%s}' "${cert}" "${key}" '{{ $snis | toJson }}' > /tmp/ssl.json

code=$(curl -s -o /dev/null -w "%{http_code}" -X PUT \
  "http://{{ $name }}:9180/apisix/admin/ssls/{{ $name }}" \
  -H "X-API-KEY: ${ADMIN_KEY}" -H "Content-Type: application/json" \
  --data @/tmp/ssl.json)
rm -f /tmp/ssl.json
echo "ssl-sync: ssls/{{ $name }} -> ${code}"
case "${code}" in 2*) exit 0 ;; *) exit 1 ;; esac
{{- end -}}

{{/*
Frank!Gateway — OpenBao address for the request-time secret fetch.

Defaults to the active (unsealed leader) Service of the OpenBao in this
release; the standby pods answer 5xx on reads, so the plain `-openbao` Service
would fail intermittently in a way that looks like a flaky secret.

Usage: {{ include "podiumd.frankgateway.openbaoAddr" (dict "root" $ "instance" $inst) }}
*/}}
{{- define "podiumd.frankgateway.openbaoAddr" -}}
{{- with .instance.openbao.addr -}}
{{- . -}}
{{- else -}}
http://{{ .root.Release.Name }}-openbao-active:8200
{{- end -}}
{{- end -}}

{{/*
Frank!Gateway — the OPENBAO_* environment for everything that reads OpenBao
with the gateway's reader token: the gateway pods (request-time Lua), the seed
Job and the client-cert-sync CronJob. One definition, so no container can be
given a different mount or kv version than the gateway it serves.

The token is optional: a class that reads no secrets still starts without it,
and whatever does need it fails loudly at that point instead of the pod
failing to schedule.

Usage: {{ include "podiumd.frankgateway.openbaoEnv" (dict "root" $root "instance" $fg) | nindent 12 }}
*/}}
{{- define "podiumd.frankgateway.openbaoEnv" -}}
- name: OPENBAO_TOKEN
  valueFrom:
    secretKeyRef:
      name: {{ .instance.openbao.tokenSecret.name }}
      key: {{ .instance.openbao.tokenSecret.key }}
      optional: true
- name: OPENBAO_ADDR
  value: {{ include "podiumd.frankgateway.openbaoAddr" (dict "root" .root "instance" .instance) | quote }}
- name: OPENBAO_MOUNT
  value: {{ .instance.openbao.mount | default .root.Values.openbao.configuration.kvPath | quote }}
- name: OPENBAO_KV
  value: {{ .instance.openbao.kvVersion | quote }}
- name: OPENBAO_FAIL_MODE
  value: {{ .instance.openbao.failMode | quote }}
{{- end -}}

{{/*
Frank!Gateway — wait for one instance's Admin API. Shared by every script that
talks to it, because the gateway may still be rolling when a hook or CronJob
fires. Exits 1 after 30 x 5 s.

Usage (inside a script body): {{ include "podiumd.frankgateway.adminWait" (dict "name" $name) }}
*/}}
{{- define "podiumd.frankgateway.adminWait" -}}
i=0
until curl -s --max-time 5 -o /dev/null "http://{{ .name }}:9180/apisix/admin/routes" -H "X-API-KEY: ${ADMIN_KEY}"; do
  i=$((i+1)); [ "${i}" -ge 30 ] && { echo "{{ .name }}: admin API unreachable after ${i} attempts"; exit 1; }
  sleep 5
done
{{- end -}}

{{/*
Frank!Gateway — seed.sh for one instance: everything that has to be in etcd
before the instance can serve, PUT idempotently through the Admin API by the
post-install/post-upgrade hook Job (frankgateway-seed-job.yaml).

Order matters:
  1. client certs     — SSL objects from OpenBao; a route whose client_cert_id
                        has no object yet is rejected, so these go first
  2. routes           — from values only; zero routes is a valid state
  3. prune            — opt-in: managed-by=iac routes not in this render go
  4. Accept-Crs rule  — LVBAG's required header, for every route to /lvbag/
  5. prometheus rule  — per-route metrics for every route, seeded or GUI-made
  6. server cert      — the same ssl-sync the renewal CronJob runs

Route bodies hold no secret material (they reference OpenBao PATHS), so the
Admin API's answer is echoed on failure. ssl-sync has its own rules about that.

Usage: {{ include "podiumd.frankgateway.seedScript" (dict "root" $root "instance" $fg "name" $name) }}
*/}}
{{- define "podiumd.frankgateway.seedScript" -}}
{{- $fg := .instance -}}
{{- $name := .name -}}
set -u
ADMIN="http://{{ $name }}:9180/apisix/admin"
rc=0
warn=0
put() { # put <kind/id> <file>
  code=$(curl -s --max-time 20 -o /tmp/resp -w '%{http_code}' -X PUT "${ADMIN}/$1" \
    -H "X-API-KEY: ${ADMIN_KEY}" -H 'Content-Type: application/json' --data @"$2")
  case "${code}" in
    2*) echo "seed: $1 -> ${code}" ;;
    *)  echo "seed: $1 -> ${code}: $(head -c 400 /tmp/resp)"; rc=1 ;;
  esac
}
{{ include "podiumd.frankgateway.adminWait" (dict "name" $name) }}
{{- if $fg.clientCertificates }}
# Client certificates first: APISIX rejects a route whose client_cert_id has no
# SSL object. An OpenBao read that fails while a last-good object is in place
# is a warning here, not a failed deploy — the CronJob keeps retrying, and the
# gateway keeps presenting the certificate it has. (TEMPORARY step: goes away
# once the SSL object references OpenBao itself through $secret://, which
# APISIX 3.21 in Frank!Gateway 1.3.1 supports, and that is tested on a cluster.)
sh /scripts/client-cert-sync/sync.sh; ccrc=$?
case "${ccrc}" in 0) ;; 2) warn=1 ;; *) rc=1 ;; esac
{{- end }}
# Routes: this instance's values, one file per route id. The chart ships none,
# so no files is a valid state — the glob then stays unexpanded and the guard
# skips it, and the Job still succeeds.
n=0
for f in /seed/route-*.json; do
  [ -e "${f}" ] || continue
  id=$(basename "${f}" .json); id=${id#route-}
  put "routes/${id}" "${f}"
  n=$((n+1))
done
echo "seed: ${n} route(s) applied"
{{- if $fg.seed.prune }}
# Prune: a route carrying our label that is not in this render was removed from
# values, so remove it from etcd too. Routes without the label (made in the
# dashboard) are never touched.
want=" "
for f in /seed/route-*.json; do
  [ -e "${f}" ] || continue
  b=$(basename "${f}" .json); want="${want}${b#route-} "
done
for id in $(curl -s --max-time 20 -H "X-API-KEY: ${ADMIN_KEY}" "${ADMIN}/routes" \
            | grep -o '"key":"[^"]*/routes/[^"]*"' | sed 's#.*/routes/##; s/"$//'); do
  case "${want}" in *" ${id} "*) continue ;; esac
  curl -s --max-time 20 -H "X-API-KEY: ${ADMIN_KEY}" "${ADMIN}/routes/${id}" \
    | grep -q '"managed-by":"iac"' || continue
  code=$(curl -s --max-time 20 -o /dev/null -w '%{http_code}' -X DELETE \
    -H "X-API-KEY: ${ADMIN_KEY}" "${ADMIN}/routes/${id}")
  echo "seed: prune routes/${id} -> ${code}"
  case "${code}" in 2*) ;; *) rc=1 ;; esac
done
{{- end }}
# LVBAG answers 412 to a request without Accept-Crs, and Open Zaak 1.31.1
# checks a zaakobject's pand URL without it (open-zaak-23). A global_rule
# reaches every estate's own BAG route; a caller's own header is kept.
printf '%s' '{"plugins":{"serverless-pre-function":{"phase":"rewrite","functions":["return function(conf, ctx) local core = require(\"apisix.core\") if core.string.has_prefix(ctx.var.uri, \"/lvbag/\") and not core.request.header(ctx, \"Accept-Crs\") then core.request.set_header(ctx, \"Accept-Crs\", \"epsg:28992\") end end"]}}}' > /tmp/crs.json
put "global_rules/lvbag-accept-crs" /tmp/crs.json
# X-Consumer-Username is the gateway's claim, set only after authentication
# (openbao-consumer-auth, or APISIX's own auth plugins); a caller's own header
# would reach the upstream and the access log's consumer field (podiumd-chart-67).
# Global rules run before the route's plugins, so those still set it afterwards.
# serverless-post-function: APISIX allows a plugin in one global rule only, and
# lvbag-accept-crs holds serverless-pre-function.
printf '%s' '{"plugins":{"serverless-post-function":{"phase":"rewrite","functions":["return function(conf, ctx) local core = require(\"apisix.core\") if core.request.header(ctx, \"X-Consumer-Username\") then core.request.set_header(ctx, \"X-Consumer-Username\", nil) end end"]}}}' > /tmp/consumer.json
put "global_rules/clear-consumer-username" /tmp/consumer.json
{{- if $fg.metrics.enabled }}
# Per-route metrics: the prometheus plugin must be active on a route to emit
# route-level series. A global_rule covers every route (seeded and GUI-created)
# without touching each one.
printf '%s' '{"plugins":{"prometheus":{"prefer_name":true}}}' > /tmp/gr.json
put "global_rules/prometheus-metrics" /tmp/gr.json
{{- end }}
{{- if and $fg.tls.enabled $fg.tls.sslSync.enabled }}
# Data-plane certificate: the same script the renewal CronJob runs, so a fresh
# install serves TLS immediately instead of waiting for the first nightly tick.
# Exits 0 when no certificate material is mounted yet.
sh /scripts/ssl-sync/sync.sh || rc=1
{{- end }}
[ "${warn}" -eq 1 ] && echo "seed: WARNING one or more client certificates could not be refreshed from OpenBao; the last-good SSL objects were kept"
exit ${rc}
{{- end -}}

{{/*
Frank!Gateway — sync.sh that pulls one instance's client certificates from
OpenBao into APISIX SSL objects (type client), run by the seed hook at deploy
time and by the <instance>-client-cert-sync CronJob afterwards.

Why a job and not `$secret://`: on APISIX 3.16 (Frank!Gateway 1.1.0) a secret
reference was resolved for consumer credentials and for the server certificate
on the handshake path, but NOT for upstream.tls.client_cert/client_key nor via
client_cert_id. APISIX 3.18 changed that, and Frank!Gateway 1.3.1 runs 3.21;
until native references are tested on a cluster, OpenBao is the source of
truth and etcd a copy that this script keeps current.

Exit codes, because the two callers must react differently:
  0  every certificate synced or unchanged
  2  an OpenBao read failed but the SSL object already exists — last-good kept
  1  hard failure: bad material, or no object to fall back on

curl and sed only (the job image has no jq). The extraction is exact for PEM:
the value contains no `"` and no `\` other than the `\n` escapes, so the
still-escaped string is embedded in the APISIX body as is. Neither the OpenBao
response nor the Admin API's GET is ever printed — both contain the private
key. Unchanged detection is by a sha256 of the cert kept as an SSL label,
because APISIX's JSON encoder may escape the PEM differently from OpenBao's.

Usage: {{ include "podiumd.frankgateway.clientCertSyncScript" (dict "root" $root "instance" $fg "name" $name) }}
*/}}
{{- define "podiumd.frankgateway.clientCertSyncScript" -}}
{{- /* TEMPORARY — a bridge from Frank!Gateway 1.1.0 (APISIX 3.16), which
     cannot resolve a $secret:// reference for an upstream client certificate.
     Frank!Gateway 1.3.1 (APISIX 3.21) can; once that is tested on a cluster,
     the SSL object references OpenBao directly and this helper, its ConfigMap
     and CronJob are deleted. */ -}}
{{- $fg := .instance -}}
{{- $name := .name -}}
# TEMPORARY: bridge from APISIX 3.16 — replaced by a native $secret:// reference
# in the SSL object once that is tested on APISIX 3.21 (see
# docs/apps/frankgateway/frankgateway-routes.md).
set -u
ADMIN="http://{{ $name }}:9180/apisix/admin"
if [ -z "${OPENBAO_TOKEN:-}" ]; then
  echo "client-cert-sync: OPENBAO_TOKEN is empty — is Secret {{ $fg.openbao.tokenSecret.name }} (key {{ $fg.openbao.tokenSecret.key }}) present?"
  exit 1
fi
umask 077
hard=0
soft=0
kv_url() {
  if [ "${OPENBAO_KV:-2}" = "1" ]; then
    echo "${OPENBAO_ADDR}/v1/${OPENBAO_MOUNT}/$1"
  else
    echo "${OPENBAO_ADDR}/v1/${OPENBAO_MOUNT}/data/$1"
  fi
}
# jfield <name>: the still-JSON-escaped string value of a top-level-looking key
jfield() { sed -n 's/.*"'"$1"'":"\([^"]*\)".*/\1/p' | head -n 1; }
{{ include "podiumd.frankgateway.adminWait" (dict "name" $name) }}
sync_one() { # sync_one <name> <openbaoPath>
  id="client-$1"
  code=$(curl -s --max-time 20 -o /tmp/bao.json -w '%{http_code}' \
    -H "X-Vault-Token: ${OPENBAO_TOKEN}" "$(kv_url "$2")")
  if [ "${code}" != "200" ]; then
    rm -f /tmp/bao.json
    have=$(curl -s --max-time 20 -o /dev/null -w '%{http_code}' -H "X-API-KEY: ${ADMIN_KEY}" "${ADMIN}/ssls/${id}")
    if [ "${have}" = "200" ]; then
      echo "client-cert-sync: ${id}: OpenBao $2 -> ${code}; keeping the last-good SSL object"
      return 2
    fi
    echo "client-cert-sync: ${id}: OpenBao $2 -> ${code}; no existing SSL object to keep"
    return 1
  fi
  cert=$(jfield cert < /tmp/bao.json)
  key=$(jfield key < /tmp/bao.json)
  rm -f /tmp/bao.json
  case "${cert}" in "-----BEGIN CERTIFICATE-----"*) ;; *) echo "client-cert-sync: ${id}: field cert at $2 is not a PEM certificate"; return 1 ;; esac
  case "${key}"  in "-----BEGIN "*)               ;; *) echo "client-cert-sync: ${id}: field key at $2 is not a PEM key";          return 1 ;; esac
  sum=$(printf '%s' "${cert}" | sha256sum | cut -c1-64)
  if curl -s --max-time 20 -H "X-API-KEY: ${ADMIN_KEY}" "${ADMIN}/ssls/${id}" | grep -qF -- "\"cert_sha256\":\"${sum}\""; then
    echo "client-cert-sync: ${id}: unchanged"
    return 0
  fi
  printf '{"type":"client","cert":"%s","key":"%s","labels":{"managed-by":"iac","cert_sha256":"%s"}}' "${cert}" "${key}" "${sum}" > /tmp/ssl.json
  code=$(curl -s --max-time 20 -o /dev/null -w '%{http_code}' -X PUT "${ADMIN}/ssls/${id}" \
    -H "X-API-KEY: ${ADMIN_KEY}" -H 'Content-Type: application/json' --data @/tmp/ssl.json)
  rm -f /tmp/ssl.json
  echo "client-cert-sync: ssls/${id} -> ${code}"
  case "${code}" in 2*) return 0 ;; *) return 1 ;; esac
}
{{- range $n, $c := $fg.clientCertificates }}
sync_one {{ $n | quote }} {{ $c.openbaoPath | quote }}; case $? in 1) hard=1 ;; 2) soft=1 ;; esac
{{- end }}
[ "${hard}" -eq 1 ] && exit 1
[ "${soft}" -eq 1 ] && exit 2
exit 0
{{- end -}}

{{/*
Frank!Gateway — dashboard-internal credentials for one gateway instance.

Same lookup-or-generate contract as the Admin API keys. Shared by the dashboard
conf Secret, the shim nginx.conf (which posts the password server-side) and the
shim Deployment's checksum, so all three always describe the same password.

Returns YAML; consume with `fromYaml`.
*/}}
{{- define "podiumd.frankgateway.dashboardCreds" -}}
{{- if not (hasKey .root.Values "__frankgatewayCredsDashboard") -}}{{- $_ := set .root.Values "__frankgatewayCredsDashboard" dict -}}{{- end -}}
{{- $cache := index .root.Values "__frankgatewayCredsDashboard" -}}
{{- if not (hasKey $cache .name) -}}
{{-   $adminPassword := .instance.dashboard.adminPassword | default "" -}}
{{-   $jwtSecret := "" -}}
{{-   $existing := lookup "v1" "Secret" .root.Release.Namespace (printf "%s-dashboard-conf" .name) -}}
{{-   if $existing -}}
{{-     if eq $adminPassword "" -}}
{{-       $adminPassword = index $existing.data "admin-password" | default "" | b64dec -}}
{{-     end -}}
{{-     $jwtSecret = index $existing.data "jwt-secret" | default "" | b64dec -}}
{{-   end -}}
{{-   if eq $adminPassword "" }}{{- $adminPassword = randAlphaNum 32 }}{{- end -}}
{{-   if eq $jwtSecret "" }}{{- $jwtSecret = randAlphaNum 32 }}{{- end -}}
{{-   $_ := set $cache .name (dict "adminPassword" $adminPassword "jwtSecret" $jwtSecret) -}}
{{- end -}}
{{- $c := get $cache .name -}}
adminPassword: {{ $c.adminPassword | quote }}
jwtSecret: {{ $c.jwtSecret | quote }}
{{- end -}}

{{/*
Frank!Gateway — the Keycloak OIDC client secret for one instance's dashboard.

ONE definition, used by both keycloak-podiumd-realm-secrets.yaml (which is
what Keycloak imports) and frankgateway-dashboard-auth.yaml (which is what
oauth2-proxy presents). Both used to generate their own randAlphaNum on a
fresh install — `lookup` cannot see a Secret that this same release is still
rendering — so the two sides held different secrets and the dashboard login
failed until a second upgrade made the lookup succeed.

Usage: {{ include "podiumd.frankgateway.oidcClientSecret" (dict "root" $ "clientId" $clientId) }}
*/}}
{{- define "podiumd.frankgateway.oidcClientSecret" -}}
{{- include "podiumd.keycloak.realmSecret" (dict "root" .root "key" (printf "%s-oidc-secret" .clientId) "value" "") -}}
{{- end -}}

{{/*
Keycloak — the value of one key of the keycloak-podiumd-realm-secrets Secret,
which keycloak-config-cli imports as a client secret.

ONE definition for every key: the Secret itself, the import Job's name hash
and the Frank!Gateway dashboards' oauth2-proxy all read it.
- `value` is the configured secret. It is used as-is unless it is empty or a
  placeholder (podiumd.validation.isPlaceholder, e.g. "changeme"), which must
  never become a working client secret. An enabled component with such a
  value fails the render in validations.yaml first.
- Otherwise the value from the existing Secret is kept, so a generated secret
  is stable across upgrades, unless that is empty or a placeholder too.
- Otherwise a random 32-character secret is generated: a first install, a
  key that is new to the Secret, or a Secret that was deleted.
The result is cached per render in .Values.__keycloakRealmSecrets, so every
template sees the same value: `lookup` cannot see a Secret that this same
release is still rendering, and a second randAlphaNum would differ. The
lookup tolerates a missing Secret, a Secret without data and a missing key.
Under `helm template` there is no cluster: generated values are random on
every render.

Usage: {{ include "podiumd.keycloak.realmSecret" (dict "root" $ "key" "zac-auth-secret" "value" .Values.zac.auth.secret) }}
*/}}
{{- define "podiumd.keycloak.realmSecret" -}}
{{- $root := .root -}}
{{- if not (hasKey $root.Values "__keycloakRealmSecrets") -}}{{- $_ := set $root.Values "__keycloakRealmSecrets" dict -}}{{- end -}}
{{- $cache := index $root.Values "__keycloakRealmSecrets" -}}
{{- if not (hasKey $cache .key) -}}
{{-   $val := toString (.value | default "") -}}
{{-   if or (eq (trim $val) "") (include "podiumd.validation.isPlaceholder" $val) -}}
{{-     $existing := lookup "v1" "Secret" $root.Release.Namespace "keycloak-podiumd-realm-secrets" | default dict -}}
{{-     $data := get $existing "data" | default dict -}}
{{-     $val = get $data .key | default "" | b64dec -}}
{{-     if or (eq (trim $val) "") (include "podiumd.validation.isPlaceholder" $val) -}}{{- $val = randAlphaNum 32 -}}{{- end -}}
{{-   end -}}
{{-   $_ := set $cache .key $val -}}
{{- end -}}
{{- get $cache .key -}}
{{- end -}}

{{/*
Keycloak — the stringData of the keycloak-podiumd-realm-secrets Secret, one
`key: "value"` line per client secret. keycloak-podiumd-realm-secrets.yaml
renders it; the import Job hashes it into its name, so the Job runs again
whenever any client secret changes, generated ones included.

- Per-component clients (openzaak, ...): configuration.secrets.keycloak_client_secret,
  else configuration.oidcSecret, else generated (podiumd.keycloak.realmSecret).
- kiss, zac, zac-admin, ita and pabc: their configured secret is used; an
  empty or placeholder one is generated instead.
- A generated secret stays here while its component is disabled and its
  client is left out of the realm, so the client comes back with the same
  secret.
- monitoring, datamigratie and zaakbrug: as configured (validated in
  validations.yaml for an enabled client).
- One client per Frank!Gateway dashboard with SSO.
*/}}
{{- define "podiumd.keycloak.realmSecretsData" -}}
{{- $root := . -}}
{{- $secrets := dict -}}
{{- range $comp := list "openzaak" "openarchiefbeheer" "opennotificaties" "objecten" "openklant" "openformulieren" "openinwoner" "referentielijsten" "openbeheer" "openvtb" "openbao" -}}
{{-   $cfg := index (index $root.Values $comp) "configuration" | default dict -}}
{{-   $configured := coalesce (index (index $cfg "secrets" | default dict) "keycloak_client_secret") (index $cfg "oidcSecret") | default "" -}}
{{-   $key := printf "%s-oidc-secret" $comp -}}
{{-   $_ := set $secrets $key (include "podiumd.keycloak.realmSecret" (dict "root" $root "key" $key "value" $configured)) -}}
{{- end -}}
{{- range $s := list
      (list "kiss-oidc-secret" $root.Values.kiss.settings.oidc.clientSecret)
      (list "zac-auth-secret" $root.Values.zac.auth.secret)
      (list "zac-keycloak-admin-secret" $root.Values.zac.keycloak.adminClient.secret)
      (list "ita-oidc-secret" $root.Values.ita.web.oidc.clientSecret)
      (list "pabc-oidc-secret" $root.Values.pabc.settings.oidc.clientSecret)
      (list "pabc-keycloak-admin-secret" $root.Values.pabc.settings.keycloakAdmin.clientSecret) -}}
{{-   $_ := set $secrets (index $s 0) (include "podiumd.keycloak.realmSecret" (dict "root" $root "key" (index $s 0) "value" (index $s 1))) -}}
{{- end -}}
{{- $clients := $root.Values.keycloak.config.clients -}}
{{- $_ := set $secrets "monitoring-client-secret" (toString ($clients.monitoring.secret | default "")) -}}
{{- $_ := set $secrets "datamigratie-client-secret" (toString ($clients.datamigratie.secret | default "")) -}}
{{- if $root.Values.zaakbrug.enabled -}}
{{-   $_ := set $secrets "zaakbrug-client-secret" (toString ($clients.zaakbrug.secret | default "")) -}}
{{- end -}}
{{- if $root.Values.frankgateway.enabled -}}
{{-   range $key, $override := $root.Values.frankgateway.instances -}}
{{-     $fg := include "podiumd.frankgateway.instanceValues" (dict "root" $root "key" $key "override" $override) | fromYaml -}}
{{-     if and $fg.enabled $fg.dashboard.enabled $fg.dashboard.auth.enabled -}}
{{-       $clientId := include "podiumd.frankgateway.oidcClientId" (dict "key" $key) -}}
{{-       $_ := set $secrets (printf "%s-oidc-secret" $clientId) (include "podiumd.frankgateway.oidcClientSecret" (dict "root" $root "clientId" $clientId)) -}}
{{-     end -}}
{{-   end -}}
{{- end -}}
{{- range $k := keys $secrets | sortAlpha }}
{{ $k }}: {{ get $secrets $k | quote }}
{{- end -}}
{{- end -}}

{{/*
Frank!Gateway — traffic class of one instance.

`class` wins; otherwise the instance key, when that key is one of the three
known classes; otherwise empty, which means "unclassified".

One definition, because frankgateway-networkpolicy.yaml decides whether to
render a policy from it and validations.yaml decides whether to reject the
release from it. Held apart, the two drift with nothing in CI to notice.

Usage: {{ include "podiumd.frankgateway.class" (dict "key" $key "instance" $fg) }}
*/}}
{{- define "podiumd.frankgateway.class" -}}
{{- .instance.class | default (ternary .key "" (has .key (list "inway" "outway" "internal"))) -}}
{{- end -}}

{{/*
Frank!Gateway — Keycloak OIDC client id for one instance's dashboard.

One client per instance: each dashboard has its own hostname and therefore its
own redirect URI, so they cannot share one.

Usage: {{ include "podiumd.frankgateway.oidcClientId" (dict "key" $key) }}
*/}}
{{- define "podiumd.frankgateway.oidcClientId" -}}
frankgateway-dashboard-{{ .key }}
{{- end -}}

{{/*
Frank!Gateway — shim nginx.conf for one instance's dashboard.

In a helper so the shim Deployment can checksum its own instance's config: the
annotation used to hash the whole dashboard template file, which in a split
deployment would give every shim the same checksum and restart all of them
whenever any instance changed.

Usage: {{ include "podiumd.frankgateway.shimConf"
          (dict "root" $ "instance" $fg "name" $name "adminPassword" $pw) }}
*/}}
{{- define "podiumd.frankgateway.shimConf" -}}
{{- $dash := .instance.dashboard -}}
worker_processes 1;
pid /tmp/nginx.pid;
events { worker_connections 1024; }
http {
  # The dashboard's gzip is disabled upstream (Accept-Encoding stripped so
  # sub_filter can rewrite the HTML), so re-compress here — otherwise the
  # multi-MB SPA JS/CSS bundles are served uncompressed and the page is slow.
  gzip on;
  gzip_comp_level 5;
  gzip_min_length 1024;
  gzip_proxied any;
  gzip_vary on;
  gzip_types text/plain text/css application/json application/javascript
             text/javascript application/x-javascript image/svg+xml
             application/font-woff font/woff2;
  # Resolve the dashboard Service at request time (kube-dns), via a variable
  # in proxy_pass — otherwise nginx caches the pod IP at startup and returns
  # 502 after the dashboard pod restarts (new IP).
  resolver {{ $dash.auth.dnsResolver }} valid=10s ipv6=off;
  server {
    listen 8080;
    set $dashboard "{{ .name }}-dashboard.{{ .root.Release.Namespace }}.svc.cluster.local";
    # Server-side login to the dashboard: the admin credential is injected
    # here and never reaches the browser. Returns {data:{token}}.
    location = /__fglogin {
      rewrite ^ /apisix/admin/user/login break;
      proxy_pass http://$dashboard:9000;
      proxy_set_header Content-Type "application/json";
      proxy_pass_request_body off;
      proxy_set_body '{"username":"admin","password":"{{ .adminPassword }}"}';
    }
    location / {
      proxy_pass http://$dashboard:9000;
      proxy_set_header Host $host;
      # disable upstream gzip so sub_filter can rewrite the SPA shell
      proxy_set_header Accept-Encoding "";
      sub_filter_once on;
      sub_filter '</head>' '<script>if(!localStorage.getItem("token")){fetch("/__fglogin",{method:"POST"}).then(function(r){return r.json()}).then(function(d){if(d&&d.data&&d.data.token){localStorage.setItem("token",d.data.token);location.reload()}})}</script></head>';
    }
  }
}
{{- end -}}

{{/*
Renders a value that contains template.
Usage:
{{ include "kiss-frontend.tplvalues.render" ( dict "value" .Values.path.to.the.Value "context" $) }}
*/}}
{{- define "kiss-frontend.tplvalues.render" -}}
    {{- if typeIs "string" .value }}
        {{- tpl .value .context }}
    {{- else }}
        {{- tpl (.value | toYaml) .context }}
    {{- end }}
{{- end -}}

{{/*
Renders the PersistentVolume + PersistentVolumeClaim pair for a component's
shared ReadWriteMany storage on the Azure File CSI driver — same shape for
every component that needs it (objecten, openklant, openzaak, ...); the
component name is both the .Values key and the resource-name suffix.
Usage: {{ include "podiumd.storagePVC" (dict "component" "objecten" "context" $) }}
*/}}
{{- define "podiumd.storagePVC" -}}
{{- $component := .component -}}
{{- $ := .context -}}
{{- $values := index $.Values $component -}}
{{- if or $values.enabled (not (hasKey $values "enabled")) -}}
{{- $pvName := printf "%s-%s" $.Release.Namespace $component -}}
{{- if not (lookup "v1" "PersistentVolume" "" $pvName) }}
---
apiVersion: v1
kind: PersistentVolume
metadata:
  name: {{ $pvName }}
  labels:
    {{- include "podiumd.labels" $ | nindent 4 }}
  annotations:
    pv.kubernetes.io/provisioned-by: file.csi.azure.com
    helm.sh/resource-policy: keep
spec:
  capacity:
    storage: {{ $values.persistence.size }}
  accessModes:
    - ReadWriteMany
  persistentVolumeReclaimPolicy: Retain
  storageClassName: {{ $values.persistentVolume.storageClassName | default "podiumd-standard" }}
  csi:
    driver: file.csi.azure.com
    volumeHandle: {{ $pvName }}
    volumeAttributes:
      {{- if $.Values.persistentVolume.volumeAttributeResourceGroup }}
      resourceGroup: {{ $.Values.persistentVolume.volumeAttributeResourceGroup }}
      {{- end }}
      {{- if $.Values.persistentVolume.volumeAttributeShareName }}
      shareName: {{ $.Values.persistentVolume.volumeAttributeShareName }}
      {{- else }}
      shareName: {{ $values.persistentVolume.volumeAttributeShareName }}
      {{- end }}
    nodeStageSecretRef:
      name: {{ $.Values.persistentVolume.nodeStageSecretRefName }}
      namespace: {{ $.Values.persistentVolume.nodeStageSecretRefNamespace }}
  mountOptions:
    - dir_mode=0777
    - file_mode=0777
    - uid=1000
    - gid=1000
    - mfsymlinks
    - cache=strict
    - nosharesock
    - nobrl
{{- end }}
{{- if not (lookup "v1" "PersistentVolumeClaim" $.Release.Namespace $values.persistence.existingClaim) }}
---
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: {{ $values.persistence.existingClaim }}
  labels:
    {{- include "podiumd.labels" $ | nindent 4 }}
  annotations:
    helm.sh/resource-policy: keep
spec:
  volumeName: {{ $pvName }}
  resources:
    requests:
      storage: {{ $values.persistence.size }}
  accessModes:
    - ReadWriteMany
  storageClassName: {{ $values.persistence.storageClassName | default "podiumd-standard" }}
{{- end }}
{{- end }}
{{- end -}}

{{/*
Overrides of two subchart chart-label helpers.

create-required-catalogi.yaml and create-required-objecttypen.yaml are podiumd
templates, but they label their objects with the openzaak / objecttypen
subcharts' label helpers. Those helpers read `.Chart`, and when called from a
podiumd template that is PODIUMD's Chart — so they build the label from
podiumd's version, not the subchart's.

Both carry the stock helm scaffold's truncation, which trims only a trailing
"-" after cutting to 63 characters. A long snapshot version whose cut lands on
a "." therefore produces an invalid label and fails the release at admission.
Fixing podiumd.chart alone does not help these two files.

Helm template definitions are global and the parent chart is loaded after its
dependencies, so redefining the names here replaces the subchart versions
everywhere, including inside the subcharts' own templates. That is safe: the
only behavioural difference is stripping trailing "." and "_" as well as "-",
which can only occur when the truncation actually cuts something off. The
subcharts' own versions are short, so their rendered labels are unchanged —
verified by the byte-identical default-render check.
*/}}
{{- define "openzaak.chart" -}}
{{- $c := printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 -}}
{{- regexReplaceAll "[^a-zA-Z0-9]+$" $c "" -}}
{{- end }}

{{- define "objecttypen.chart" -}}
{{- $c := printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 -}}
{{- regexReplaceAll "[^a-zA-Z0-9]+$" $c "" -}}
{{- end }}

{{/*
kcadm.sh login for the Keycloak repair jobs: defines kc(), logs in to the master
realm as the keycloak-operator client and waits until $REALM exists (the realm
import job may still be running). Expects KEYCLOAK_URL, REALM and CLIENT_SECRET.
*/}}
{{- define "podiumd.kcadmLogin" -}}
# kcadm.sh passes KC_OPTS to java. Each call is a short-lived JVM: skipping the
# optimising compiler and reusing a class data archive halve its start.
export KC_OPTS="-XX:TieredStopAtLevel=1 -XX:+UseSerialGC -XX:+AutoCreateSharedArchive -XX:SharedArchiveFile=/tmp/kcadm.jsa"
kc() { /opt/keycloak/bin/kcadm.sh "$@" --config /tmp/kcadm.config; }

echo "Logging in to $KEYCLOAK_URL as keycloak-operator..."
for i in $(seq 1 60); do
  if kc config credentials --server "$KEYCLOAK_URL" --realm master \
       --client keycloak-operator --secret "$CLIENT_SECRET" >/dev/null 2>&1 \
     && kc get "realms/$REALM" --fields realm >/dev/null 2>&1; then
    break
  fi
  if [ "$i" = 60 ]; then echo "Timed out waiting for Keycloak realm $REALM"; exit 1; fi
  echo "Waiting for Keycloak realm $REALM ($i/60)..."
  sleep 10
done
{{- end }}

{{/*
Container command that reruns the given command every 5 s until it succeeds,
for at most 10 minutes. A Job whose dependency is not ready yet (Keycloak, the
realm, an API client) otherwise fails its pod and waits in the Job back-off
(10 s, 20 s, 40 s, ... up to 6 minutes) for its next try. The command runs as a
process of its own, so a script's `set -e` still works. The container's args
are appended to it. No `&` in the script: toJson escapes it.
Usage: command: {{ include "podiumd.retryCommand" (list "/bin/bash" "-c") }}
*/}}
{{- define "podiumd.retryCommand" -}}
{{- $retry := `end=$(($(date +%s) + 600)); until "$@"; do [ "$(date +%s)" -lt "$end" ] || exit 1; echo "Failed; retrying in 5 s"; sleep 5; done` -}}
{{- toJson (concat (list "/bin/sh" "-c" $retry "retry") .) -}}
{{- end -}}

{{/*
keycloak-config-cli's command: the java command of its image's ENTRYPOINT
(6.6.0), which the realm import Jobs wrap in podiumd.retryCommand. The image's
/__cacert_entrypoint.sh wrapper is left out: it only imports certificates when
USE_SYSTEM_CA_CERTS is set, which the Jobs do not set. The polyglot cache needs a
writable /tmp, which the Jobs mount.
*/}}
{{- define "podiumd.keycloakConfigCli.command" -}}
{{- include "podiumd.retryCommand" (list "/bin/sh" "-c" "exec java -Dpolyglot.engine.userResourceCache=/tmp/graalvm ${JAVA_OPTS:-} -jar /app/keycloak-config-cli.jar") -}}
{{- end -}}

{{/*
Whether a subchart dependency is enabled, decided the way Helm decides its
`condition: <component>.enabled`: only a boolean false turns it off. An unset,
null or non-boolean value leaves the subchart enabled (Helm warns and ignores
a non-boolean condition). Templates that belong to a subchart use this, so they
render exactly when the subchart does.
Usage: {{- if include "podiumd.dependencyEnabled" .Values.openzaak }}
*/}}
{{- define "podiumd.dependencyEnabled" -}}
{{- if not (and (kindIs "bool" .enabled) (not .enabled)) -}}true{{- end -}}
{{- end -}}

{{/*
Keycloak's public hostname and admin hostname, as the Keycloak CR sets them
(a URL or a bare host).
*/}}
{{- define "podiumd.keycloak.hostname" -}}
{{- $kc := .Values.keycloak -}}
{{- if $kc.hostname.useRealmFrontendUrl -}}
{{- coalesce $kc.hostname.hostname $kc.config.realmFrontendUrl $kc.config.adminFrontendUrl -}}
{{- else -}}
{{- coalesce $kc.hostname.hostname $kc.config.adminFrontendUrl -}}
{{- end -}}
{{- end -}}

{{- define "podiumd.keycloak.adminHostname" -}}
{{- coalesce .Values.keycloak.hostname.admin .Values.keycloak.config.adminFrontendUrl -}}
{{- end -}}

{{/*
The lower-case host name of a URL or a bare host ("Keycloak.example.nl:443/x"
gives "keycloak.example.nl"); empty for an empty value.
*/}}
{{- define "podiumd.hostOf" -}}
{{- $u := trim (toString (. | default "")) -}}
{{- /* Regular expressions instead of urlParse, which fails the render on a malformed URL
     before the caller can name the app and key. */ -}}
{{- $u = regexReplaceAll "^[A-Za-z][A-Za-z0-9+.-]*://" $u "" -}}
{{- $u = regexReplaceAll "^[^/?#]*@" $u "" -}}
{{- lower (regexFind "^[^/:?#]*" $u) -}}
{{- end -}}

{{/*
The setup-configuration data of a Maykin-style subchart, parsed the way the
subchart renders it: through tpl, in the subchart's own scope (its .Values
with the umbrella's global, .Chart, .Files). Empty when the app,
global.configuration or the app's configuration is off, no setup-configuration
Job runs (neither the sub-chart's hook nor podiumd's plain Job from
podiumd.maykinConfigJobApps), or the data is empty. Returns YAML; a map with an "Error" key when the
data is not YAML.
Usage: {{- $data := include "podiumd.configurationData" (dict "root" $ "component" "openzaak") | fromYaml -}}
*/}}
{{- define "podiumd.configurationData" -}}
{{- /* A disabled subchart is not in .Subcharts. */ -}}
{{- $sc := index (.root.Subcharts | default dict) .component -}}
{{- if $sc -}}
{{- $cfg := $sc.Values.configuration | default dict -}}
{{- $job := $cfg.job | default dict -}}
{{- $jobRuns := or (include "podiumd.dependencyEnabled" $job) (has .component (splitList " " (include "podiumd.maykinConfigJobApps" .root))) -}}
{{- if and (($sc.Values.global | default dict).configuration | default dict).enabled $cfg.enabled $cfg.data $jobRuns -}}
{{- $raw := $cfg.data -}}
{{- if not (kindIs "string" $raw) -}}{{- $raw = toYaml $raw -}}{{- end -}}
{{- if contains "{{" $raw -}}{{- $raw = tpl $raw $sc -}}{{- end -}}
{{- $raw | fromYaml | toYaml -}}
{{- end -}}
{{- end -}}
{{- end -}}

{{/*
The zgw_consumers services that setup-configuration creates for one component,
as a list of {identifier, api_root}; empty when setup-configuration does not
run or zgw_consumers_config_enable is not "true".
Usage: {{- $svcs := include "podiumd.zgwServices" (dict "root" $ "component" "openformulieren") | fromYamlArray -}}
*/}}
{{- define "podiumd.zgwServices" -}}
{{- $data := include "podiumd.configurationData" . | fromYaml -}}
{{- $out := list -}}
{{- if and $data (eq (toString (index $data "zgw_consumers_config_enable")) "true") -}}
{{- range $svc := (index $data "zgw_consumers" | default dict).services | default list -}}
{{- if and (kindIs "map" $svc) $svc.identifier (kindIs "string" $svc.api_root) -}}
{{- $out = append $out (dict "identifier" (toString $svc.identifier) "api_root" $svc.api_root) -}}
{{- end -}}
{{- end -}}
{{- end -}}
{{- toYaml $out -}}
{{- end -}}

{{/* The Maykin-style components whose setup-configuration creates zgw_consumers services. */}}
{{- define "podiumd.setupConfigurationComponents" -}}
{{- toYaml (list "openzaak" "opennotificaties" "objecten" "openarchiefbeheer" "openklant" "openformulieren" "openinwoner" "referentielijsten" "openbeheer" "openvtb") -}}
{{- end -}}

{{/*
podiumd-chart-49: the enabled Maykin apps whose settings.allowedHosts does not cover
their Service's cluster name <service>.<namespace>.svc.cluster.local, which the
hosting standard requires to work. Also checked: for objecten the objecttypen
compatibility Service's name, which reaches the same pods, and for the charts
with an nginx sidecar their <fullname>-nginx Service, whose nginx passes the
Host header on to Django. The Maykin charts put only the short names in
ALLOWED_HOSTS and take settings.allowedHosts as a fixed string, so an environment
that replaces the chart's ".svc.cluster.local" makes the app answer 400 to that
name. Django lowercases host and pattern, and a pattern with a leading dot also
matches its subdomains. A YAML list of "<app>: <cluster name>"; NOTES.txt warns
with it.
Usage: {{- $missing := include "podiumd.allowedHostsWithoutClusterName" . | fromYamlArray -}}
*/}}
{{- define "podiumd.allowedHostsWithoutClusterName" -}}
{{- $out := list -}}
{{- range $comp := include "podiumd.setupConfigurationComponents" . | fromYamlArray -}}
{{- if include "podiumd.dependencyEnabled" (index $.Values $comp | default dict) -}}
{{- $v := (index $.Subcharts $comp).Values -}}
{{- $fullname := include "podiumd.subchartFullname" (dict "v" $v "chart" $comp "release" $.Release.Name) -}}
{{- $services := list $fullname -}}
{{- if has $comp (list "openzaak" "openarchiefbeheer" "openklant" "openformulieren" "openinwoner" "openbeheer") -}}
{{- $services = append $services (printf "%s-nginx" ($fullname | trunc 57 | trimSuffix "-")) -}}
{{- end -}}
{{- if and (eq $comp "objecten") $.Values.objecttypenCompatService.enabled -}}
{{- $services = append $services "objecttypen" -}}
{{- end -}}
{{- $fqdns := list -}}
{{- range $services -}}{{- $fqdns = append $fqdns (printf "%s.%s.svc.cluster.local" . $.Release.Namespace | lower) -}}{{- end -}}
{{- $hosts := splitList "," ((($v.settings | default dict).allowedHosts | default "") | toString | replace " " "" | lower) -}}
{{- range $fqdn := $fqdns -}}
{{- $ok := false -}}
{{- range $h := $hosts -}}
{{- if or (eq $h "*") (eq $h $fqdn) (and (hasPrefix "." $h) (or (hasSuffix $h $fqdn) (eq $fqdn (trimPrefix "." $h)))) -}}{{- $ok = true -}}{{- end -}}
{{- end -}}
{{- if not $ok -}}{{- $out = append $out (printf "%s: %s" $comp $fqdn) -}}{{- end -}}
{{- end -}}
{{- end -}}
{{- end -}}
{{- toYaml $out -}}
{{- end -}}

{{/*
A Maykin app's env entries, which its subchart renders from extraEnvVars
(values.yaml sets that to this template, and the subchart renders it with tpl
in its own context): podiumdEnvVars, with each entry whose name the
environment's extraEnvVarsAppend also has replaced in place by the
environment's, then the environment's other entries. Values may hold templates
(the redis-ha addresses), so the list is rendered with tpl in the app's context.
Usage, in a subchart's values: extraEnvVars: '{{ include "podiumd.appExtraEnv" . }}'
*/}}
{{- define "podiumd.appExtraEnv" -}}
{{- $own := .Values.extraEnvVarsAppend | default list -}}
{{- $ownByName := dict -}}
{{- range $own -}}{{- $_ := set $ownByName (toString .name) . -}}{{- end -}}
{{- $out := list -}}
{{- $podiumdNames := dict -}}
{{- range (.Values.podiumdEnvVars | default list) -}}
{{- $_ := set $podiumdNames (toString .name) true -}}
{{- $out = append $out (get $ownByName (toString .name) | default .) -}}
{{- end -}}
{{- range $own -}}
{{- if not (hasKey $podiumdNames (toString .name)) -}}{{- $out = append $out . -}}{{- end -}}
{{- end -}}
{{- if $out -}}{{- tpl (toYaml $out) . -}}{{- end -}}
{{- end -}}

{{/*
The enabled Maykin apps whose extraEnvVars is not podiumd's template: an
environment's own list replaces it, and the app then misses podiumd's entries.
Usage: {{- $apps := include "podiumd.appsWithOwnExtraEnv" . | fromYamlArray }}
*/}}
{{- define "podiumd.appsWithOwnExtraEnv" -}}
{{- $out := list -}}
{{- range $comp := include "podiumd.setupConfigurationComponents" . | fromYamlArray -}}
{{- if include "podiumd.dependencyEnabled" (index $.Values $comp | default dict) -}}
{{- if ne (toString (index $.Values $comp).extraEnvVars) "{{ include \"podiumd.appExtraEnv\" . }}" -}}
{{- $out = append $out $comp -}}
{{- end -}}
{{- end -}}
{{- end -}}
{{- toYaml $out -}}
{{- end -}}

{{/*
The fullname a subchart gives its resources with the standard Helm
<chart>.fullname helper: fullnameOverride, else <release>-<nameOverride or
chart name>, or just <release> when that already contains the name. For
resources the parent chart must name exactly as the subchart does (eck-stack
0.20.0's KISS Elastic resources, KISS's crawler hook Job).
Usage: {{ include "podiumd.subchartFullname" (dict "v" .Values.kiss "chart" "kiss" "release" .Release.Name) }}
"chart" is the dependency alias when it has one: Helm renames an aliased subchart.
*/}}
{{- define "podiumd.subchartFullname" -}}
{{- if .v.fullnameOverride -}}
{{- .v.fullnameOverride | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- $name := default .chart .v.nameOverride -}}
{{- if contains $name .release -}}
{{- .release | trunc 63 | trimSuffix "-" -}}
{{- else -}}
{{- printf "%s-%s" .release $name | trunc 63 | trimSuffix "-" -}}
{{- end -}}
{{- end -}}
{{- end -}}

{{/*
ClamAV — whether this chart deploys ClamAV (clamav.enabled; a missing key
counts as on, like the subchart condition in Chart.yaml). Used by
networkpolicies.yaml and by the configure-clamav Jobs.
*/}}
{{- define "podiumd.clamav.enabled" -}}
{{- include "podiumd.dependencyEnabled" (.Values.clamav | default dict) -}}
{{- end -}}

{{/*
ClamAV — whether a component's configure-clamav Job renders: the Job is
enabled, and its clamavHost is reachable: this chart's ClamAV is deployed, or
clamavHost points at a clamd outside this chart (anything other than the
default "clamav"). So the default-on Job is left out where no ClamAV runs,
without dropping a Job that an environment enabled for an external clamd.

Usage: {{ include "podiumd.clamavConfigJob.enabled" (dict "root" $ "job" .Values.openformulieren.clamavConfigJob) }}
*/}}
{{- define "podiumd.clamavConfigJob.enabled" -}}
{{- $job := .job | default dict -}}
{{- if and $job.enabled (or (include "podiumd.clamav.enabled" .root) (ne (toString ($job.clamavHost | default "clamav")) "clamav")) -}}true{{- end -}}
{{- end -}}

{{/*
Keycloak — whether the realm import gets the client of a component that is
not part of this chart (keycloak.config.clients.monitoring, .datamigratie):
its enabled flag is not false and its oidcUrl is set. This chart cannot see
whether that component is installed; an environment that runs it sets the
oidcUrl the client's redirect URIs come from.

Usage: {{ include "podiumd.keycloak.externalClientEnabled" .Values.keycloak.config.clients.monitoring }}
*/}}
{{- define "podiumd.keycloak.externalClientEnabled" -}}
{{- if and (ne (toString .enabled) "false") (trim (toString (.oidcUrl | default ""))) -}}true{{- end -}}
{{- end -}}

{{/*
podiumd-chart-50 (interim, until the Maykin charts can turn off the hook): the
apps whose setup_configuration Job podiumd runs as a plain Job. Their own
post-install/post-upgrade hook Jobs ran one after another.
*/}}
{{- define "podiumd.maykinConfigJobApps" -}}
objecten openarchiefbeheer openbeheer openformulieren openinwoner openklant opennotificaties openvtb openzaak referentielijsten
{{- end -}}

{{/*
podiumd-chart-65: a Maykin app's manage.py warns "No OTEL_SERVICE_NAME environment variable set"
at every start when the variable is unset, also with OTEL_SDK_DISABLED. The web, worker and beat
start scripts set it; a Job that runs manage.py directly gets it from here, named after the Job.

Usage: {{ include "podiumd.otelServiceNameEnv" "openzaak-config" | nindent 8 }}
*/}}
{{- define "podiumd.otelServiceNameEnv" -}}
- name: OTEL_SERVICE_NAME
  value: {{ . | quote }}
{{- end -}}

{{/*
The setup_configuration Job of one Maykin app, from the sub-chart's own
templates/job-config.yaml rendered with its own context, as YAML; empty when
the app or its configuration is off.

With <app>.configuration.job.enabled false (podiumd's default) it is a plain
Job: no hook annotations, named <name>-<revision> so every deploy runs it again
(a Job's pod template cannot change), and ttlSecondsAfterFinished so a Job of a
failed revision, which no later upgrade prunes, does not stay behind. Each
container gets OTEL_SERVICE_NAME <name> (podiumd.otelServiceNameEnv) unless the
app's env (extraEnvVarsAppend) sets it. With job.enabled true the sub-chart renders its own hook Job, as before this change;
the YAML returned is then that hook Job (its name is what callers need).

Usage: {{ include "podiumd.maykinConfigJob" (dict "root" $ "alias" "openzaak") }}
*/}}
{{- define "podiumd.maykinConfigJob" -}}
{{- $sub := index .root.Subcharts .alias -}}
{{- if $sub -}}
{{- $plain := not $sub.Values.configuration.job.enabled -}}
{{- $ctx := deepCopy $sub -}}
{{- $_ := set $ctx.Values.configuration.job "enabled" true -}}
{{- $job := include (printf "%s/job-config.yaml" $sub.Template.BasePath) $ctx | fromYaml -}}
{{- if $job.metadata -}}
{{- if $plain -}}
{{- $base := $job.metadata.name -}}
{{- $_ := set $job.metadata "name" (printf "%s-%d" $job.metadata.name .root.Release.Revision) -}}
{{- $annotations := omit ($job.metadata.annotations | default dict) "helm.sh/hook" "helm.sh/hook-delete-policy" "helm.sh/hook-weight" -}}
{{- if $annotations -}}
{{- $_ := set $job.metadata "annotations" $annotations -}}
{{- else -}}
{{- $_ := unset $job.metadata "annotations" -}}
{{- end -}}
{{- $_ := set $job.spec "ttlSecondsAfterFinished" (.root.Values.maykinConfigJobs.ttlSecondsAfterFinished | int) -}}
{{- range $c := $job.spec.template.spec.containers -}}
{{- $env := $c.env | default list -}}
{{- $own := false -}}
{{- range $env -}}{{- if eq (toString .name) "OTEL_SERVICE_NAME" -}}{{- $own = true -}}{{- end -}}{{- end -}}
{{- if not $own -}}
{{- $_ := set $c "env" (concat $env (include "podiumd.otelServiceNameEnv" $base | fromYamlArray)) -}}
{{- end -}}
{{- end -}}
{{- end -}}
{{- toYaml (dict "plain" $plain "job" $job) -}}
{{- end -}}
{{- end -}}
{{- end -}}

{{/*
The pod spec of one Maykin app's web Deployment, from the sub-chart's own
templates/deployment.yaml rendered with its own context, as YAML. Fails when the
sub-chart renders no Deployment named after its ConfigMap.

Usage: {{ include "podiumd.maykinWebPod" (dict "root" $ "alias" "openzaak") | fromYaml }}
*/}}
{{- define "podiumd.maykinWebPod" -}}
{{- $sub := index .root.Subcharts .alias -}}
{{- $name := (include (printf "%s/configmap.yaml" $sub.Template.BasePath) $sub | fromYaml).metadata.name -}}
{{- $web := dict -}}
{{- range $doc := regexSplit "(?m)^---\\s*$" (include (printf "%s/deployment.yaml" $sub.Template.BasePath) $sub) -1 -}}
{{- $d := fromYaml $doc -}}
{{- if and (eq (toString $d.kind) "Deployment") (eq (toString ($d.metadata | default dict).name) $name) -}}{{- $web = $d -}}{{- end -}}
{{- end -}}
{{- if not $web.spec -}}
{{- fail (printf "no web Deployment %q in the %s sub-chart; update podiumd.maykinWebPod in templates/_helpers.tpl" $name .alias) -}}
{{- end -}}
{{- toYaml $web.spec.template.spec -}}
{{- end -}}

{{/*
The env of one Maykin app's web container (podiumd.maykinWebPod) without the
names in "skip", as a YAML list: a Job that runs manage.py in the app's image
then gets the app's settings, Redis password included, as the web pods do.

Usage: {{ include "podiumd.maykinWebEnv" (dict "root" $ "alias" "openforms" "skip" (list "OTEL_SERVICE_NAME")) | nindent 8 }}
*/}}
{{- define "podiumd.maykinWebEnv" -}}
{{- $env := list -}}
{{- range (index (include "podiumd.maykinWebPod" . | fromYaml).containers 0).env | default list -}}
{{- if not (has (toString .name) $.skip) -}}{{- $env = append $env . -}}{{- end -}}
{{- end -}}
{{- with $env -}}{{- toYaml . -}}{{- end -}}
{{- end -}}

{{/*
Whether the Job that imports the podiumd realm is rendered, and its name. The name ends in a
short checksum of the realm ConfigMap, the Job's pod template (it cannot change while the
previous run's Job exists) plus every resolved client secret
(podiumd.keycloak.realmSecretsData, the same values the Secret holds, generated ones included), so
the Job runs again on every realm change: identical values on re-apply give the same name, and a
changed, rotated or newly generated secret a new Job, so Keycloak always gets the secret the
Secret holds. The previous Job is garbage-collected via ttlSecondsAfterFinished. Under `helm
template` (no cluster) generated secrets are random, so the name differs per render there. Read by
templates/keycloak-import-podiumd-realm-job.yaml and the Maykin configuration wait hook.

Usage: {{ include "podiumd.keycloak.podiumdRealmImportJobName" . }}
*/}}
{{- define "podiumd.keycloak.podiumdRealmImportEnabled" -}}
{{- $operator := index .Values "keycloak-operator" -}}
{{- $jobs := $operator.jobs -}}
{{- if and $operator.enabled $jobs.importPodiumdRealm.enabled $jobs.ensureOperatorSa.enabled $jobs.ensureOperatorSa.clientSecret -}}true{{- end -}}
{{- end -}}

{{- define "podiumd.keycloak.podiumdRealmImportJobName" -}}
{{- $realmCfgTpl := include (print $.Template.BasePath "/keycloak-podiumd-realm-config.yaml") . -}}
import-podiumd-realm-job-{{ printf "%s|%s|%s" $realmCfgTpl (include "podiumd.keycloak.realmSecretsData" .) (include "podiumd.keycloak.importPodiumdRealmJob.podTemplate" .) | sha256sum | trunc 10 }}
{{- end -}}

{{/*
redis-ha automatic failover (podiumd-chart-24): "true" when the RedisReplication
gets sentinels, i.e. redis-ha is on with more than one pod and
redis-ha.sentinel.enabled. Empty otherwise.

Usage: {{ if include "podiumd.redisHa.sentinel" . }}
*/}}
{{- define "podiumd.redisHa.sentinel" -}}
{{- $redisOperator := index .Values "redis-operator" | default dict -}}
{{- $redisHa := index $redisOperator "redis-ha" | default dict -}}
{{- if and $redisOperator.enabled $redisHa.enabled (gt (int $redisHa.replicaCount) 1) ($redisHa.sentinel | default dict).enabled -}}
true
{{- end -}}
{{- end -}}

{{/*
Name of the Secret with the redis-ha password (key `password`). The Maykin
apps' podiumdEnvVars in values.yaml name it literally, so that the 4.11.0
migrate script recognises an environment's copy of that entry.
*/}}
{{- define "podiumd.redisHa.authSecretName" -}}
redis-ha-auth
{{- end -}}

{{/*
A Redis address from a Maykin app's settings with the redis-ha password in it,
through the REDIS_PASSWORD variable that the app's podiumdEnvVars sets first
(Kubernetes expands $(VAR) in env values). Both forms the apps use:
host:port/db (CACHE_*, which the app prefixes with redis://) and
redis://host:port/db (Celery). An address of another Redis, or with
credentials already, is returned as it is. podiumd.appExtraEnv renders it in
the app's context.
Usage: '{{ include "podiumd.redisHa.withPassword" .Values.settings.cache.default }}'
*/}}
{{- define "podiumd.redisHa.withPassword" -}}
{{- $v := toString . -}}
{{- $bare := trimPrefix "redis://" $v -}}
{{- if and (hasPrefix "redis-ha-master" $bare) (not (contains "@" $bare)) -}}
{{- if hasPrefix "redis://" $v }}redis://{{ end }}:$(REDIS_PASSWORD)@{{ $bare }}
{{- else -}}
{{- $v -}}
{{- end -}}
{{- end -}}

{{/*
Name of the create-required-catalogi Job: suffixed with a hash of its pod
template, because a Job's pod template cannot change while the previous run's
Job still exists (ttlSecondsAfterFinished). zac-restart-after-openzaak-config
waits for this Job by name.

Usage: {{ include "podiumd.openzaak.createRequiredCatalogiJobName" . }}
*/}}
{{- define "podiumd.openzaak.createRequiredCatalogiJobName" -}}
create-required-catalogi-job-{{ include "podiumd.openzaak.createRequiredCatalogiJob.podTemplate" . | sha256sum | trunc 10 }}
{{- end -}}
