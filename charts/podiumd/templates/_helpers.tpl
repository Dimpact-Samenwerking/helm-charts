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
sub-components (e.g. one Frank!Gateway instance) that
need a name distinct from the chart-wide default. Unlike labelsFrontend /
labelsAdapter above, the override name is a call-site argument rather than a
fixed suffix, and it replaces app.kubernetes.io/name outright instead of
relying on a second, later occurrence of the same key winning in rendered
YAML.
Usage: {{ include "podiumd.labelsNamed" (dict "context" $ "name" "frankgateway-inway") }}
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
Init container script of the master realm import Job (podiumd-chart-78): sets
the master realm's frontendUrl before keycloak-config-cli gets its token. Once
frontendUrl is set, Keycloak refuses a token issued on the internal URL, so a
fresh install's first import, which sets it, failed with HTTP 401 on its next
call. This script sets only frontendUrl, then checks it with a new token; a 401
on its own change is expected for the same reason. The PUT carries only
attributes.frontendUrl, so Keycloak leaves the realm's other settings alone.
Nothing changes when frontendUrl already has the value (every upgrade).
Usage: include "podiumd.keycloak.setMasterFrontendUrlScript" <adminFrontendUrl>
*/}}
{{- define "podiumd.keycloak.setMasterFrontendUrlScript" -}}
WANT={{ . | squote }}
BODY={{ dict "attributes" (dict "frontendUrl" .) | toJson | squote }}
KC=http://keycloak-service:8080
token() {
  printf '%s' "$CLIENT_SECRET" | curl -s -X POST "$KC/realms/master/protocol/openid-connect/token" \
    --data-urlencode "grant_type=client_credentials" \
    --data-urlencode "client_id=keycloak-operator" \
    --data-urlencode "client_secret@-" \
    | sed -n 's/.*"access_token"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p'
}
current() {
  curl -s -H "Authorization: Bearer $1" "$KC/admin/realms/master" \
    | sed -n 's/.*"frontendUrl"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p'
}
TOKEN=$(token)
if [ "$(current "$TOKEN")" = "$WANT" ]; then
  echo "The master realm's frontendUrl is already $WANT."
  exit 0
