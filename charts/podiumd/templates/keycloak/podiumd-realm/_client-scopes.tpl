{{/* The podiumd realm's client scopes, included by config.yaml. */}}
{{- define "podiumd.keycloak.podiumdRealm.clientScopes" -}}
{{- $root := .root -}}
{{- $on := .on }}
    clientScopes:
      - name: roles
        description: OpenID Connect scope for add user roles to the access token
        protocol: openid-connect
        protocolMappers:
{{- if $on.zac }}
          - config:
              access.token.claim: "true"
              claim.name: roles
              id.token.claim: "false"
              introspection.token.claim: "false"
              jsonType.label: String
              lightweight.claim: "false"
              multivalued: "true"
              userinfo.token.claim: "false"
              usermodel.clientRoleMapping.clientId: {{ $root.Values.zac.auth.clientId }}
            consentRequired: false
            name: zac roles
            protocol: openid-connect
            protocolMapper: oidc-usermodel-client-role-mapper
{{- end }}
          - config:
              access.token.claim: "true"
              introspection.token.claim: "true"
            consentRequired: false
            name: audience resolve
            protocol: openid-connect
            protocolMapper: oidc-audience-resolve-mapper
          - config:
              access.token.claim: "true"
              claim.name: resource_access.${client_id}.roles
              introspection.token.claim: "true"
              jsonType.label: String
              multivalued: "true"
              user.attribute: foo
            consentRequired: false
            name: client roles
            protocol: openid-connect
            protocolMapper: oidc-usermodel-client-role-mapper
          - config:
              access.token.claim: "true"
              claim.name: realm_access.roles
              introspection.token.claim: "true"
              jsonType.label: String
              multivalued: "true"
              user.attribute: foo
            consentRequired: false
            name: realm roles
            protocol: openid-connect
            protocolMapper: oidc-usermodel-realm-role-mapper
{{- end }}
