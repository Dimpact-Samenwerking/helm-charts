{{/* The podiumd realm's roles, included by config.yaml. */}}
{{- define "podiumd.keycloak.podiumdRealm.roles" -}}
{{- $root := .root -}}
{{- $on := .on }}
    {{- if not $root.Values.keycloak.config.skipRoles }}
    roles:
      realm:
        - name: podiumd-admin
          description: PodiumD Administrator
        - name: DMT-Functioneel-Beheerder
          description: Datamigratie Functioneel Beheerder
        # PABC functional roles: ZAC sends the user's realm roles to PABC, so
        # each functional role in files/pabc-dataset.json needs a realm role
        # with the same name (attached to the group of that name below).
        # Rendered from the dataset so the two cannot drift apart.
{{- range $fr := ($root.Files.Get "files/pabc-dataset.json" | fromJson).functionalRoles }}
        - name: {{ $fr.name | quote }}
          description: {{ printf "PABC functionele rol %s" $fr.name | quote }}
{{- end }}
      client:
{{- if $on.openarchiefbeheer }}
        abc:
          - name: administrators
{{- end }}
{{- if $on.monitoring }}
        monitoring:
          - name: admin
          - name: editor
          - name: viewer
{{- end }}
{{- if $on.openklant }}
        openklant:
          - name: administrators
{{- end }}
{{- if $on.objecten }}
        objecten:
          - name: administrators
{{- end }}
{{- if $on.openzaak }}
        openzaak:
          - name: administrators
{{- end }}
{{- if $on.opennotificaties }}
        opennotificaties:
          - name: administrators
{{- end }}
{{- if $on.openformulieren }}
        openformulieren:
          - name: administrators
{{- end }}
{{- if $on.openinwoner }}
        openinwoner:
          - name: administrators
{{- end }}
{{- if $on.referentielijsten }}
        referentielijsten:
          - name: administrators
{{- end }}
{{- if $on.openbeheer }}
        openbeheer:
          - name: administrators
{{- end }}
{{- if $root.Values.openvtb.enabled }}
        openvtb:
          - name: administrators
{{- end }}
{{- if $on.openbao }}
        openbao:
          - name: {{ $root.Values.openbao.configuration.uploadersRole | quote }}
{{- end }}
{{- if $on.kiss }}
        kiss:
          - name: Redacteur
          - name: Beheerder
          - name: Klantcontactmedewerker
          - name: Kennisbank
{{- end }}
{{- if $on.zac }}
        zac:
          - name: behandelaar
          - name: beheerder
          - name: coordinator
          - name: raadpleger
          - name: recordmanager
          - name: domein_elk_zaaktype
{{- end }}
{{- if $on.ita }}
        ita:
          - name: ITA_Gebruiker
          - name: ITA_Functioneel_Beheerder
{{- end }}
{{- if $on.pabc }}
        pabc:
          - name: administrator
{{- end }}
{{- if $root.Values.zaakbrug.enabled }}
        zaakbrug:
          - name: administrators
          - name: zaakbrug_admin
          - name: dataadmin
{{- end }}
    {{- end }}
{{- end }}