fi
echo "Setting the master realm's frontendUrl to $WANT before the import..."
CODE=$(curl -s -o /dev/null -w "%{http_code}" -X PUT -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" --data "$BODY" "$KC/admin/realms/master")
GOT=$(current "$(token)")
if [ "$GOT" = "$WANT" ]; then
  echo "The master realm's frontendUrl is $WANT (the update answered $CODE)."
  exit 0
fi
echo "The master realm's frontendUrl is '$GOT', not $WANT (the update answered $CODE)."
exit 1
{{- end -}}

{{/*
Renders a container image from a string or a dict with optional registry,
repository, tag, and sha. `sha` is a separate digest field (rather than
embedded in `tag` as "tag@sha256:digest") for an image object that needs
to share its repository/tag/digest with another image object of a
DIFFERENT shape via YAML anchor/alias (e.g. keycloak.image aliasing
keycloak-operator's operator.config.keycloakImage, which the
podiumd-keycloak-operator chart renders as "tag@sha256:<sha>" from a split
field — embedding the digest in .tag there too would produce an invalid
double digest). Absent/empty for every other image object in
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

podSecurity: pod-level fields. The gateway does not talk to the Kubernetes API,
so the ServiceAccount token is never mounted. With securityContext.enabled the
pod gets securityContext.pod plus an fsGroup of the given user's gid.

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
Frank!Gateway — APISIX config.yaml body for one gateway instance.

Rendered from a helper rather than inline so the gateway Deployment can take a
checksum of *its own* instance's config: a range over instances in the config
template would otherwise give every Deployment the same whole-file checksum, so
a change to one instance would roll all of them.

Usage: {{ include "podiumd.frankgateway.config"
          (dict "instance" $inst "name" $name) }}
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
  # TLS data-plane listener; the certificate is the SSL object in apisix.json.
  ssl:
    enable: true
    listen:
      - port: {{ $fg.tls.port }}
  {{- end }}

  # Control API: unauthenticated, so it only listens on the pod's loopback
  # (NW-15). The startup probe asks it which routes are loaded.
  enable_control: true
  control:
    ip: "127.0.0.1"
    port: 9092

# No etcd and no Admin API: everything the gateway serves is in
# conf/apisix.json, rendered from values (podiumd.frankgateway.apisixConf).
deployment:
  role: data_plane
  role_data_plane:
    config_provider: json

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
# Secret and never lands in git or a ConfigMap.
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
Frank!Gateway — apisix.json for one gateway instance: everything it serves.

APISIX runs without etcd and without an Admin API; it loads this file once, at
start-up. The values are therefore the complete truth: a route that is not in
this render does not exist after the rollout.

- routes: this instance's values, the map key as `id`. The chart ships none.
- global_rules:
  - lvbag-accept-crs: LVBAG answers 412 to a request without Accept-Crs, and
    Open Zaak 1.31.1 checks a zaakobject's pand URL without it (open-zaak-23).
    A global rule reaches every environment's own BAG route; a caller's own
    header is kept.
  - clear-consumer-username: X-Consumer-Username is the gateway's claim, set
    only after authentication (openbao-consumer-auth, or APISIX's own auth
    plugins); a caller's own header would reach the upstream and the access
    log's consumer field (podiumd-chart-67). Global rules run before the
    route's plugins, so those still set it afterwards. It uses
    serverless-post-function because APISIX allows a plugin in one global rule
    only, and lvbag-accept-crs holds serverless-pre-function.
  - prometheus-metrics: route-level series for every route.
- ssls and secrets: certificates by reference only, never their content. The
  data-plane certificate is read from the mounted Secret
  (files/frankgateway/secret/file.lua), client certificates from OpenBao
  (files/frankgateway/secret/openbao.lua).

JSON, not YAML: JSON types are explicit, so APISIX reads exactly the types
that Helm rendered.

Usage: {{ include "podiumd.frankgateway.apisixConf" (dict "root" $root "instance" $fg "name" $name) }}
*/}}
{{- define "podiumd.frankgateway.apisixConf" -}}
{{- $fg := .instance -}}
{{- $name := .name -}}
{{- $routes := list -}}
{{- range $id, $route := $fg.routes | default dict -}}
{{- $routes = append $routes (merge (dict "id" $id) $route) -}}
{{- end -}}
{{- $crs := `return function(conf, ctx) local core = require("apisix.core") if core.string.has_prefix(ctx.var.uri, "/lvbag/") and not core.request.header(ctx, "Accept-Crs") then core.request.set_header(ctx, "Accept-Crs", "epsg:28992") end end` -}}
{{- $consumer := `return function(conf, ctx) local core = require("apisix.core") if core.request.header(ctx, "X-Consumer-Username") then core.request.set_header(ctx, "X-Consumer-Username", nil) end end` -}}
{{- $rules := list
      (dict "id" "lvbag-accept-crs" "plugins" (dict "serverless-pre-function" (dict "phase" "rewrite" "functions" (list $crs))))
      (dict "id" "clear-consumer-username" "plugins" (dict "serverless-post-function" (dict "phase" "rewrite" "functions" (list $consumer)))) -}}
{{- if $fg.metrics.enabled -}}
{{- $rules = append $rules (dict "id" "prometheus-metrics" "plugins" (dict "prometheus" (dict "prefer_name" true))) -}}
{{- end -}}
{{- $ssls := list -}}
{{- $secrets := list -}}
{{- if $fg.tls.enabled -}}
{{- $snis := $fg.tls.snis | default (include "podiumd.frankgateway.certDnsNames" (dict "root" .root "instance" $fg "name" $name) | fromYamlArray) -}}
{{- $ssls = append $ssls (dict "id" $name "snis" $snis "cert" "$secret://file/tls/tls.crt" "key" "$secret://file/tls/tls.key") -}}
{{- $secrets = append $secrets (dict "id" "file/tls" "dir" "/tls") -}}
{{- end -}}
{{- with $fg.clientCertificates -}}
{{- range $n, $c := . -}}
{{- $ref := printf "$secret://openbao/gateway/%s" (trimAll "/" $c.openbaoPath) -}}
{{- $ssls = append $ssls (dict "id" (printf "client-%s" $n) "type" "client" "cert" (printf "%s/cert" $ref) "key" (printf "%s/key" $ref)) -}}
{{- end -}}
{{- $secrets = append $secrets (dict "id" "openbao/gateway") -}}
{{- end -}}
{{- dict "routes" $routes "global_rules" $rules "ssls" $ssls "secrets" $secrets | toPrettyJson -}}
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

Explicit tls.secretName wins; otherwise tls.certManager.secretName; otherwise
<instance>-tls, written by cert-manager or supplied out-of-band.

Usage: {{ include "podiumd.frankgateway.tlsSecretName" (dict "instance" $fg "name" $name) }}
*/}}
{{- define "podiumd.frankgateway.tlsSecretName" -}}
{{- $tls := .instance.tls -}}
{{- if $tls.secretName -}}
{{- $tls.secretName -}}
{{- else if $tls.certManager.secretName -}}
{{- $tls.certManager.secretName -}}
{{- else -}}
{{ .name }}-tls
{{- end -}}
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
Frank!Gateway — the OPENBAO_* environment of the gateway pods, read by
files/frankgateway/openbao-client.lua.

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
Keycloak — the value of one key of the keycloak-podiumd-realm-secrets Secret,
which keycloak-config-cli imports as a client secret.

ONE definition for every key: the Secret itself and the import Job's name hash
both read it.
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
# Keep the stderr of the failing step: a login error (wrong secret) and a realm
# error (missing realm, missing admin role or scope) otherwise look the same.
for i in $(seq 1 60); do
  step=login
  if err=$(kc config credentials --server "$KEYCLOAK_URL" --realm master \
       --client keycloak-operator --secret "$CLIENT_SECRET" 2>&1 >/dev/null) \
     && step="get realm $REALM" \
     && err=$(kc get "realms/$REALM" --fields realm 2>&1 >/dev/null); then
    break
  fi
  err=$(printf '%s' "$err" | tail -n 3 | tr '\n' ' ')
  if [ "$i" = 60 ]; then echo "Timed out waiting for Keycloak realm $REALM; last failed step: $step: $err"; exit 1; fi
  echo "Waiting for Keycloak realm $REALM ($i/60); failed step: $step: $err"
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
