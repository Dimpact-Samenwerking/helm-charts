{{/*
Chart label and the labels every resource of this chart carries.
*/}}
{{- define "podiumd-keycloak-operator.chart" -}}
{{- printf "%s-%s" .Chart.Name .Chart.Version | replace "+" "_" | trunc 63 | trimSuffix "-" }}
{{- end }}

{{- define "podiumd-keycloak-operator.labels" -}}
helm.sh/chart: {{ include "podiumd-keycloak-operator.chart" . }}
{{ include "podiumd-keycloak-operator.selectorLabels" . }}
app.kubernetes.io/version: {{ .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
{{- end }}

{{/*
The selector of the operator Deployment and Service. It equals the selector the
adfinis keycloak-operator chart rendered (PodiumD 4.11.0 replaced that chart):
a Deployment's selector cannot change in place, so a different one would fail
the upgrade.
*/}}
{{- define "podiumd-keycloak-operator.selectorLabels" -}}
app.kubernetes.io/name: keycloak-operator
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/component: keycloak-operator
{{- end }}

{{- define "podiumd-keycloak-operator.serviceAccountName" -}}
keycloak-operator
{{- end }}

{{/*
An image as repository:tag@sha256:<sha>, from a dict with repository, tag and a
separate sha field (no digest in the tag). An empty tag is the chart's
appVersion; an empty sha leaves the digest out.
*/}}
{{- define "podiumd-keycloak-operator.image" -}}
{{- .image.repository }}:{{ .image.tag | default .appVersion }}{{ with .image.sha }}@sha256:{{ . }}{{ end }}
{{- end }}
