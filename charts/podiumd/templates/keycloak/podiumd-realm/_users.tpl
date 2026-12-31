{{/* The podiumd realm's users, included by config.yaml. */}}
{{- define "podiumd.keycloak.podiumdRealm.users" -}}
{{- $root := .root -}}
{{- $on := .on }}
{{- /* Frank!Gateway dashboard operators, placed in the fg-admins group (or a
       per-instance override of dashboard.auth.adminGroup). keycloak-config-cli
       fully manages the group memberships of users listed in the import — the
       values comment on adminGroupMembers tells operators to use dedicated
       accounts for exactly that reason. A listed user that does not exist yet
       is created enabled, without credentials, and cannot log in until a
       password is set in the admin console. */}}
{{- $fgMembers := dict }}
{{- if $root.Values.frankgateway.enabled }}
{{- range $fgKey, $fgOverride := $root.Values.frankgateway.instances }}
{{- $fgInst := include "podiumd.frankgateway.instanceValues" (dict "root" $root "key" $fgKey "override" $fgOverride) | fromYaml }}
{{- if and $fgInst.enabled $fgInst.dashboard.enabled $fgInst.dashboard.auth.enabled $fgInst.dashboard.auth.adminGroup }}
{{- range $u := ($fgInst.dashboard.auth.adminGroupMembers | default list) }}
{{- $paths := get $fgMembers $u | default dict }}
{{- $_ := set $paths (printf "/%s" $fgInst.dashboard.auth.adminGroup) true }}
{{- $_ := set $fgMembers $u $paths }}
{{- end }}
{{- end }}
{{- end }}
{{- end }}
{{- /* An empty list, not null, when no user is left. */}}
    users:{{ if not (or $on.zac $on.pabc $fgMembers) }} []{{ end }}
{{- if $on.zac }}
      - username: "service-account-{{ $root.Values.zac.keycloak.adminClient.id }}"
        enabled: "true"
        totp: "false"
        serviceAccountClientId: "{{ $root.Values.zac.keycloak.adminClient.id }}"
        clientRoles:
          realm-management:
            - "view-users"
          account:
            - "view-groups"
{{- end }}
{{- if $on.pabc }}
      - username: "service-account-{{ $root.Values.pabc.settings.keycloakAdmin.clientId }}"
        enabled: "true"
        totp: "false"
        serviceAccountClientId: "{{ $root.Values.pabc.settings.keycloakAdmin.clientId }}"
        clientRoles:
          realm-management:
            - "view-users"
            - "view-realm"
          account:
            - "view-groups"
{{- end }}
{{- range $u := keys $fgMembers | sortAlpha }}
      - username: {{ $u | quote }}
        enabled: "true"
        groups:
{{- range $p := keys (get $fgMembers $u) | sortAlpha }}
          - {{ $p | quote }}
{{- end }}
{{- end }}
{{- end }}
