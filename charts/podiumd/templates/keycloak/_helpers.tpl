{{/*
Keycloak's helpers: the Keycloak CR and its database, the operator client, the
realm imports and secrets, and the NetworkPolicy peers of the CR.
*/}}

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
call. kcadm update reads the realm and sends it back with only frontendUrl
changed: Keycloak removes every realm attribute a PUT leaves out, such as
keycloak-config-cli's state and checksum. A 401 on that update is expected for
the same reason, so the script logs in again and checks the value. Nothing
changes when frontendUrl already has the value.
Usage: include "podiumd.keycloak.setMasterFrontendUrlScript" <adminFrontendUrl>
*/}}
{{- define "podiumd.keycloak.setMasterFrontendUrlScript" -}}
{{ include "podiumd.kcadmLogin" . }}
WANT={{ . | squote }}
# kcadm's --fields does not expand a map unless the key is named.
current() {
  kc get realms/master --fields 'attributes(frontendUrl)' \
    | sed -n 's/.*"frontendUrl"[[:space:]]*:[[:space:]]*"\([^"]*\)".*/\1/p'
}
if [ "$(current)" = "$WANT" ]; then
  echo "The master realm's frontendUrl is already $WANT."
  exit 0
fi
echo "Setting the master realm's frontendUrl to $WANT before the import..."
kc update realms/master -s "attributes.frontendUrl=$WANT" \
  || echo "The update reported an error; checking the value with a new login."
kc config credentials --server "$KEYCLOAK_URL" --realm master \
  --client keycloak-operator --secret "$CLIENT_SECRET" >/dev/null
GOT=$(current)
if [ "$GOT" = "$WANT" ]; then
  echo "The master realm's frontendUrl is $WANT."
  exit 0
fi
echo "The master realm's frontendUrl is '$GOT', not $WANT."
exit 1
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
`key: "value"` line per client secret. keycloak/podiumd-realm/secrets.yaml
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
Whether the Job that imports the podiumd realm is rendered, and its name. The name ends in a
short checksum of the realm ConfigMap, the Job's pod template (it cannot change while the
previous run's Job exists) plus every resolved client secret
(podiumd.keycloak.realmSecretsData, the same values the Secret holds, generated ones included), so
the Job runs again on every realm change: identical values on re-apply give the same name, and a
changed, rotated or newly generated secret a new Job, so Keycloak always gets the secret the
Secret holds. The previous Job is garbage-collected via ttlSecondsAfterFinished. Under `helm
template` (no cluster) generated secrets are random, so the name differs per render there. Read by
templates/keycloak/podiumd-realm/import-job.yaml and the Maykin configuration wait hook.

Usage: {{ include "podiumd.keycloak.podiumdRealmImportJobName" . }}
*/}}
{{- define "podiumd.keycloak.podiumdRealmImportEnabled" -}}
{{- $operator := index .Values "keycloak-operator" -}}
{{- $jobs := $operator.jobs -}}
{{- if and $operator.enabled $jobs.importPodiumdRealm.enabled $jobs.ensureOperatorSa.enabled $jobs.ensureOperatorSa.clientSecret -}}true{{- end -}}
{{- end -}}

{{- define "podiumd.keycloak.podiumdRealmImportJobName" -}}
{{- $realmCfgTpl := include (print $.Template.BasePath "/keycloak/podiumd-realm/config.yaml") . -}}
import-podiumd-realm-job-{{ printf "%s|%s|%s" $realmCfgTpl (include "podiumd.keycloak.realmSecretsData" .) (include "podiumd.keycloak.importPodiumdRealmJob.podTemplate" .) | sha256sum | trunc 10 }}
{{- end -}}

{{- /*
  Peers for the Keycloak CR's spec.networkPolicy (templates/keycloak/cr.yaml).
  The Keycloak operator renders its own keycloak-network-policy, which opens
  8080 and 9000 to every pod in the cluster; NetworkPolicies are additive, so
  namespace isolation alone cannot close them. Under namespace isolation the
  operator gets the same peers as podiumd-namespace-isolation: this namespace,
  the extra namespaces, the ingress controller for http/https and the
  monitoring namespace for the management port.
  Usage: include "podiumd.networkPolicy.keycloakPeers" (dict "np" $np "port" "http"|"management" "extra" $list)
*/ -}}
{{- define "podiumd.networkPolicy.keycloakPeers" -}}
{{- $nsLabel := .np.namespaceLabel | default "kubernetes.io/metadata.name" }}
- podSelector: {}
{{- if eq .port "http" }}
- namespaceSelector:
    matchLabels:
      {{ $nsLabel }}: {{ .np.ingressControllerNamespace }}
{{- else if .np.monitoringNamespace }}
- namespaceSelector:
    matchLabels:
      {{ $nsLabel }}: {{ .np.monitoringNamespace }}
{{- end }}
{{- range (.np.namespaceIsolation | default dict).extraNamespaces }}
- namespaceSelector:
    matchLabels:
      {{ $nsLabel }}: {{ . }}
{{- end }}
{{- with .extra }}
{{ toYaml . }}
{{- end }}
{{- end }}
