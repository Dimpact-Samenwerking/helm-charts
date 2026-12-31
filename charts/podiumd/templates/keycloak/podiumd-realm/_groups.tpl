{{/* The podiumd realm's groups, included by config.yaml. */}}
{{- define "podiumd.keycloak.podiumdRealm.groups" -}}
{{- $root := .root -}}
{{- $on := .on }}
{{- /* Frank!Gateway dashboard operator group(s), collected here because they
       must render even under skipGroups: true (the default). skipGroups
       exists to keep the import's hands off gemeente-managed ZAC/KISS groups;
       fg-admins is chart-owned — oauth2-proxy hard-requires membership of it
       (dashboard.auth.adminGroup), so an import that skipped it would lock
       every operator out of a dashboard the same values file enables.
       Distinct names are collected because adminGroup is per-instance
       overridable; the default yields one group shared by all classes. */}}
{{- $fgAdminGroups := dict }}
{{- if $root.Values.frankgateway.enabled }}
{{- range $fgKey, $fgOverride := $root.Values.frankgateway.instances }}
{{- $fgInst := include "podiumd.frankgateway.instanceValues" (dict "root" $root "key" $fgKey "override" $fgOverride) | fromYaml }}
{{- if and $fgInst.enabled $fgInst.dashboard.enabled $fgInst.dashboard.auth.enabled $fgInst.dashboard.auth.adminGroup }}
{{- $_ := set $fgAdminGroups $fgInst.dashboard.auth.adminGroup true }}
{{- end }}
{{- end }}
{{- end }}
    {{- if or (not $root.Values.keycloak.config.skipGroups) $fgAdminGroups }}
    groups:
    {{- end }}
    {{- if not $root.Values.keycloak.config.skipGroups }}
      - name: administrators
        path: /administrators
        attributes:
          description:
            - "Administrators"
        realmRoles:
          - "podiumd-admin"
          - "administrators"
        clientRoles:
{{- if $on.zac }}
          zac:
            - "recordmanager"
            - "domein_elk_zaaktype"
            - "beheerder"
            - "coordinator"
            - "raadpleger"
            - "behandelaar"
{{- end }}
{{- if $on.openarchiefbeheer }}
          abc:
            - "administrators"
{{- end }}
{{- if $on.ita }}
          ita:
            - "ITA_Gebruiker"
            - "ITA_Functioneel_Beheerder"
{{- end }}
{{- if $on.monitoring }}
          monitoring:
            - "admin"
{{- end }}
{{- if $on.objecten }}
          objecten:
            - "administrators"
{{- end }}
{{- if $on.openzaak }}
          openzaak:
            - "administrators"
{{- end }}
{{- if $on.openklant }}
          openklant:
            - "administrators"
{{- end }}
{{- if $on.openformulieren }}
          openformulieren:
            - "administrators"
{{- end }}
{{- if $on.openinwoner }}
          openinwoner:
            - "administrators"
{{- end }}
{{- if $on.opennotificaties }}
          opennotificaties:
            - "administrators"
{{- end }}
{{- if $on.referentielijsten }}
          referentielijsten:
            - "administrators"
{{- end }}
{{- if $on.openbeheer }}
          openbeheer:
            - "administrators"
{{- end }}
{{- if $root.Values.openvtb.enabled }}
          openvtb:
            - "administrators"
{{- end }}
{{- if $on.pabc }}
          pabc:
            - "administrator"
{{- end }}
{{- if $root.Values.zaakbrug.enabled }}
          zaakbrug:
            - "administrators"
{{- end }}
      - name: "behandelaars"
        path: "/behandelaars"
        attributes:
          description:
            - "Behandelaars"
        realmRoles:
          - "behandelaars"
{{- if $on.zac }}
        clientRoles:
          zac:
            - "domein_elk_zaaktype"
            - "behandelaar"
            - "raadpleger"
{{- end }}
      - name: coordinators
        path: /coordinators
        attributes:
          description:
            - "Coordinators"
        realmRoles:
          - "coordinators"
{{- if $on.zac }}
        clientRoles:
          zac:
            - "domein_elk_zaaktype"
            - "coordinator"
            - "raadpleger"
            - "behandelaar"
{{- end }}
      - name: recordmanagers
        path: /recordmanagers
        attributes:
          description:
            - "Recordmanagers"
        realmRoles:
          - "recordmanagers"
{{- if $on.zac }}
        clientRoles:
          zac:
            - "domein_elk_zaaktype"
            - "coordinator"
            - "behandelaar"
            - "raadpleger"
            - "recordmanager"
{{- end }}
      - name: beheerders
        path: /beheerders
        attributes:
          description:
            - "Beheerders"
        realmRoles:
          - "beheerders"
{{- if $on.zac }}
        clientRoles:
          zac:
            - "domein_elk_zaaktype"
            - "coordinator"
            - "behandelaar"
            - "beheerder"
            - "raadpleger"
            - "recordmanager"
{{- end }}
      - name: raadplegers
        path: /raadplegers
        attributes:
          description:
            - "Raadplegers"
        realmRoles:
          - "raadplegers"
{{- if $on.zac }}
        clientRoles:
          zac:
            - "domein_elk_zaaktype"
            - "raadpleger"
{{- end }}
{{- /* A PABC functional role in files/pabc-dataset.json without a hand-written
       group above (with its ZAC client roles) still gets a group carrying its
       realm role, so the dataset alone decides which groups exist. */}}
{{- $pabcRoleGroups := list "administrators" "behandelaars" "coordinators" "recordmanagers" "beheerders" "raadplegers" }}
{{- range $fr := ($root.Files.Get "files/pabc-dataset.json" | fromJson).functionalRoles }}
{{- if not (has $fr.name $pabcRoleGroups) }}
      - name: {{ $fr.name | quote }}
        path: "/{{ $fr.name }}"
        attributes:
          description:
            - {{ printf "PABC functionele rol %s" $fr.name | quote }}
        realmRoles:
          - {{ $fr.name | quote }}
{{- end }}
{{- end }}
{{- if $on.openbao }}
      - name: {{ $root.Values.openbao.configuration.uploadersGroup | quote }}
        path: "/{{ $root.Values.openbao.configuration.uploadersGroup }}"
        attributes:
          description:
            - "OpenBao secret uploaders"
        clientRoles:
          openbao:
            - {{ $root.Values.openbao.configuration.uploadersRole | quote }}
{{- end }}
    {{- end }}
{{- /* Frank!Gateway dashboard operators — outside the skipGroups guard on
       purpose, see the collection comment above the groups: key. */}}
{{- range $g := keys $fgAdminGroups | sortAlpha }}
      - name: {{ $g | quote }}
        path: "/{{ $g }}"
        attributes:
          description:
            - "Frank!Gateway dashboard operators"
{{- end }}
{{- with $root.Values.keycloak.config.realmIdentityProviders }}
    {{- toYaml . | nindent 4 }}
{{- end }}
{{- with $root.Values.keycloak.config.realmIdentityProviderMappers }}
    {{- toYaml . | nindent 4 }}
{{- end }}
{{- end }}
