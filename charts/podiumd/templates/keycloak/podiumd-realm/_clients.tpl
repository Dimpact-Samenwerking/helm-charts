{{/* The podiumd realm's clients, included by config.yaml. */}}
{{- define "podiumd.keycloak.podiumdRealm.clients" -}}
{{- $root := .root -}}
{{- $on := .on }}
    clients:
      # Disable built-in self-service portal — all accounts are admin-provisioned.
      - clientId: account-console
        enabled: false
      - clientId: account
        enabled: false
      # admin-cli is unused in this realm (no bootstrap/ROPC flow relies on it here,
      # unlike the master realm — see keycloak/master-realm/config.yaml). Disable the
      # browser-redirect flows and Direct Access Grants (ROPC) for the same reason:
      # close off the unused authorization-code-interception and password-grant
      # surface on this public client. Every admin token in this chart (operator
      # SA bootstrap, create-su-users.sh, openbao-keycloak-setup.py, /kc-idp-secret)
      # comes from the master realm's admin-cli.
      - clientId: admin-cli
        standardFlowEnabled: false
        implicitFlowEnabled: false
        directAccessGrantsEnabled: false
{{- if $on.openzaak }}
      - clientId: openzaak
        name: Open Zaak
        enabled: true
        clientAuthenticatorType: client-secret
{{- if $root.Values.openzaak.configuration.pkceEnabled }}
        attributes:
          pkce.code.challenge.method: S256
{{- end }}
        redirectUris:
          - "{{ $root.Values.openzaak.configuration.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.openzaak.configuration.oidcUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_OPENZAAK)
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              user.attribute: "foo"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "groups"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "openzaak"
{{- end }}
{{- if $on.openarchiefbeheer }}
      - clientId: abc
        name: Open Archiefbeheer
        enabled: true
        clientAuthenticatorType: client-secret
{{- if $root.Values.openarchiefbeheer.configuration.pkceEnabled }}
        attributes:
          pkce.code.challenge.method: S256
{{- end }}
        redirectUris:
          - "{{ $root.Values.openarchiefbeheer.configuration.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.openarchiefbeheer.configuration.oidcUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_OPENARCHIEFBEHEER)
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              user.attribute: "foo"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "groups"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "abc"
{{- end }}
{{- if $on.monitoring }}
      - clientId: monitoring
        name: {{ $root.Values.keycloak.config.clients.monitoring.name|quote }}
        enabled: {{ $root.Values.keycloak.config.clients.monitoring.enabled }}
        standardFlowEnabled: true
        implicitFlowEnabled: false
        directAccessGrantsEnabled: false
        secret: $(KC_SECRET_MONITORING)
        clientAuthenticatorType: client-secret
        redirectUris:
          - "{{ $root.Values.keycloak.config.clients.monitoring.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.keycloak.config.clients.monitoring.oidcUrl | trimSuffix "/" }}/*"
        authorizationServicesEnabled: "true"
        serviceAccountsEnabled: "true"
        protocolMappers:
          - name: "user-roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "true"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "monitoring_roles"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "monitoring"
          - name: "all-users-are-viewers"
            protocol: "openid-connect"
            protocolMapper: "oidc-hardcoded-role-mapper"
            consentRequired: false
            config:
              role: "monitoring.viewer"
{{- end }}
{{- if $on.datamigratie }}
      - clientId: datamigratie
        name: {{ $root.Values.keycloak.config.clients.datamigratie.name|quote }}
        enabled: {{ $root.Values.keycloak.config.clients.datamigratie.enabled }}
        secret: $(KC_SECRET_DATAMIGRATIE)
        clientAuthenticatorType: client-secret
        redirectUris:
          - "{{ $root.Values.keycloak.config.clients.datamigratie.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.keycloak.config.clients.datamigratie.oidcUrl | trimSuffix "/" }}/*"
        authorizationServicesEnabled: "true"
        serviceAccountsEnabled: "true"
        protocolMappers:
          - name: "realm-roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-realm-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "true"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "roles"
              jsonType.label: "String"
          - name: "all-users-are-viewers"
            protocol: "openid-connect"
            protocolMapper: "oidc-hardcoded-role-mapper"
            consentRequired: false
            config:
              role: "DMT-Functioneel-Beheerder"
{{- end }}
{{- if $root.Values.zaakbrug.enabled }}
      - clientId: zaakbrug
        name: {{ $root.Values.keycloak.config.clients.zaakbrug.name | quote }}
        enabled: {{ $root.Values.keycloak.config.clients.zaakbrug.enabled }}
        secret: $(KC_SECRET_ZAAKBRUG)
        clientAuthenticatorType: client-secret
        standardFlowEnabled: true
        directAccessGrantsEnabled: false
        redirectUris:
          - "{{ $root.Values.keycloak.config.clients.zaakbrug.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.keycloak.config.clients.zaakbrug.oidcUrl | trimSuffix "/" }}/*"
        protocolMappers:
          # Flattens zaakbrug client roles into a top-level "roles" claim.
          # Frank!Framework authoritiesClaimName=roles reads this; Frank rejects
          # claim names with more than one dot, so the default nested
          # resource_access.zaakbrug.roles cannot be used.
          - name: "zaakbrug-client-roles-to-roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "true"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "roles"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "zaakbrug"
{{- end }}
{{- if $on.opennotificaties }}
      - clientId: opennotificaties
        name: Open Notificaties
        enabled: true
        clientAuthenticatorType: client-secret
{{- if $root.Values.opennotificaties.configuration.pkceEnabled }}
        attributes:
          pkce.code.challenge.method: S256
{{- end }}
        redirectUris:
          - "{{ $root.Values.opennotificaties.configuration.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.opennotificaties.configuration.oidcUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_OPENNOTIFICATIES)
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              user.attribute: "foo"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "groups"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "opennotificaties"
{{- end }}
{{- if $on.objecten }}
      - clientId: objecten
        name: Objecten
        enabled: true
        clientAuthenticatorType: client-secret
{{- if $root.Values.objecten.configuration.pkceEnabled }}
        attributes:
          pkce.code.challenge.method: S256
{{- end }}
{{- /* Hostnames that still route to objecten, such as the old objecttypen
     hostname: without them an admin login there gets "Invalid parameter:
     redirect_uri" (podiumd-chart-5). */}}
{{- $objectenUrls := prepend ($root.Values.objecten.configuration.extraOidcUrls | default list) $root.Values.objecten.configuration.oidcUrl }}
        redirectUris:
{{- range $objectenUrls }}
          - "{{ . | trimSuffix "/" }}/*"
{{- end }}
        webOrigins:
{{- range $objectenUrls }}
          - "{{ . | trimSuffix "/" }}/*"
{{- end }}
        secret: $(KC_SECRET_OBJECTEN)
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              user.attribute: "foo"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "groups"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "objecten"
{{- end }}
{{- if $on.openklant }}
      - clientId: openklant
        name: Open Klant
        enabled: true
        clientAuthenticatorType: client-secret
{{- if $root.Values.openklant.configuration.pkceEnabled }}
        attributes:
          pkce.code.challenge.method: S256
{{- end }}
        redirectUris:
          - "{{ $root.Values.openklant.configuration.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.openklant.configuration.oidcUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_OPENKLANT)
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              user.attribute: "foo"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "groups"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "openklant"
{{- end }}
{{- if $on.openformulieren }}
      - clientId: openformulieren
        name: Open Formulieren
        enabled: true
        clientAuthenticatorType: client-secret
{{- if $root.Values.openformulieren.configuration.pkceEnabled }}
        attributes:
          pkce.code.challenge.method: S256
{{- end }}
        redirectUris:
          - "{{ $root.Values.openformulieren.configuration.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.openformulieren.configuration.oidcUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_OPENFORMULIEREN)
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              user.attribute: "foo"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "groups"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "openformulieren"
{{- end }}
{{- if $on.openinwoner }}
      - clientId: openinwoner
        name: Open Inwoner
        enabled: true
        clientAuthenticatorType: client-secret
{{- if $root.Values.openinwoner.configuration.pkceEnabled }}
        attributes:
          pkce.code.challenge.method: S256
{{- end }}
        redirectUris:
          - "{{ $root.Values.openinwoner.configuration.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.openinwoner.configuration.oidcUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_OPENINWONER)
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              user.attribute: "foo"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "groups"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "openinwoner"
{{- end }}
{{- if $on.referentielijsten }}
      - clientId: referentielijsten
        name: Referentielijsten
        enabled: true
        clientAuthenticatorType: client-secret
{{- if $root.Values.referentielijsten.configuration.pkceEnabled }}
        attributes:
          pkce.code.challenge.method: S256
{{- end }}
        redirectUris:
          - "{{ $root.Values.referentielijsten.configuration.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.referentielijsten.configuration.oidcUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_REFERENTIELIJSTEN)
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              user.attribute: "foo"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "groups"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "referentielijsten"
{{- end }}
{{- if $on.openbeheer }}
      - clientId: openbeheer
        name: Open Beheer
        enabled: true
        clientAuthenticatorType: client-secret
{{- if $root.Values.openbeheer.configuration.pkceEnabled }}
        attributes:
          pkce.code.challenge.method: S256
{{- end }}
        redirectUris:
          - "{{ $root.Values.openbeheer.configuration.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.openbeheer.configuration.oidcUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_OPENBEHEER)
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              user.attribute: "foo"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "groups"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "openbeheer"
{{- end }}
{{- if $root.Values.openvtb.enabled }}
      - clientId: openvtb
        name: Open VTB
        enabled: true
        clientAuthenticatorType: client-secret
{{- if $root.Values.openvtb.configuration.pkceEnabled }}
        attributes:
          pkce.code.challenge.method: S256
{{- end }}
        redirectUris:
          - "{{ $root.Values.openvtb.configuration.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.openvtb.configuration.oidcUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_OPENVTB)
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              user.attribute: "foo"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "groups"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "openvtb"
{{- end }}
{{- if $on.openbao }}
      - clientId: openbao
        name: OpenBao
        enabled: true
        clientAuthenticatorType: client-secret
        redirectUris:
          - "{{ $root.Values.openbao.configuration.oidcUrl | trimSuffix "/" }}/*"
          {{- if $root.Values.openbao.configuration.cliLogin }}
          - "http://localhost:8250/oidc/callback"
          {{- end }}
        webOrigins:
          - "{{ $root.Values.openbao.configuration.oidcUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_OPENBAO)
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              user.attribute: "foo"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "groups"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "openbao"
{{- end }}
{{- if $on.kiss }}
      - clientId: kiss
        name: Kiss
        enabled: true
        clientAuthenticatorType: client-secret
        attributes:
          pkce.code.challenge.method: S256
        redirectUris:
          - "{{ $root.Values.kiss.configuration.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.kiss.configuration.oidcUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_KISS)
        protocolMappers:
          - name: kiss-roles
            protocol: openid-connect
            protocolMapper: oidc-usermodel-client-role-mapper
            config:
              usermodel.clientRoleMapping.clientId: kiss
              multivalued: true
              claim.name: roles
              id.token.claim: true
              access.token.claim: true
              lightweight.claim: true
              userinfo.token.claim: true
              introspection.token.claim: true
          - name: samaccountname
            protocol: openid-connect
            protocolMapper: oidc-usermodel-attribute-mapper
            config:
              introspection.token.claim: true
              userinfo.token.claim: true
              user.attribute: samaccountname
              id.token.claim: true
              lightweight.claim: false
              access.token.claim: true
              claim.name: samaccountname
              jsonType.label: String
{{- end }}
{{- if $on.zac }}
      - clientId: {{ $root.Values.zac.auth.clientId }}
        name: Zaakafhandelcomponent
        enabled: true
        clientAuthenticatorType: client-secret
        # Always rendered: an empty value clears S256 that an earlier import set,
        # so zac.auth.enablePkce: false also turns PKCE off on the client.
        attributes:
          pkce.code.challenge.method: {{ ternary "S256" "" $root.Values.zac.auth.enablePkce | quote }}
        redirectUris:
          - "{{ $root.Values.zac.contextUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.zac.contextUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_ZAC)
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "groups-member"
            protocol: "openid-connect"
            protocolMapper: "oidc-group-membership-mapper"
            consentRequired: false
            config:
              full.path: "false"
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              multivalued: "true"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "group_membership"
{{- end }}
{{- if $on.zac }}
      - clientId: {{ $root.Values.zac.keycloak.adminClient.id }}
        name: Zaakafhandelcomponent Admin Client
        enabled: true
        clientAuthenticatorType: client-secret
        secret: $(KC_SECRET_ZAC_ADMIN)
        standardFlowEnabled: false
        implicitFlowEnabled: false
        directAccessGrantsEnabled: false
        serviceAccountsEnabled: true
        protocolMappers:
          - name: "Client Host"
            protocol: "openid-connect"
            protocolMapper: "oidc-usersessionmodel-note-mapper"
            consentRequired: false
            config:
              user.session.note: "clientHost"
              id.token.claim: "true"
              introspection.token.claim: "true"
              access.token.claim: "true"
              claim.name: "clientHost"
              jsonType.label: "String"
          - name: "Client IP Address"
            protocol: "openid-connect"
            protocolMapper: "oidc-usersessionmodel-note-mapper"
            consentRequired: false
            config:
              user.session.note: "clientAddress"
              id.token.claim: "true"
              introspection.token.claim: "true"
              access.token.claim: "true"
              claim.name: "clientAddress"
              jsonType.label: "String"
          - name: "Client ID"
            protocol: "openid-connect"
            protocolMapper: "oidc-usersessionmodel-note-mapper"
            consentRequired: false
            config:
              user.session.note: "client_id"
              id.token.claim: "true"
              introspection.token.claim: "true"
              access.token.claim: "true"
              claim.name: "client_id"
              jsonType.label: "String"
{{- end }}
{{- if $on.ita }}
      - clientId: ita
        name: Interne Taak Afhandeling
        enabled: true
        clientAuthenticatorType: client-secret
        attributes:
          pkce.code.challenge.method: S256
        redirectUris:
          - "{{ $root.Values.ita.web.oidc.frontendUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.ita.web.oidc.frontendUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_ITA)
        protocolMappers:
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              id.token.claim: "true"
              user.attribute: "foo"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "roles"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "ita"
          - name: "samaccountname"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-attribute-mapper"
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "samaccountname"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "samaccountname"
              jsonType.label: "String"
{{- end }}
{{- if $on.pabc }}
      - clientId: {{ $root.Values.pabc.settings.oidc.clientId }}
        name: PABC OIDC Client
        enabled: true
        clientAuthenticatorType: client-secret
        attributes:
          pkce.code.challenge.method: S256
        redirectUris:
          - "{{ $root.Values.pabc.settings.oidc.oidcUrl | trimSuffix "/" }}/*"
        webOrigins:
          - "{{ $root.Values.pabc.settings.oidc.oidcUrl | trimSuffix "/" }}/*"
        secret: $(KC_SECRET_PABC)
        protocolMappers:
          - name: "client roles"
            protocol: "openid-connect"
            protocolMapper: "oidc-usermodel-client-role-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              multivalued: "true"
              userinfo.token.claim: "false"
              id.token.claim: "true"
              user.attribute: "foo"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "roles"
              jsonType.label: "String"
              usermodel.clientRoleMapping.clientId: "pabc"
{{- end }}
{{- if $on.pabc }}
      - clientId: {{ $root.Values.pabc.settings.keycloakAdmin.clientId }}
        name: PABC Keycloak Admin REST API client
        enabled: true
        clientAuthenticatorType: client-secret
        secret: $(KC_SECRET_PABC_ADMIN)
        serviceAccountsEnabled: true
        # Service-account-only client (PABC's own backend calls the Keycloak Admin
        # REST API) — no interactive login is ever performed with it. Disable the
        # browser flow explicitly instead of leaving it on Keycloak's own default.
        standardFlowEnabled: false
        implicitFlowEnabled: false
        directAccessGrantsEnabled: false
{{- end }}
{{- if $root.Values.frankgateway.enabled }}
{{- /* One dashboard client per enabled gateway instance: apisix-dashboard binds
       a single etcd prefix, so a split deployment runs one dashboard per traffic
       class, each on its own hostname and therefore its own redirect URI. */ -}}
{{- range $fgKey, $fgOverride := $root.Values.frankgateway.instances }}
{{- $fgInst := include "podiumd.frankgateway.instanceValues" (dict "root" $root "key" $fgKey "override" $fgOverride) | fromYaml }}
{{- if and $fgInst.enabled $fgInst.dashboard.enabled $fgInst.dashboard.auth.enabled }}
      - clientId: {{ include "podiumd.frankgateway.oidcClientId" (dict "key" $fgKey) }}
        name: Frank!Gateway Dashboard ({{ $fgKey }})
        description: OIDC client used by oauth2-proxy in front of the Frank!Gateway (APISIX) dashboard to authenticate operator browser sessions.
        enabled: true
        clientAuthenticatorType: client-secret
        secret: $(KC_SECRET_FRANKGATEWAY_DASHBOARD_{{ $fgKey | upper | replace "-" "_" }})
        # Standard authorization-code flow for the dashboard browser session.
        standardFlowEnabled: true
        directAccessGrantsEnabled: false
        serviceAccountsEnabled: false
        publicClient: false
        # Redirects come back to the public oauth2-proxy callback path. The proxy
        # then validates the session and forwards to the frankgateway-shim ->
        # dashboard in-cluster. dashboard.auth.hostname is required when the SSO
        # chain is enabled, so this is non-empty whenever this block is rendered.
        redirectUris:
          - "https://{{ $fgInst.dashboard.auth.hostname }}/oauth2/callback"
        webOrigins:
          - "+"
        protocolMappers:
          - name: "username"
            protocol: "openid-connect"
            protocolMapper: oidc-usermodel-property-mapper
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              user.attribute: "username"
              id.token.claim: "true"
              lightweight.claim: "false"
              access.token.claim: "true"
              claim.name: "preferred_username"
              jsonType.label: "String"
          - name: "groups"
            protocol: "openid-connect"
            protocolMapper: "oidc-group-membership-mapper"
            consentRequired: false
            config:
              introspection.token.claim: "true"
              userinfo.token.claim: "true"
              id.token.claim: "true"
              access.token.claim: "true"
              claim.name: "groups"
              full.path: "false"
{{- end }}
{{- end }}
{{- end }}
{{- end }}
