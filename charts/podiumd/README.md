# podiumd

![Version: 4.11.0](https://img.shields.io/badge/Version-4.11.0-informational?style=flat-square) ![Type: application](https://img.shields.io/badge/Type-application-informational?style=flat-square) ![AppVersion: 4.11.0](https://img.shields.io/badge/AppVersion-4.11.0-informational?style=flat-square)

PodiumD Helm chart

## Requirements

| Repository | Name | Version |
|------------|------|---------|
| @adfinis | keycloak-operator | 1.13.1 |
| @maykinmedia | openarchiefbeheer | 2.1.0 |
| @maykinmedia | openbeheer | 0.1.3 |
| @maykinmedia | openformulieren(openforms) | 2.0.0 |
| @maykinmedia | openinwoner | 2.8.2 |
| @maykinmedia | openklant | 1.14.2 |
| @maykinmedia | opennotificaties | 2.1.0 |
| @maykinmedia | objecten(openobject) | 1.2.0 |
| @maykinmedia | openvtb | 0.2.0 |
| @maykinmedia | openzaak | 1.16.0 |
| @maykinmedia | referentielijsten(referentielijsten) | 0.2.0 |
| @opstree | redis-operator | 0.28.1 |
| @wiremind | clamav | 3.7.3 |
| @worth-nl | omc(notifynl-omc-nodep) | 0.18.3 |
| @zac | zac(zaakafhandelcomponent) | 1.0.427 |
| @zgw-office-addin | zgw-office-addin | 0.0.93 |
| file://../brp-personen-mock | brppersonenmock(brp-personen-mock) | 1.2.10 |
| file://../mi-data | mi(mi-data) | 1.1.0 |
| https://helm.elastic.co | eck-operator | 3.5.0 |
| https://openbao.github.io/openbao-helm | openbao | 0.30.9 |
| https://wearefrank.github.io/charts | zaakbrug | 2.3.38 |
| oci://ghcr.io/interne-taak-afhandeling | ita(internetaakafhandeling) | 3.3.4 |
| oci://ghcr.io/klantinteractie-servicesysteem | kiss(kiss-chart) | 3.3.0 |
| oci://ghcr.io/platform-autorisatie-beheer-component | pabc(pabc) | 2.1.0 |

## Values

| Key | Type | Default | Description |
|-----|------|---------|-------------|
| apiproxy.affinity | object | `{}` |  |
| apiproxy.enabled | bool | `false` |  |
| apiproxy.errorLogLevel | string | `"notice"` | nginx error_log level (debug|info|notice|warn|error|crit|alert|emerg). "debug" logs full request/response headers (incl. injected API keys/toepassing headers) and is very high-volume — use only for short-lived troubleshooting, never leave enabled given the BRP/citizen-data traffic this proxy carries. |
| apiproxy.image.pullPolicy | string | `"IfNotPresent"` |  |
| apiproxy.image.repository | string | `"nginx/nginx-unprivileged"` |  |
| apiproxy.image.tag | string | `"1.31.11@sha256:5eaa31d10e7c17074c2d5ab0fe71e7a232682ed896e5f909905343b9a3a1ea64"` |  |
| apiproxy.imagePullSecrets | list | `[]` |  |
| apiproxy.livenessProbe.initialDelaySeconds | int | `5` |  |
| apiproxy.livenessProbe.periodSeconds | int | `10` |  |
| apiproxy.locations.bag.<<.hostHeader | string | `"lab.api.mijniconnect.nl"` |  |
| apiproxy.locations.bag.<<.sslVerify | string | `""` |  |
| apiproxy.locations.bag.path | string | `"/lvbag/individuelebevragingen/v2/"` |  |
| apiproxy.locations.bag.targetUrl | string | `"https://lab.api.mijniconnect.nl/iconnect/apibagib/v2/"` |  |
| apiproxy.locations.bag.urlRewrite.enabled | bool | `false` |  |
| apiproxy.locations.bag.urlRewrite.internalUrl | string | `"http://api-proxy/lvbag/individuelebevragingen/v2/"` |  |
| apiproxy.locations.brp.<<.hostHeader | string | `"lab.api.mijniconnect.nl"` |  |
| apiproxy.locations.brp.<<.sslVerify | string | `""` |  |
| apiproxy.locations.brp.path | string | `"/haalcentraal/api/brp/"` |  |
| apiproxy.locations.brp.targetUrl | string | `"https://lab.api.mijniconnect.nl/iconnect/apihcbrp/actueel/prtcl/v2/"` |  |
| apiproxy.locations.brp.toepassingDefaultValue | string | `""` |  |
| apiproxy.locations.brp.toepassingHeaderName | string | `""` |  |
| apiproxy.locations.commonSettings.hostHeader | string | `"lab.api.mijniconnect.nl"` |  |
| apiproxy.locations.commonSettings.sslVerify | string | `""` |  |
| apiproxy.locations.kvkBasic.<<.hostHeader | string | `"lab.api.mijniconnect.nl"` |  |
| apiproxy.locations.kvkBasic.<<.sslVerify | string | `""` |  |
| apiproxy.locations.kvkBasic.targetUrl | string | `"https://lab.api.mijniconnect.nl/iconnect/apikvk/basprof/v1/v1/basisprofielen"` |  |
| apiproxy.locations.kvkBranch.<<.hostHeader | string | `"lab.api.mijniconnect.nl"` |  |
| apiproxy.locations.kvkBranch.<<.sslVerify | string | `""` |  |
| apiproxy.locations.kvkBranch.targetUrl | string | `"https://lab.api.mijniconnect.nl/iconnect/apikvk/vesprof/v1/v1/vestigingsprofielen"` |  |
| apiproxy.locations.kvkSearch.<<.hostHeader | string | `"lab.api.mijniconnect.nl"` |  |
| apiproxy.locations.kvkSearch.<<.sslVerify | string | `""` |  |
| apiproxy.locations.kvkSearch.targetUrl | string | `"https://lab.api.mijniconnect.nl/iconnect/apikvk/zoeken/v2/zoeken"` |  |
| apiproxy.nginxCertsSecret | string | `""` | Secret containing client certificate (`client.crt`/`client.key`) and CA bundle (`ca.crt`) for upstream mTLS. Leave empty to disable mTLS and skip the cert volume mount. Upstream certificates are verified either way: against ca.crt from this Secret, or without it against the image's CA bundle (security review NW-16). |
| apiproxy.nodeSelector | object | `{}` |  |
| apiproxy.readinessProbe.initialDelaySeconds | int | `5` |  |
| apiproxy.readinessProbe.periodSeconds | int | `10` |  |
| apiproxy.replicaCount | int | `1` |  |
| apiproxy.resolverIp | string | `"10.0.0.10"` |  |
| apiproxy.resources.limits.cpu | string | `"0.5"` |  |
| apiproxy.resources.limits.memory | string | `"256Mi"` |  |
| apiproxy.resources.requests.cpu | string | `"0.1"` |  |
| apiproxy.resources.requests.memory | string | `"128Mi"` |  |
| apiproxy.service.containerPort | int | `8080` |  |
| apiproxy.service.port | int | `80` |  |
| apiproxy.sslVerifyDepth | int | `6` | Maximum length of the upstream server certificate chain validated by nginx (`proxy_ssl_verify_depth`). Government API gateways occasionally chain through cross-signed intermediates; the nginx default of 1 is too shallow. Per-location overrides: set `apiproxy.locations.<loc>.sslVerifyDepth` to override this global value for a single upstream (e.g. bag, brp, kvkSearch). |
| apiproxy.tolerations | list | `[]` |  |
| brppersonenmock.enabled | bool | `false` |  |
| brppersonenmock.image.repository | string | `"ghcr.io/brp-api/personen-mock"` |  |
| brppersonenmock.image.tag | string | `"2.7.0-202606230850@sha256:024308250beab8a6327d8f4ce91e630b4bcbd650015a4e86df6db437dc8bb4d7"` |  |
| clamav.clamdConfig | string | `"###############\n# General\n###############\n\nDatabaseDirectory /var/lib/clamav\nTemporaryDirectory /tmp\nLogTime yes\n# CUSTOM: Use pid file in tmp\nPidFile /tmp/clamd.pid\nLocalSocket /tmp/clamd.sock\nTCPSocket 3310\nForeground yes\n# Reload database sequentially to avoid double memory usage (~1.2 GiB vs ~2.4 GiB)\n# Scans are briefly blocked during reload, which is acceptable\nConcurrentDatabaseReload no\nMaxThreads 10\n\n###############\n# Results\n###############\n\nDetectPUA yes\nExcludePUA NetTool\nExcludePUA PWTool\nHeuristicAlerts yes\nBytecode yes\n\n###############\n# Scan\n###############\n\nScanPE yes\nDisableCertCheck yes\nScanELF yes\nAlertBrokenExecutables yes\nScanOLE2 yes\nScanPDF yes\nScanSWF yes\nScanMail yes\nPhishingSignatures yes\nPhishingScanURLs yes\nScanHTML yes\nScanArchive yes\n\n###############\n# Limits\n###############\n\nMaxScanSize 150M\nMaxFileSize 100M\n# Match MaxFileSize so stream scans have the same ceiling as file scans\nStreamMaxLength 100M\nMaxRecursion 10\nMaxFiles 15000\nMaxEmbeddedPE 10M\nMaxHTMLNormalize 10M\nMaxHTMLNoTags 2M\nMaxScriptNormalize 5M\nMaxZipTypeRcg 1M\nMaxPartitions 128\nMaxIconsPE 200\nPCREMatchLimit 10000\nPCRERecMatchLimit 10000\n"` |  |
| clamav.extraVolumeMounts[0].mountPath | string | `"/var/lib/clamav"` |  |
| clamav.extraVolumeMounts[0].name | string | `"clamav-data"` |  |
| clamav.freshclamConfig | string | `"###############\n# General\n###############\n\nDatabaseDirectory /var/lib/clamav\nPidFile /tmp/freshclam.pid\n# CUSTOM: Set defined user\nDatabaseOwner 2000\n\n###############\n# Updates\n###############\n\nDatabaseMirror database.clamav.net\nScriptedUpdates yes\nNotifyClamd /etc/clamav/clamd.conf\nBytecode yes\n"` |  |
| clamav.fullnameOverride | string | `"clamav"` |  |
| clamav.image.repository | string | `"clamav/clamav"` |  |
| clamav.image.tag | string | `"1.5.5@sha256:46eb6eaa5c37f92e472b9347090a5bb09f6d2ed57a0fce36af0843ddea98eddd"` |  |
| clamav.metrics.enabled | bool | `false` |  |
| clamav.metrics.extraArgs[0] | string | `"--clamav.retries=1"` |  |
| clamav.metrics.extraArgs[1] | string | `"--clamav.timeout=2s"` |  |
| clamav.metrics.image.repository | string | `"docker.io/sergeymakinen/clamav_exporter"` |  |
| clamav.metrics.image.tag | string | `"v2.1.16@sha256:a1d3e35319207cc0cb8df554e9bdcd0ee56ad1a1f4a5479302b262c3f1326e15"` |  |
| clamav.metrics.serviceMonitor.enabled | bool | `false` |  |
| clamav.nameOverride | string | `"clamav"` |  |
| clamav.persistentVolume.enabled | bool | `true` |  |
| clamav.persistentVolume.size | string | `"2Gi"` |  |
| clamav.persistentVolume.storageClass | string | `"managed-csi"` |  |
| clamav.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| clamav.resources.limits.cpu | string | `"1000m"` |  |
| clamav.resources.limits.memory | string | `"3Gi"` |  |
| clamav.resources.requests.cpu | string | `"250m"` |  |
| clamav.resources.requests.memory | string | `"2Gi"` |  |
| clamav.startupProbe.failureThreshold | int | `9` |  |
| clamav.startupProbe.initialDelaySeconds | int | `60` |  |
| clamav.startupProbe.periodSeconds | int | `30` |  |
| clamav.startupProbe.timeoutSeconds | int | `5` |  |
| eck-operator.config.validateStorageClass | bool | `false` |  |
| eck-operator.createClusterScopedResources | bool | `false` |  |
| eck-operator.enabled | bool | `true` |  |
| eck-operator.image.digest | string | `"sha256:b6f261372d9d9af7b00aab03efea25263314d16063c4d440ac322e52c2fdf314"` |  |
| eck-operator.image.tag | string | `"3.5.0"` |  |
| eck-operator.installCRDs | bool | `true` | the chart installs and upgrades the 12 *.k8s.elastic.co CRDs, in lock-step with the operator version. The CRDs carry helm.sh/resource-policy: keep, so `helm uninstall` never removes them (the Elastic CRs and their data survive). Requires cluster-scope RBAC on the deploying identity. Clusters whose CRDs predate helm ownership (kisselastic era / manual apply) need a one-time adoption: deploy with `--take-ownership` (helm >= 3.17) or annotate the CRDs once — see docs/apps/elastic/migrating-to-eck-stack.md section 4b. Installers without cluster-scope RBAC: set false and apply the CRDs manually (same doc). override: values-enable-observability.yaml sets config.metrics.port and enables podMonitor |
| eck-operator.managedNamespaces | list | `["podiumd"]` | Namespaces the ECK operator manages. This MUST equal the namespace the chart is deployed into. Because Helm does not template values.yaml, `.Release.Namespace` cannot be referenced here; the default assumes deployment to `podiumd`. When deploying to a different namespace, override this (e.g. `--set eck-operator.managedNamespaces={<namespace>}` or via ci/values-namespace-scope.example.yaml). Setting it empty makes ECK watch ALL namespaces, which requires cluster-scoped RBAC and is intentionally avoided (createClusterScopedResources: false). See docs/misc/deploying-to-a-custom-namespace.md. |
| eck-operator.podMonitor.enabled | bool | `false` |  |
| eck-operator.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| eck-operator.webhook.enabled | bool | `false` |  |
| frankgateway.accessLog.jsonFormat | bool | `true` |  |
| frankgateway.admin.adminKey | string | `""` |  |
| frankgateway.admin.allowFrom | list | `["10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","127.0.0.1/32"]` | Source CIDRs APISIX accepts on the Admin API (9180), checked before the key. Private ranges by default; narrow to the cluster's pod CIDR per environment. |
| frankgateway.admin.viewerKey | string | `""` |  |
| frankgateway.buffering.clientMaxBodySize | string | `"1g"` | Largest request body the gateway accepts (nginx client_max_body_size); larger requests get 413. "0" = unlimited. |
| frankgateway.buffering.tmpSizeLimit | string | `"2Gi"` | sizeLimit of the gateway's /tmp emptyDir (request-body temp files). |
| frankgateway.clientCertSync.failedJobsHistoryLimit | int | `3` | Failed runs are kept so a sync that has stopped working is visible. |
| frankgateway.clientCertSync.nodeSelector | object | `{}` |  |
| frankgateway.clientCertSync.schedule | string | `"*/5 * * * *"` | Cron schedule of the per-instance sync — also the upper bound on how long a rotation in OpenBao takes to reach the gateway. |
| frankgateway.clientCertSync.successfulJobsHistoryLimit | int | `1` |  |
| frankgateway.dashboard.adminPassword | string | `""` |  |
| frankgateway.dashboard.allowFrom | list | `["10.0.0.0/8","172.16.0.0/12","192.168.0.0/16","127.0.0.1/32"]` | Source CIDRs the dashboard accepts (its own allow_list). Private ranges by default. |
| frankgateway.dashboard.auth.adminGroup | string | `"fg-admins"` |  |
| frankgateway.dashboard.auth.adminGroupMembers | list | `[]` |  |
| frankgateway.dashboard.auth.dnsResolver | string | `"10.0.0.10"` |  |
| frankgateway.dashboard.auth.enabled | bool | `true` |  |
| frankgateway.dashboard.auth.hostname | string | `""` |  |
| frankgateway.dashboard.auth.oauth2Proxy.image.repository | string | `"quay.io/oauth2-proxy/oauth2-proxy"` |  |
| frankgateway.dashboard.auth.oauth2Proxy.image.tag | string | `"v7.15.6@sha256:c3415e8660af553f5e18f5d90db050614c02493c0ac6260ac59442f6d9b12048"` |  |
| frankgateway.dashboard.auth.oauth2Proxy.nodeSelector | object | `{}` |  |
| frankgateway.dashboard.auth.oauth2Proxy.resources.limits.cpu | string | `"250m"` |  |
| frankgateway.dashboard.auth.oauth2Proxy.resources.limits.memory | string | `"256Mi"` |  |
| frankgateway.dashboard.auth.oauth2Proxy.resources.requests.cpu | string | `"10m"` |  |
| frankgateway.dashboard.auth.oauth2Proxy.resources.requests.memory | string | `"64Mi"` |  |
| frankgateway.dashboard.auth.replicas | int | `2` |  |
| frankgateway.dashboard.auth.sessionRedisUrl | string | `""` |  |
| frankgateway.dashboard.auth.shim.image.pullPolicy | string | `"IfNotPresent"` |  |
| frankgateway.dashboard.auth.shim.image.repository | string | `"nginx/nginx-unprivileged"` |  |
| frankgateway.dashboard.auth.shim.image.tag | string | `"1.31.11@sha256:5eaa31d10e7c17074c2d5ab0fe71e7a232682ed896e5f909905343b9a3a1ea64"` |  |
| frankgateway.dashboard.auth.shim.nodeSelector | object | `{}` |  |
| frankgateway.dashboard.auth.shim.resources.limits.cpu | string | `"250m"` |  |
| frankgateway.dashboard.auth.shim.resources.limits.memory | string | `"128Mi"` |  |
| frankgateway.dashboard.auth.shim.resources.requests.cpu | string | `"10m"` |  |
| frankgateway.dashboard.auth.shim.resources.requests.memory | string | `"32Mi"` |  |
| frankgateway.dashboard.enabled | bool | `false` |  |
| frankgateway.dashboard.image.repository | string | `"apache/apisix-dashboard"` |  |
| frankgateway.dashboard.image.tag | string | `"3.0.1-alpine@sha256:b5fafc11b76f998269375192ac33efc992d72aa69bfd7f3eb2ca377906cdbb6d"` |  |
| frankgateway.dashboard.ingress.clusterIssuer | string | `"letsencrypt-prod"` |  |
| frankgateway.dashboard.ingress.enabled | bool | `false` |  |
| frankgateway.dashboard.networkPolicy.enabled | bool | `false` | Opt-in: NetworkPolicies that let only the oauth2-proxy reach the shim and only the shim reach the dashboard (NW-03). Off by default. |
| frankgateway.dashboard.nodeSelector | object | `{}` |  |
| frankgateway.dashboard.replicas | int | `2` |  |
| frankgateway.dashboard.resources.limits.cpu | string | `"500m"` |  |
| frankgateway.dashboard.resources.limits.memory | string | `"512Mi"` |  |
| frankgateway.dashboard.resources.requests.cpu | string | `"25m"` |  |
| frankgateway.dashboard.resources.requests.memory | string | `"128Mi"` |  |
| frankgateway.enabled | bool | `false` |  |
| frankgateway.etcd.image.repository | string | `"quay.io/coreos/etcd"` |  |
| frankgateway.etcd.image.tag | string | `"v3.6.15@sha256:7cf6622cb09b111289eed8a0cce3478e4f01d5048b0e0a1ed208299f3419334d"` |  |
| frankgateway.etcd.nodeSelector | object | `{}` |  |
| frankgateway.etcd.podDisruptionBudget.enabled | bool | `true` |  |
| frankgateway.etcd.podDisruptionBudget.maxUnavailable | int | `1` |  |
| frankgateway.etcd.podDisruptionBudget.unhealthyPodEvictionPolicy | string | `"AlwaysAllow"` |  |
| frankgateway.etcd.replicas | int | `3` |  |
| frankgateway.etcd.resources.limits.cpu | string | `"500m"` |  |
| frankgateway.etcd.resources.limits.memory | string | `"512Mi"` |  |
| frankgateway.etcd.resources.requests.cpu | string | `"50m"` |  |
| frankgateway.etcd.resources.requests.memory | string | `"192Mi"` |  |
| frankgateway.etcd.storage | string | `"2Gi"` |  |
| frankgateway.etcd.storageClassName | string | `""` |  |
| frankgateway.etcd.topologySpreadConstraints | list | `[]` |  |
| frankgateway.image.repository | string | `"ghcr.io/wearefrank/frank-gateway"` |  |
| frankgateway.image.tag | string | `"1.3.1@sha256:110f6d97e7a108db996af3157c2e83e55a1ff23408e604be245e384d38654b41"` |  |
| frankgateway.instances.internal.enabled | bool | `true` |  |
| frankgateway.instances.inway.enabled | bool | `true` |  |
| frankgateway.instances.outway.enabled | bool | `true` |  |
| frankgateway.metrics.enabled | bool | `false` |  |
| frankgateway.metrics.serviceMonitor.enabled | bool | `false` |  |
| frankgateway.metrics.serviceMonitor.interval | string | `"30s"` |  |
| frankgateway.networkPolicies.clusterCidr | string | `""` |  |
| frankgateway.networkPolicies.dnsNamespace | string | `"kube-system"` |  |
| frankgateway.networkPolicies.enabled | bool | `false` |  |
| frankgateway.networkPolicies.ingressNamespace | string | `""` |  |
| frankgateway.networkPolicies.ingressNamespaceLabel | string | `"kubernetes.io/metadata.name"` |  |
| frankgateway.networkPolicies.monitoringNamespace | string | `"monitoring"` |  |
| frankgateway.nodeSelector | object | `{}` |  |
| frankgateway.openbao.addr | string | `""` |  |
| frankgateway.openbao.failMode | string | `"closed"` |  |
| frankgateway.openbao.kvVersion | string | `"2"` |  |
| frankgateway.openbao.mount | string | `""` |  |
| frankgateway.openbao.tokenSecret.key | string | `"token"` |  |
| frankgateway.openbao.tokenSecret.name | string | `"frankgateway-openbao-token"` |  |
| frankgateway.podDisruptionBudget.enabled | bool | `true` |  |
| frankgateway.podDisruptionBudget.maxUnavailable | int | `1` |  |
| frankgateway.podDisruptionBudget.unhealthyPodEvictionPolicy | string | `"AlwaysAllow"` |  |
| frankgateway.replicas | int | `2` |  |
| frankgateway.resources.limits.cpu | string | `"1"` |  |
| frankgateway.resources.limits.memory | string | `"1Gi"` |  |
| frankgateway.resources.requests.cpu | string | `"100m"` |  |
| frankgateway.resources.requests.memory | string | `"384Mi"` |  |
| frankgateway.securityContext.container | object | `{"allowPrivilegeEscalation":false,"capabilities":{"drop":["ALL"]},"readOnlyRootFilesystem":true}` | Container securityContext; each container also gets runAsUser/runAsGroup from users. |
| frankgateway.securityContext.enabled | bool | `true` | Render the pod and container securityContext below into every Frank!Gateway workload. false: none (the pre-4.10.0 behaviour). |
| frankgateway.securityContext.pod | object | `{"fsGroupChangePolicy":"OnRootMismatch","runAsNonRoot":true,"seccompProfile":{"type":"RuntimeDefault"}}` | Pod securityContext; each pod also gets fsGroup = its user's gid. |
| frankgateway.securityContext.users | object | `{"dashboard":{"gid":65534,"uid":65534},"etcd":{"gid":1001,"uid":1001},"gateway":{"gid":636,"uid":636},"jobs":{"gid":101,"uid":100},"oauth2Proxy":{"gid":65532,"uid":65532},"shim":{"gid":101,"uid":101}}` | Numeric user per image. gateway: `apisix` in frank-gateway; etcd: any (the image runs as root); dashboard: `nobody`; shim: nginx-unprivileged; oauth2Proxy: `nonroot`; jobs: `curl_user` in curlimages/curl. |
| frankgateway.seed.enabled | bool | `true` | Run the seed Job. Off means the chart writes nothing to etcd for this instance; whatever is there stays. |
| frankgateway.seed.job.backoffLimit | int | `3` |  |
| frankgateway.seed.job.image.pullPolicy | string | `"IfNotPresent"` |  |
| frankgateway.seed.job.image.repository | string | `"curlimages/curl"` |  |
| frankgateway.seed.job.image.tag | string | `"8.24.0@sha256:7e4453d5b75226300a567e6b7b865d8c0da503d1550bbf5cd57849d69c8d9d4c"` |  |
| frankgateway.seed.job.nodeSelector | object | `{}` |  |
| frankgateway.seed.job.ttlSecondsAfterFinished | int | `600` | How long the finished Job (and its per-route log) is kept. Must outlast the deploy's Helm timeout, or the Job vanishes under --wait. |
| frankgateway.seed.prune | bool | `false` | Delete routes labelled `managed-by: iac` that are NOT in this render. Off: a route removed from values lingers in etcd until this is turned on. On: values are the complete truth. Routes without the label (made in the dashboard) are never touched either way. |
| frankgateway.tls.certManager.duration | string | `"2160h"` |  |
| frankgateway.tls.certManager.enabled | bool | `false` |  |
| frankgateway.tls.certManager.extraDnsNames | list | `[]` |  |
| frankgateway.tls.certManager.issuer.caBundleSecretRef | object | `{}` |  |
| frankgateway.tls.certManager.issuer.create | bool | `false` |  |
| frankgateway.tls.certManager.issuer.kubernetes.mountPath | string | `"/v1/auth/kubernetes"` |  |
| frankgateway.tls.certManager.issuer.kubernetes.role | string | `"frankgateway-pki"` |  |
| frankgateway.tls.certManager.issuer.kubernetes.serviceAccountName | string | `"frankgateway-pki"` |  |
| frankgateway.tls.certManager.issuer.path | string | `"pki/sign/frankgateway"` |  |
| frankgateway.tls.certManager.issuer.server | string | `""` |  |
| frankgateway.tls.certManager.issuerRef.group | string | `"cert-manager.io"` |  |
| frankgateway.tls.certManager.issuerRef.kind | string | `"ClusterIssuer"` |  |
| frankgateway.tls.certManager.issuerRef.name | string | `""` |  |
| frankgateway.tls.certManager.renewBefore | string | `"720h"` |  |
| frankgateway.tls.certManager.secretName | string | `""` |  |
| frankgateway.tls.enabled | bool | `false` |  |
| frankgateway.tls.port | int | `9443` |  |
| frankgateway.tls.sslSync.enabled | bool | `true` |  |
| frankgateway.tls.sslSync.failedJobsHistoryLimit | int | `3` |  |
| frankgateway.tls.sslSync.nodeSelector | object | `{}` |  |
| frankgateway.tls.sslSync.schedule | string | `"17 3 * * *"` |  |
| frankgateway.tls.sslSync.secretName | string | `""` |  |
| frankgateway.tls.sslSync.snis | list | `[]` |  |
| frankgateway.tls.sslSync.successfulJobsHistoryLimit | int | `1` |  |
| frankgateway.topologySpreadConstraints | list | `[]` |  |
| frankgateway.upstreamTls | object | `{"verify":true}` | Verify the certificate of every https upstream against the image's system CA bundle (nginx proxy_ssl_verify; APISIX's own upstream.tls.verify only applies to Kafka upstreams). Without it the API keys an outway route adds go to whatever answers on the upstream address (security review 4.10.0 NW-07). Set false per instance only for an https upstream with a private CA, and prefer adding that CA to the trust bundle instead. |
| global.configuration.enabled | bool | `true` |  |
| global.configuration.organization | string | `"Example gemeente"` |  |
| global.configuration.overwrite | bool | `true` |  |
| global.imageRegistry | string | `""` |  |
| global.images.alpineK8s.repository | string | `"docker.io/alpine/k8s"` |  |
| global.images.alpineK8s.tag | string | `"1.38.0@sha256:458c9a0c7d1d2b41405b932f03a55d0564b303d29ef65b6e7fbfdd0c989b47a9"` |  |
| global.images.busybox.pullPolicy | string | `"IfNotPresent"` |  |
| global.images.busybox.repository | string | `"library/busybox"` |  |
| global.images.busybox.tag | string | `"1.38.0-glibc@sha256:e4d2621adcb9d3faccbe09f959971a16c1b34e1fdeafa8b62d37f8b139abf67b"` |  |
| global.images.curl.pullPolicy | string | `"IfNotPresent"` |  |
| global.images.curl.repository | string | `"curlimages/curl"` |  |
| global.images.curl.tag | string | `"8.24.0@sha256:7e4453d5b75226300a567e6b7b865d8c0da503d1550bbf5cd57849d69c8d9d4c"` |  |
| global.images.nginx.pullPolicy | string | `"IfNotPresent"` |  |
| global.images.nginx.repository | string | `"nginx/nginx-unprivileged"` |  |
| global.images.nginx.tag | string | `"1.31.11@sha256:5eaa31d10e7c17074c2d5ab0fe71e7a232682ed896e5f909905343b9a3a1ea64"` |  |
| global.images.postgres.pullPolicy | string | `"IfNotPresent"` |  |
| global.images.postgres.repository | string | `"library/postgres"` |  |
| global.images.postgres.tag | string | `"16.16-alpine@sha256:32d89e53fae4fdd5b1dfc4d5b3bab30ddc63bc11828467ac89f80e4fcb9ae585"` |  |
| global.settings.databaseHost | string | `""` |  |
| ita.afdeling.type | string | `"https://ontw-objecten.example.nl/api/v2/objecttypes/REP_CONTACT_AFDELING_UUID_REP"` |  |
| ita.afdeling.typeVersion | int | `1` |  |
| ita.affinity | object | `{}` |  |
| ita.apiConnections.object.apiKey | string | `"REP_OBJECTEN_CREDENTIALS_ITA_TOKEN_REP"` |  |
| ita.apiConnections.object.baseUrl | string | `"https://objecten.example.nl/api/v2/"` |  |
| ita.apiConnections.openKlant.apiKey | string | `"REP_OPENKLANT_CREDENTIALS_ITA_TOKEN_REP"` |  |
| ita.apiConnections.openKlant.baseUrl | string | `"https://openklant.example.nl/klantinteracties/api/v1/"` |  |
| ita.apiConnections.zaakSysteem.baseUrl | string | `"https://openzaak.example.nl"` |  |
| ita.apiConnections.zaakSysteem.clientId | string | `"ita"` |  |
| ita.apiConnections.zaakSysteem.key | string | `"REP_OPENZAAK_CREDENTIALS_ITA_SECRET_REP"` |  |
| ita.database.host | string | `"REP_ITA_DATABASE_HOST_REP"` |  |
| ita.database.name | string | `"ita"` |  |
| ita.database.password | string | `"REP_ITA_DATABASE_PASSWORD_REP"` |  |
| ita.database.port | string | `"5432"` |  |
| ita.database.username | string | `"ita"` |  |
| ita.enabled | bool | `true` |  |
| ita.fullnameOverride | string | `"ita"` |  |
| ita.groep.type | string | `"https://ontw-objecten.example.nl/api/v2/objecttypes/REP_CONTACT_GROEP_UUID_REP"` |  |
| ita.groep.typeVersion | int | `1` |  |
| ita.imagePullSecrets | list | `[]` |  |
| ita.ingress.enabled | bool | `false` |  |
| ita.ita.baseUrl | string | `"https://ita.example.nl"` |  |
| ita.logboek.type | string | `"https://ontw-objecten.example.nl/api/v2/objecttypes/REP_ITA_ACTIVITEITENLOG_UUID_REP"` |  |
| ita.logboek.typeVersion | int | `1` |  |
| ita.medewerker.type | string | `"https://ontw-objecten.example.nl/api/v2/objecttypes/REP_CONTACT_MEDEWERKER_UUID_REP"` |  |
| ita.medewerker.typeVersion | int | `1` |  |
| ita.nameOverride | string | `""` |  |
| ita.nieuweInternetaakNotificatie | object | `{"notification":{"pollerMessage":"Poller uitgevoerd om:"},"schedule":"*/15 * * * *"}` | CronJob die behandelaars waarschuwt bij een nieuwe internetaak. Was tot 3.2.0 de enige poller; schedule en notification stonden toen onder ita.poller. Omgevingen die die sleutels overschrijven moeten ze hierheen verplaatsen, anders vallen ze stil terug op de chart-defaults. poller.notification.hourThreshold is niet meer aanwezig in subchart, dus verwijderd. |
| ita.nodeSelector | object | `{}` |  |
| ita.poller | object | `{"image":{"pullPolicy":"IfNotPresent","repository":"ghcr.io/interne-taak-afhandeling/internetaakafhandeling.poller","tag":"3.3.4@sha256:7528b83e02da84259136f3385ce03a59912592437912f5a8e8d882ca60bdc9e3"},"resources":{"limits":{"cpu":"100m","memory":"256Mi"},"requests":{"cpu":"50m","memory":"128Mi"}}}` | ITA 3.3.0 splitste de poller in twee CronJobs, elk met een eigen POLLER_MODE. Dit blok levert alleen nog het image en de resources die ze allebei gebruiken; schedule en notification zijn verhuisd naar nieuweInternetaakNotificatie hieronder. |
| ita.postgresql.enabled | bool | `false` |  |
| ita.replicaCount | int | `1` |  |
| ita.smtp.enableSsl | string | `"true"` |  |
| ita.smtp.fromEmail | string | `""` |  |
| ita.smtp.host | string | `"mail.example.nl"` |  |
| ita.smtp.password | string | `""` |  |
| ita.smtp.port | string | `"587"` |  |
| ita.smtp.username | string | `""` |  |
| ita.tolerations | list | `[]` |  |
| ita.verlopenContactverzoekHerinneringNotificatie | object | `{"enabled":false,"schedule":"0 7 * * 1-5"}` | Nieuw in ITA 3.3.0: dagelijkse herinnering voor verlopen contactverzoeken, op werkdagen om 07:00. Standaard uitgeschakeld, er zit nog een fout in de e-mail Zie ook DRT-726 |
| ita.web.image.pullPolicy | string | `"IfNotPresent"` |  |
| ita.web.image.tag | string | `"3.3.4@sha256:0befd039cf7027e7781cdff8ef6ea122df9ae808fb5a7703fc5713b63cd26a8c"` |  |
| ita.web.oidc.authority | string | `"REP_ITA_OIDC_AUTHORITY_REP"` |  |
| ita.web.oidc.clientId | string | `"ita"` |  |
| ita.web.oidc.clientSecret | string | `"REP_ITA_OIDC_CLIENT_SECRET_REP"` |  |
| ita.web.oidc.emailClaimType | string | `"email"` |  |
| ita.web.oidc.frontendUrl | string | `""` | Public https URL of the ITA frontend; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://ita.example.nl`. |
| ita.web.oidc.functioneelBeheerderRole | string | `"ITA_Functioneel_Beheerder"` |  |
| ita.web.oidc.itaSystemAccessRole | string | `"ITA_Gebruiker"` |  |
| ita.web.oidc.nameClaimType | string | `"name"` |  |
| ita.web.oidc.objectregisterMedewerkerIdClaimType | string | `"samaccountname"` |  |
| ita.web.oidc.roleClaimType | string | `"roles"` |  |
| ita.web.resources.limits.cpu | string | `"200m"` |  |
| ita.web.resources.limits.memory | string | `"256Mi"` |  |
| ita.web.resources.requests.cpu | string | `"100m"` |  |
| ita.web.resources.requests.memory | string | `"128Mi"` |  |
| ita.web.service.port | int | `80` |  |
| ita.web.service.type | string | `"ClusterIP"` |  |
| keycloak-operator.enableServiceMonitor | bool | `true` | Render the write Role and RoleBinding the Keycloak operator needs to manage the ServiceMonitor for Keycloak metrics (templates/keycloak-operator-servicemonitor-rbac.yaml). On by default. Set false on a cluster without Prometheus (no monitoring.coreos.com ServiceMonitor CRD) to leave out that Role. With the CRD installed the Role is rendered anyway: the operator then manages a ServiceMonitor whatever this value says, and without the Role the Keycloak CR stays InProgress. |
| keycloak-operator.enabled | bool | `true` |  |
| keycloak-operator.fullnameOverride | string | `"keycloak"` |  |
| keycloak-operator.jobs.configCliResources | object | `{"limits":{"cpu":"2","memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources for the kc-config-cli containers (Spring Boot JVM app) in import-podiumd-realm and import-master-realm jobs. |
| keycloak-operator.jobs.ensureOperatorSa.clientSecret | string | `""` |  |
| keycloak-operator.jobs.ensureOperatorSa.enabled | bool | `true` |  |
| keycloak-operator.jobs.ensureOperatorSa.image.pullPolicy | string | `"IfNotPresent"` |  |
| keycloak-operator.jobs.ensureOperatorSa.image.repository | string | `"curlimages/curl"` |  |
| keycloak-operator.jobs.ensureOperatorSa.image.tag | string | `"8.24.0@sha256:7e4453d5b75226300a567e6b7b865d8c0da503d1550bbf5cd57849d69c8d9d4c"` |  |
| keycloak-operator.jobs.ensureOperatorSa.resources | object | `{"limits":{"cpu":"2","memory":"1Gi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources of the Job's two Keycloak-image init containers: copy-keycloak-build and bootstrap-operator-sa (kc.sh bootstrap-admin service, a JVM). |
| keycloak-operator.jobs.ensurePodiumdAdminUser.enabled | bool | `true` |  |
| keycloak-operator.jobs.ensurePodiumdAdminUser.image.pullPolicy | string | `"IfNotPresent"` |  |
| keycloak-operator.jobs.ensurePodiumdAdminUser.image.repository | string | `"library/postgres"` |  |
| keycloak-operator.jobs.ensurePodiumdAdminUser.image.tag | string | `"16.16-alpine@sha256:32d89e53fae4fdd5b1dfc4d5b3bab30ddc63bc11828467ac89f80e4fcb9ae585"` |  |
| keycloak-operator.jobs.ensurePodiumdAdminUser.initImage.registry | string | `""` |  |
| keycloak-operator.jobs.ensurePodiumdAdminUser.initImage.repository | string | `"python"` |  |
| keycloak-operator.jobs.ensurePodiumdAdminUser.initImage.tag | string | `"3.15.3-slim@sha256:614f36057c9e5cc2d5e0f537d9e6986170e27bc010d05aefe969ab3e11da9f5f"` |  |
| keycloak-operator.jobs.importMasterRealm.enabled | bool | `true` |  |
| keycloak-operator.jobs.importPodiumdRealm.enabled | bool | `true` |  |
| keycloak-operator.jobs.keycloakUrl | string | `""` | Keycloak URL used by the realm-import jobs (keycloak-config-cli). Empty = in-cluster service (http://keycloak-service:8080). Set only when the jobs must reach Keycloak via another URL; note the public admin host can sit behind a gateway IP-allowlist that blocks cluster egress (403). |
| keycloak-operator.jobs.repairClientScopes.enabled | bool | `true` | Run the keycloak-repair-client-scopes Job on every deploy; see docs/apps/keycloak/keycloak-default-client-scopes.md. |
| keycloak-operator.jobs.repairClientScopes.resources | object | `{"limits":{"cpu":"2","memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources for the kcadm.sh (JVM) container of that Job. |
| keycloak-operator.jobs.resources | object | `{"limits":{"cpu":"200m","memory":"128Mi"},"requests":{"cpu":"50m","memory":"64Mi"}}` | Resources applied to lightweight keycloak job containers (curl, python, psql): ensure-operator-sa, ensure-podiumd-admin-user. |
| keycloak-operator.operator.config.keycloakImage.repository | string | `"quay.io/keycloak/keycloak"` |  |
| keycloak-operator.operator.config.keycloakImage.sha | string | `"2fb894a2f22d48cecaf538fa7c552e6cbd8958dbd4f39f5c2718fbdf37778b17"` |  |
| keycloak-operator.operator.config.keycloakImage.tag | string | `"26.8.4"` |  |
| keycloak-operator.operator.image.repository | string | `"quay.io/keycloak/keycloak-operator"` |  |
| keycloak-operator.operator.image.sha | string | `"d3b4c5060e2d654075e078fcfcba27c27e9dfd04e6462a39f5d3b00ae64fdf1f"` |  |
| keycloak-operator.operator.image.tag | string | `"26.8.4"` |  |
| keycloak-operator.operator.podSecurityContext | object | `{"seccompProfile":{"type":"RuntimeDefault"}}` | Pod-level seccomp for the operator (WH-03). |
| keycloak-operator.operator.resources.limits.cpu | string | `"500m"` |  |
| keycloak-operator.operator.resources.limits.memory | string | `"768Mi"` |  |
| keycloak-operator.operator.resources.requests.cpu | string | `"100m"` |  |
| keycloak-operator.operator.resources.requests.memory | string | `"128Mi"` |  |
| keycloak-operator.operator.securityContext | object | `{"allowPrivilegeEscalation":false,"capabilities":{"drop":["ALL"]},"runAsNonRoot":true,"runAsUser":1000}` | The operator image runs as uid 1000; enforce non-root (runAsNonRoot audit 2026-10-21). |
| keycloak-operator.serviceAccount.create | bool | `false` |  |
| keycloak.additionalOptions[0].name | string | `"health-enabled"` |  |
| keycloak.additionalOptions[0].value | string | `"true"` |  |
| keycloak.additionalOptions[1].name | string | `"metrics-enabled"` |  |
| keycloak.additionalOptions[1].value | string | `"true"` |  |
| keycloak.additionalOptions[2].name | string | `"cache"` |  |
| keycloak.additionalOptions[2].value | string | `"ispn"` |  |
| keycloak.additionalOptions[3].name | string | `"cache-stack"` |  |
| keycloak.additionalOptions[3].value | string | `""` |  |
| keycloak.auth.adminPassword | string | `""` |  |
| keycloak.auth.adminUser | string | `"admin"` |  |
| keycloak.config.accessTokenLifespan | int | `60` |  |
| keycloak.config.adminFrontendUrl | string | `"https://keycloak-admin.example.nl"` |  |
| keycloak.config.clients.datamigratie.enabled | bool | `true` |  |
| keycloak.config.clients.datamigratie.name | string | `"Datamigratie"` |  |
| keycloak.config.clients.datamigratie.oidcUrl | string | `""` | Public https URL of the standalone Datamigratie app; the Keycloak client's redirect URIs are built from it. Empty: Datamigratie is not installed and the realm gets no `datamigratie` client. The render fails on an example.nl URL. E.g. `https://datamigratie.example.nl`. |
| keycloak.config.clients.datamigratie.secret | string | `""` |  |
| keycloak.config.clients.monitoring.enabled | bool | `true` |  |
| keycloak.config.clients.monitoring.name | string | `"Monitoring (Grafana)"` |  |
| keycloak.config.clients.monitoring.oidcUrl | string | `""` | Public https URL of Grafana from the monitoring-logging chart; the Keycloak client's redirect URIs are built from it. Empty: monitoring-logging is not installed and the realm gets no `monitoring` client. The render fails on an example.nl URL. E.g. `https://monitoring.example.nl`. |
| keycloak.config.clients.monitoring.secret | string | `""` |  |
| keycloak.config.clients.zaakbrug.enabled | bool | `true` |  |
| keycloak.config.clients.zaakbrug.name | string | `"Zaakbrug Frank!Framework console"` |  |
| keycloak.config.clients.zaakbrug.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while this client is enabled (keycloak.config.clients.zaakbrug.enabled, and zaakbrug.enabled) and this is empty or an example.nl URL. E.g. `https://zaakbrug.example.nl`. |
| keycloak.config.clients.zaakbrug.secret | string | `""` |  |
| keycloak.config.oidcExtraHosts | list | `[]` | Hosts other than this Keycloak that an app's OIDC endpoints (configuration.data, oidc_op_*_endpoint) may use, e.g. an Entra ID tenant's login host. The render fails on any other host. |
| keycloak.config.realm | string | `"podiumd"` | identity provider mapper for the admin realm adminIdentityProviderMappers: {} |
| keycloak.config.realmDisplayName | string | `"PodiumD"` |  |
| keycloak.config.realmFrontendUrl | string | `"https://keycloak.example.nl"` |  |
| keycloak.config.skipGroups | bool | `true` |  |
| keycloak.config.skipRoles | bool | `true` |  |
| keycloak.config.smtp.from | string | `"noreply@example.nl"` |  |
| keycloak.config.smtp.fromDisplayName | string | `"Example Gemeente"` |  |
| keycloak.config.smtp.port | string | `"587"` |  |
| keycloak.config.smtp.server | string | `"mail.example.nl"` |  |
| keycloak.config.smtp.ssl | string | `"false"` |  |
| keycloak.config.smtp.starttls | string | `"true"` |  |
| keycloak.db | object | `{"database":"","host":"","passwordSecret":{"key":"","name":""},"port":"","usernameSecret":{"key":"","name":""},"vendor":""}` | db uses the new keycloak-operator CRD structure (falls back to externalDatabase.*) |
| keycloak.externalDatabase.database | string | `""` |  |
| keycloak.externalDatabase.host | string | `"postgres"` |  |
| keycloak.externalDatabase.password | string | `""` |  |
| keycloak.externalDatabase.port | int | `5432` |  |
| keycloak.externalDatabase.user | string | `""` |  |
| keycloak.externalDatabase.vendor | string | `"postgres"` |  |
| keycloak.features.disabled | list | `["impersonation","device-flow","ciba"]` | Keycloak features turned off (`--features-disabled`). Default: admins logging in as another user (`impersonation`) and the device and CIBA login flows, which no PodiumD client uses. An unknown name stops Keycloak from starting. |
| keycloak.features.enabled | list | `[]` |  |
| keycloak.hostname | object | `{"admin":"","hostname":"","useRealmFrontendUrl":false}` | hostname configuration for keycloak-operator. `hostname` falls back to config.adminFrontendUrl, or with `useRealmFrontendUrl` to config.realmFrontendUrl first; `admin` falls back to config.adminFrontendUrl |
| keycloak.hostname.useRealmFrontendUrl | bool | `false` | Without `hostname`, use config.realmFrontendUrl as Keycloak's public hostname instead of config.adminFrontendUrl. For fresh installs; on an existing environment, turning it on moves the public hostname and restarts Keycloak (see docs/apps/keycloak/keycloak-BASICS.md). |
| keycloak.http.httpEnabled | bool | `true` |  |
| keycloak.image.registry | string | `""` |  |
| keycloak.image.repository | string | `"quay.io/keycloak/keycloak"` |  |
| keycloak.image.sha | string | `"2fb894a2f22d48cecaf538fa7c552e6cbd8958dbd4f39f5c2718fbdf37778b17"` |  |
| keycloak.image.tag | string | `"26.8.4"` |  |
| keycloak.ingress.enabled | bool | `false` |  |
| keycloak.instances | string | `"2"` | instances is the new operator-style replica count (falls back to replicaCount) |
| keycloak.keycloakConfigCli.image.registry | string | `""` |  |
| keycloak.keycloakConfigCli.image.repository | string | `"adorsys/keycloak-config-cli"` |  |
| keycloak.keycloakConfigCli.image.tag | string | `"6.6.0-26.8.1@sha256:1fafe0823820981c5d33d0e7682a27a817f4a178ab6933387a5c2fca366f92f2"` |  |
| keycloak.name | string | `"keycloak"` |  |
| keycloak.networkPolicy.extraFrom.http | list | `[]` | Extra NetworkPolicyPeer entries allowed on Keycloak's http/https ports under namespace isolation, e.g. `[{namespaceSelector: {matchLabels: {kubernetes.io/metadata.name: monitoring}}}]` for a Grafana that calls Keycloak in-cluster. |
| keycloak.networkPolicy.extraFrom.management | list | `[]` | Extra NetworkPolicyPeer entries allowed on Keycloak's management port (9000) under namespace isolation. |
| keycloak.podDisruptionBudget.enabled | bool | `true` | Render a PodDisruptionBudget for the Keycloak pods (only when instances is more than 1). |
| keycloak.podDisruptionBudget.maxUnavailable | int | `1` | Keycloak pods a node drain may evict at the same time. |
| keycloak.podDisruptionBudget.unhealthyPodEvictionPolicy | string | `"AlwaysAllow"` | Lets a drain evict a Keycloak pod that is not Ready. |
| keycloak.podTemplate.metadata.labels.app | string | `"keycloak"` |  |
| keycloak.podTemplate.metadata.labels.version | string | `"26.8.4"` |  |
| keycloak.podTemplate.spec.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchExpressions[0].key | string | `"app"` |  |
| keycloak.podTemplate.spec.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchExpressions[0].operator | string | `"In"` |  |
| keycloak.podTemplate.spec.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchExpressions[0].values[0] | string | `"keycloak"` |  |
| keycloak.podTemplate.spec.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| keycloak.podTemplate.spec.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].weight | int | `100` |  |
| keycloak.podTemplate.spec.containers[0].livenessProbe.failureThreshold | int | `5` |  |
| keycloak.podTemplate.spec.containers[0].livenessProbe.httpGet.path | string | `"/health/live"` |  |
| keycloak.podTemplate.spec.containers[0].livenessProbe.httpGet.port | int | `9000` |  |
| keycloak.podTemplate.spec.containers[0].livenessProbe.httpGet.scheme | string | `"HTTP"` |  |
| keycloak.podTemplate.spec.containers[0].livenessProbe.initialDelaySeconds | int | `0` |  |
| keycloak.podTemplate.spec.containers[0].livenessProbe.periodSeconds | int | `30` |  |
| keycloak.podTemplate.spec.containers[0].livenessProbe.timeoutSeconds | int | `5` |  |
| keycloak.podTemplate.spec.containers[0].name | string | `"keycloak"` |  |
| keycloak.podTemplate.spec.containers[0].readinessProbe.failureThreshold | int | `3` |  |
| keycloak.podTemplate.spec.containers[0].readinessProbe.httpGet.path | string | `"/health/ready"` |  |
| keycloak.podTemplate.spec.containers[0].readinessProbe.httpGet.port | int | `9000` |  |
| keycloak.podTemplate.spec.containers[0].readinessProbe.httpGet.scheme | string | `"HTTP"` |  |
| keycloak.podTemplate.spec.containers[0].readinessProbe.initialDelaySeconds | int | `0` |  |
| keycloak.podTemplate.spec.containers[0].readinessProbe.periodSeconds | int | `10` |  |
| keycloak.podTemplate.spec.containers[0].readinessProbe.timeoutSeconds | int | `5` |  |
| keycloak.podTemplate.spec.containers[0].resources.limits.cpu | string | `"1000m"` |  |
| keycloak.podTemplate.spec.containers[0].resources.limits.memory | string | `"1Gi"` |  |
| keycloak.podTemplate.spec.containers[0].resources.requests.cpu | string | `"250m"` |  |
| keycloak.podTemplate.spec.containers[0].resources.requests.memory | string | `"512Mi"` |  |
| keycloak.podTemplate.spec.containers[0].securityContext.allowPrivilegeEscalation | bool | `false` |  |
| keycloak.podTemplate.spec.containers[0].securityContext.capabilities.drop[0] | string | `"ALL"` |  |
| keycloak.podTemplate.spec.containers[0].securityContext.runAsNonRoot | bool | `true` |  |
| keycloak.podTemplate.spec.containers[0].securityContext.runAsUser | int | `1000` |  |
| keycloak.podTemplate.spec.containers[0].securityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| keycloak.podTemplate.spec.containers[0].startupProbe.failureThreshold | int | `66` |  |
| keycloak.podTemplate.spec.containers[0].startupProbe.httpGet.path | string | `"/health/started"` |  |
| keycloak.podTemplate.spec.containers[0].startupProbe.httpGet.port | int | `9000` |  |
| keycloak.podTemplate.spec.containers[0].startupProbe.httpGet.scheme | string | `"HTTP"` |  |
| keycloak.podTemplate.spec.containers[0].startupProbe.initialDelaySeconds | int | `0` |  |
| keycloak.podTemplate.spec.containers[0].startupProbe.periodSeconds | int | `5` |  |
| keycloak.podTemplate.spec.containers[0].startupProbe.timeoutSeconds | int | `5` |  |
| keycloak.podTemplate.spec.securityContext.fsGroup | int | `1000` |  |
| keycloak.podTemplate.spec.securityContext.runAsNonRoot | bool | `true` |  |
| keycloak.podTemplate.spec.securityContext.runAsUser | int | `1000` |  |
| keycloak.podTemplate.spec.securityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| keycloak.proxy | object | `{"headers":"xforwarded"}` | new keycloak entrypoint configuration, falls back to proxyHeaders if headers is not set |
| keycloak.resources.limits.cpu | string | `"1000m"` |  |
| keycloak.resources.limits.memory | string | `"2Gi"` |  |
| keycloak.resources.requests.cpu | string | `"500m"` |  |
| keycloak.resources.requests.memory | string | `"1700Mi"` |  |
| keycloak.secretsName | string | `"keycloak-secrets"` |  |
| keycloak.update.strategy | string | `"Auto"` | Keycloak operator update strategy: Auto, Explicit or RecreateOnImageChange. |
| kiss-eck.eck-elasticsearch.enabled | bool | `true` |  |
| kiss-eck.eck-elasticsearch.fullnameOverride | string | `"kiss"` |  |
| kiss-eck.eck-elasticsearch.image | object | `{"repository":"docker.elastic.co/elasticsearch/elasticsearch","tag":"8.19.27@sha256:4e728c003912b4c3d70fcd344e272c1f17bc9805b55463fb7fc4be6da05602df"}` | elasticsearch image; spec.version is the tag's version part. ACR: override repository only. |
| kiss-eck.eck-elasticsearch.nodeSets | list | `[{"config":{"node.roles":["data","ingest","master"],"node.store.allow_mmap":false},"count":3,"name":"default","podTemplate":{"spec":{"containers":[{"name":"elasticsearch","resources":{"limits":{"cpu":"2000m","memory":"2Gi"},"requests":{"cpu":"250m","memory":"2Gi"}}}],"nodeSelector":{}}}}]` | default sizing, kept equal to the previous release (kiss-elastic used elasticsearchCount: 3). Environments can override nodeSets (e.g. nodeSelector, count, storage), the same way openinwoner.eck-elasticsearch.nodeSets is set. Note: volumeClaimTemplates is immutable — during a migration keep it equal to the existing PVCs; changing the size needs a manual recreate (see docs/apps/elastic/migrating-to-eck-stack.md). |
| kiss-eck.eck-enterprise-search | object | `{"config":{"app_search.engine.total_fields.limit":1000,"connector.crawler.crawl.threads.limit":1,"connector.crawler.http.user_agent":"PodiumD-Contact-Elastic-Crawler","connector.crawler.workers.pool_size.limit":1,"kibana.host":"https://kiss-kb-http:5601"},"count":1,"elasticsearchRef":{"name":"kiss"},"enabled":false,"fullnameOverride":"kiss","image":{"repository":"docker.elastic.co/enterprise-search/enterprise-search","tag":"8.19.27@sha256:c429ed397ff2e00b5ca08e0f8af3f8a44ced1e82023921da3e5b0729f91edb8f"},"podTemplate":{"spec":{"nodeSelector":{}}}}` | Uit sinds KISS 3.0.0. KISS bevraagt de Elasticsearch-indices rechtstreeks en crawlt met de Elastic Open Crawler, dus Enterprise Search wordt nergens meer voor gebruikt. De connector.crawler-instellingen hieronder waren voor de oude crawler; die zitten nu per site onder kiss.settings.syncJobs.website. Relevance- en precision-tuning gebeurde in Kibana en werd in Enterprise Search opgeslagen; dat had al geen effect meer, KISS 3.0.0 gebruikt vast precision 6. Aanzetten kan nog, maar levert alleen een ongebruikte pod op. |
| kiss-eck.eck-enterprise-search.image | object | `{"repository":"docker.elastic.co/enterprise-search/enterprise-search","tag":"8.19.27@sha256:c429ed397ff2e00b5ca08e0f8af3f8a44ced1e82023921da3e5b0729f91edb8f"}` | enterprise-search image; spec.version is the tag's version part. ACR: override repository only. |
| kiss-eck.eck-kibana.config."server.publicBaseUrl" | string | `"https://kiss-kb-http:5601"` |  |
| kiss-eck.eck-kibana.count | int | `1` |  |
| kiss-eck.eck-kibana.elasticsearchRef.name | string | `"kiss"` |  |
| kiss-eck.eck-kibana.enabled | bool | `true` |  |
| kiss-eck.eck-kibana.fullnameOverride | string | `"kiss"` |  |
| kiss-eck.eck-kibana.image | object | `{"repository":"docker.elastic.co/kibana/kibana","tag":"8.19.27@sha256:a3cf94682f552120a9b88a75bb13008bb91893618c9950160e7b5ec0e9dcc519"}` | kibana image; spec.version is the tag's version part. ACR: override repository only. |
| kiss-eck.eck-kibana.podTemplate.spec.containers[0].env[0].name | string | `"NODE_OPTIONS"` |  |
| kiss-eck.eck-kibana.podTemplate.spec.containers[0].env[0].value | string | `"--max-old-space-size=768"` |  |
| kiss-eck.eck-kibana.podTemplate.spec.containers[0].name | string | `"kibana"` |  |
| kiss-eck.eck-kibana.podTemplate.spec.containers[0].resources.limits.cpu | string | `"1000m"` |  |
| kiss-eck.eck-kibana.podTemplate.spec.containers[0].resources.limits.memory | string | `"2Gi"` |  |
| kiss-eck.eck-kibana.podTemplate.spec.containers[0].resources.requests.cpu | string | `"100m"` |  |
| kiss-eck.eck-kibana.podTemplate.spec.containers[0].resources.requests.memory | string | `"1Gi"` |  |
| kiss-eck.eck-kibana.podTemplate.spec.nodeSelector | object | `{}` |  |
| kiss-eck.eck-kibana.podTemplate.spec.securityContext.fsGroup | int | `1000` |  |
| kiss-eck.eck-kibana.podTemplate.spec.securityContext.runAsNonRoot | bool | `true` |  |
| kiss-eck.eck-kibana.podTemplate.spec.securityContext.runAsUser | int | `1000` |  |
| kiss-eck.enabled | bool | `true` |  |
| kiss.adapter.baseUrl | string | `""` |  |
| kiss.adapter.clientId | string | `"kiss_intern"` |  |
| kiss.adapter.esuite.baseUrl | string | `""` |  |
| kiss.adapter.esuite.clientId | string | `"<kiss>"` |  |
| kiss.adapter.esuite.contactverzoektypen | list | `[]` |  |
| kiss.adapter.esuite.isDefault | bool | `true` |  |
| kiss.adapter.esuite.secret | string | `""` |  |
| kiss.adapter.extraEnvVars | list | `[]` | Optionally specify extra list of additional environment variables. |
| kiss.adapter.extraVolumeMounts | list | `[]` | Optionally specify extra list of additional volumeMounts, for example to trust extra ca certificates. |
| kiss.adapter.extraVolumes | list | `[]` | Optionally specify extra list of additional volumes, for example to trust extra ca certificates. |
| kiss.adapter.image.pullPolicy | string | `"IfNotPresent"` |  |
| kiss.adapter.image.repository | string | `"ghcr.io/icatt-menselijk-digitaal/podiumd-adapter"` |  |
| kiss.adapter.image.tag | string | `"0.6.7@sha256:089d07a6efdfcab07b61b1a75b4d26c14099cc9b206a56419e36ef6f28a26a68"` |  |
| kiss.adapter.objecten.afdelingUUID | string | `""` |  |
| kiss.adapter.objecten.baseUrl | string | `""` |  |
| kiss.adapter.objecten.baseUrlExtern | string | `""` |  |
| kiss.adapter.objecten.baseUrlIntern | string | `""` |  |
| kiss.adapter.objecten.groepUUID | string | `""` |  |
| kiss.adapter.objecten.interneTaakUUID | string | `""` |  |
| kiss.adapter.objecten.kennisartikelUUID | string | `""` |  |
| kiss.adapter.objecten.medewerkerUUID | string | `""` |  |
| kiss.adapter.objecten.token | string | `""` |  |
| kiss.adapter.objecten.vacUUID | string | `""` |  |
| kiss.adapter.resources.limits.cpu | string | `"200m"` |  |
| kiss.adapter.resources.limits.memory | string | `"256Mi"` |  |
| kiss.adapter.resources.requests.cpu | string | `"10m"` |  |
| kiss.adapter.resources.requests.memory | string | `"100Mi"` |  |
| kiss.adapter.secret | string | `""` |  |
| kiss.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/component" | string | `"web"` |  |
| kiss.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"contact"` |  |
| kiss.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| kiss.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].weight | int | `100` |  |
| kiss.configuration.oidcSecret | string | `"<kiss>"` |  |
| kiss.configuration.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://kiss.example.nl`. |
| kiss.enabled | bool | `true` |  |
| kiss.extraEnvVars | list | `[]` | Optionally specify extra list of additional environment variables. Not necesarry for KvK / BRP headers, use the settings for these |
| kiss.extraVolumeMounts | list | `[]` | Optionally specify extra list of additional volumeMounts, for example to trust extra ca certificates. |
| kiss.extraVolumes | list | `[]` | Optionally specify extra list of additional volumes, for example to trust extra ca certificates. |
| kiss.fullnameOverride | string | `"contact"` |  |
| kiss.image.pullPolicy | string | `"IfNotPresent"` |  |
| kiss.image.tag | string | `"3.3.0@sha256:909bdd5bfe6623d96cb31227a3ab014d8fc786b1527022f6ab47016e60b71e30"` |  |
| kiss.imagePullSecrets | list | `[]` |  |
| kiss.nameOverride | string | `"contact"` |  |
| kiss.nodeSelector | object | `{}` |  |
| kiss.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| kiss.resources.requests.cpu | string | `"100m"` |  |
| kiss.resources.requests.memory | string | `"256Mi"` |  |
| kiss.settings.afdelingen.baseUrl | string | `""` |  |
| kiss.settings.afdelingen.objectTypeUrl | string | `""` |  |
| kiss.settings.afdelingen.token | string | `""` |  |
| kiss.settings.database.host | string | `""` |  |
| kiss.settings.database.name | string | `""` |  |
| kiss.settings.database.password | string | `""` |  |
| kiss.settings.database.port | int | `5432` |  |
| kiss.settings.database.username | string | `""` |  |
| kiss.settings.elastic.baseUrl | string | `""` |  |
| kiss.settings.elastic.excludedFieldsKennisbank | list | `[]` |  |
| kiss.settings.elastic.password | string | `""` |  |
| kiss.settings.elastic.username | string | `"elastic"` |  |
| kiss.settings.email.enableSsl | bool | `true` |  |
| kiss.settings.email.host | string | `""` |  |
| kiss.settings.email.password | string | `""` |  |
| kiss.settings.email.port | int | `587` |  |
| kiss.settings.email.username | string | `""` |  |
| kiss.settings.feedback.emailFrom | string | `""` |  |
| kiss.settings.feedback.emailTo | string | `""` |  |
| kiss.settings.groepen.baseUrl | string | `""` |  |
| kiss.settings.groepen.objectTypeUrl | string | `""` |  |
| kiss.settings.groepen.token | string | `""` |  |
| kiss.settings.groepsmailboxVerplichting | bool | `false` | New optional key in kiss-chart 3.1.1. Whether a medewerker must be linked to a contact request when the selected afdeling/groep has no groepsmailbox. Chart default shown; no action needed unless an environment wants to require this. |
| kiss.settings.haalCentraal.apiKey | string | `""` |  |
| kiss.settings.haalCentraal.baseUrl | string | `""` |  |
| kiss.settings.kvk.apiKey | string | `""` |  |
| kiss.settings.kvk.baseUrl | string | `""` |  |
| kiss.settings.logboek.baseUrl | string | `""` |  |
| kiss.settings.logboek.objectTypeUrl | string | `""` |  |
| kiss.settings.logboek.objectTypeVersion | int | `1` |  |
| kiss.settings.logboek.token | string | `""` |  |
| kiss.settings.managementInformatie.apiKey | string | `""` |  |
| kiss.settings.oidc.authority | string | `""` |  |
| kiss.settings.oidc.beheerderRole | string | `"Beheerder"` |  |
| kiss.settings.oidc.clientId | string | `"kiss"` |  |
| kiss.settings.oidc.clientSecret | string | `"<kiss>"` |  |
| kiss.settings.oidc.kennisbankRole | string | `"Kennisbank"` |  |
| kiss.settings.oidc.klantcontactmedewerkerRole | string | `"Klantcontactmedewerker"` | Rolnamen zoals ze in de podiumd-realm staan (client kiss). KISS 3.0.0 splitst de redacteursrol in REDACTEUR en BEHEERDER; de realm-config in templates/keycloak-podiumd-realm-config.yaml levert beide rollen. |
| kiss.settings.oidc.medewerkerIdentificatie.claim | string | `"samaccountname"` |  |
| kiss.settings.oidc.medewerkerIdentificatie.truncate | string | `nil` |  |
| kiss.settings.oidc.redacteurRole | string | `"Redacteur"` |  |
| kiss.settings.organisatieIds | list | `[]` |  |
| kiss.settings.registers | list | `[]` |  |
| kiss.settings.syncJobs.crawlerImage | object | `{"pullPolicy":"IfNotPresent","repository":"docker.elastic.co/integrations/crawler","tag":"1.1.0@sha256:7e87a0571129681cfd3053e9bd7998926633e69fbd8da7c29a384f0d7e9ef26e"}` | Elastic Open Crawler, vervangt de Enterprise Search web crawler. Draait als CronJob per site uit syncJobs.website en schrijft rechtstreeks naar Elasticsearch. |
| kiss.settings.syncJobs.image.pullPolicy | string | `"IfNotPresent"` |  |
| kiss.settings.syncJobs.image.tag | string | `"3.3.0@sha256:95aa3b74ecc8e92c63ffa92d62e1e583fe9b92d620972a7a7e74e7f5efc4256e"` |  |
| kiss.settings.syncJobs.indexTemplateImage | object | `{"pullPolicy":"IfNotPresent","repository":"curlimages/curl","tag":"8.24.0@sha256:7e4453d5b75226300a567e6b7b865d8c0da503d1550bbf5cd57849d69c8d9d4c"}` | pre-install/pre-upgrade hook die het search-website* index-template in Elasticsearch registreert. Heeft alleen curl nodig. |
| kiss.settings.syncJobs.kennisbank.baseUrl | string | `""` |  |
| kiss.settings.syncJobs.kennisbank.historyLimit | int | `1` |  |
| kiss.settings.syncJobs.kennisbank.objectTypeUrl | string | `""` |  |
| kiss.settings.syncJobs.kennisbank.resources.requests.cpu | string | `"50m"` |  |
| kiss.settings.syncJobs.kennisbank.resources.requests.memory | string | `"128Mi"` |  |
| kiss.settings.syncJobs.kennisbank.schedule | string | `"*/59 * * * *"` |  |
| kiss.settings.syncJobs.kennisbank.token | string | `""` |  |
| kiss.settings.syncJobs.medewerkers.baseUrl | string | `""` |  |
| kiss.settings.syncJobs.medewerkers.clientId | string | `""` |  |
| kiss.settings.syncJobs.medewerkers.clientSecret | string | `""` |  |
| kiss.settings.syncJobs.medewerkers.historyLimit | int | `1` |  |
| kiss.settings.syncJobs.medewerkers.objectTypeUrl | string | `""` |  |
| kiss.settings.syncJobs.medewerkers.resources.requests.cpu | string | `"50m"` |  |
| kiss.settings.syncJobs.medewerkers.resources.requests.memory | string | `"128Mi"` |  |
| kiss.settings.syncJobs.medewerkers.schedule | string | `"*/59 * * * *"` |  |
| kiss.settings.syncJobs.sharepoint | list | `[]` |  |
| kiss.settings.syncJobs.vac.baseUrl | string | `""` |  |
| kiss.settings.syncJobs.vac.historyLimit | int | `1` |  |
| kiss.settings.syncJobs.vac.manageFromKiss | bool | `false` |  |
| kiss.settings.syncJobs.vac.objectTypeUrl | string | `""` |  |
| kiss.settings.syncJobs.vac.objectTypeVersion | int | `1` |  |
| kiss.settings.syncJobs.vac.resources.requests.cpu | string | `"50m"` |  |
| kiss.settings.syncJobs.vac.resources.requests.memory | string | `"128Mi"` |  |
| kiss.settings.syncJobs.vac.schedule | string | `"*/59 * * * *"` |  |
| kiss.settings.syncJobs.vac.token | string | `""` |  |
| kiss.settings.syncJobs.website | list | `[]` |  |
| maykinConfigJobs | object | `{"ttlSecondsAfterFinished":3600,"wait":{"image":{"repository":"docker.io/alpine/k8s","tag":"1.38.0@sha256:458c9a0c7d1d2b41405b932f03a55d0564b303d29ef65b6e7fbfdd0c989b47a9"},"nodeSelector":{},"resources":{"limits":{"cpu":"100m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}},"restartLimit":2}}` | podiumd-chart-50 (interim): podiumd runs the Maykin apps' setup_configuration Jobs as plain Jobs that start together, and this post-install/post-upgrade hook waits for all of them; it fails the deploy when one of them fails. |
| maykinConfigJobs.ttlSecondsAfterFinished | int | `3600` | Seconds a finished configuration Job stays. A Job of a failed revision is never pruned by Helm, so the TTL removes it. |
| maykinConfigJobs.wait.restartLimit | int | `2` | Restarts of a configuration Job, after Keycloak, the podiumd realm and the app's own rollout are ready, before the wait hook fails the deploy. |
| maykinMigrateJobs.activeDeadlineSeconds | int | `1200` | Seconds before the hook Job fails, the first migration of an empty database included. Helm waits for a hook only up to its own `--timeout` (default 5m), and then fails the whole install or upgrade; give `--timeout` at least the slowest app's first migration (Open Inwoner about 2 minutes on minikube). |
| maykinMigrateJobs.backoffLimit | int | `10` | Retries when `manage.py migrate` fails. The wait for the database does not count: the Job waits for it with `pg_isready`. |
| maykinMigrateJobs.enabled | bool | `true` | podiumd-chart-66: migrate a Maykin app's empty database once, in a hook, before its web Deployment exists: on a fresh install (pre-install), and when an upgrade enables the app (pre-upgrade). Only for an app with more than one web replica (or autoscaling). Without it every web pod migrates at start and all but one restart on "already exists". |
| maykinMigrateJobs.resources.limits.cpu | string | `"1"` |  |
| maykinMigrateJobs.resources.limits.memory | string | `"768Mi"` |  |
| maykinMigrateJobs.resources.requests.cpu | string | `"100m"` |  |
| maykinMigrateJobs.resources.requests.memory | string | `"384Mi"` |  |
| maykinMigrateJobs.ttlSecondsAfterFinished | int | `3600` | Seconds the finished hook Job stays, for its log. |
| mi.enabled | bool | `false` |  |
| mi.image.registry | string | `"mcr.microsoft.com"` |  |
| mi.image.repository | string | `"azure-cli"` |  |
| mi.image.tag | string | `"2.94.1@sha256:32a819682322c5479caff119b47bf5d74ee2c745f779220b719046560c37903a"` |  |
| networkPolicies.enabled | bool | `false` |  |
| networkPolicies.ingressControllerNamespace | string | `""` |  |
| networkPolicies.monitoringNamespace | string | `"monitoring"` |  |
| networkPolicies.namespaceIsolation.enabled | bool | `false` |  |
| networkPolicies.namespaceIsolation.extraNamespaces | list | `[]` |  |
| networkPolicies.namespaceLabel | string | `"kubernetes.io/metadata.name"` |  |
| networkPolicies.protectBackends.enabled | bool | `true` |  |
| networkPolicies.protectBackends.extraFrom.clamav | list | `[]` |  |
| networkPolicies.protectBackends.extraFrom.elasticsearch | list | `[]` |  |
| networkPolicies.protectBackends.extraFrom.etcd | list | `[]` |  |
| networkPolicies.protectBackends.extraFrom.officeConverter | list | `[]` |  |
| networkPolicies.protectBackends.extraFrom.openbao | list | `[]` |  |
| networkPolicies.protectBackends.extraFrom.redis | list | `[]` |  |
| networkPolicies.protectBackends.extraFrom.solr | list | `[]` |  |
| networkPolicies.protectBackends.extraFrom.zaakbrug | list | `[]` |  |
| networkPolicies.protectBackends.extraFrom.zookeeper | list | `[]` |  |
| objecten.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"objecten"` |  |
| objecten.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| objecten.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].weight | int | `100` |  |
| objecten.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"objecten-worker"` |  |
| objecten.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| objecten.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].weight | int | `100` |  |
| objecten.configuration.data | string | `""` |  |
| objecten.configuration.demo.enabled | bool | `false` |  |
| objecten.configuration.enabled | bool | `true` |  |
| objecten.configuration.extraOidcUrls | list | `[]` | Other public https URLs that route to objecten and need the admin login, e.g. `https://objecttypen.example.nl` while the old objecttypen hostname still routes here. Each gets a redirect URI and web origin on the Keycloak client `objecten`. The host must also be in `objecten.settings.allowedHosts`. |
| objecten.configuration.initContainer.enabled | bool | `false` |  |
| objecten.configuration.job.backoffLimit | int | `12` |  |
| objecten.configuration.job.enabled | bool | `false` |  |
| objecten.configuration.job.resources | object | `{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources of the setup_configuration Job (one Django process). podiumd renders this Job (podiumd-chart-50), so it sets them. Peak measured on minikube 2026-11-18: 119-257 MiB. |
| objecten.configuration.job.restartPolicy | string | `"OnFailure"` |  |
| objecten.configuration.job.ttlSecondsAfterFinished | int | `600` |  |
| objecten.configuration.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://objecten.example.nl`. |
| objecten.configuration.pkceEnabled | bool | `false` | Enable PKCE (S256) on the Keycloak client. Keep false: the app cannot send PKCE yet (mozilla-django-oidc-db has no OIDC_USE_PKCE setting, and oidc_use_pkce in configuration.data is not read), so with this on the login fails. See docs/apps/keycloak/keycloak-security-updates.md, PKCE Enforcement. |
| objecten.configuration.secrets.keycloak_client_secret | string | `""` |  |
| objecten.create_required_objecttypen_job.activeDeadlineSeconds | int | `900` |  |
| objecten.create_required_objecttypen_job.backoffLimit | int | `10` |  |
| objecten.create_required_objecttypen_job.enabled | bool | `true` |  |
| objecten.create_required_objecttypen_job.resources.limits.cpu | string | `"200m"` |  |
| objecten.create_required_objecttypen_job.resources.limits.memory | string | `"128Mi"` |  |
| objecten.create_required_objecttypen_job.resources.requests.cpu | string | `"50m"` |  |
| objecten.create_required_objecttypen_job.resources.requests.memory | string | `"64Mi"` |  |
| objecten.create_required_objecttypen_job.updateExistingVersions | list | `[]` |  |
| objecten.extraEnvVars | string | `"{{ include \"podiumd.appExtraEnv\" . }}"` | Do not set: podiumd's template. It renders podiumdEnvVars merged with extraEnvVarsAppend. |
| objecten.extraEnvVarsAppend | list | `[]` | This environment's own environment variables of the app, in the subchart's extraEnvVars format. An entry with a name from podiumdEnvVars replaces podiumd's entry in place; the others follow podiumd's. Values may be templates, as in extraEnvVars. |
| objecten.flower.enabled | bool | `false` |  |
| objecten.fullnameOverride | string | `"objecten"` |  |
| objecten.image.repository | string | `"maykinmedia/open-object"` |  |
| objecten.image.tag | string | `"4.3.0@sha256:502b75f194c15efe673d62648e1f5199589dace3368e16ba2af4b99b2a7c3847"` |  |
| objecten.nameOverride | string | `"objecten"` |  |
| objecten.pdb.create | bool | `true` |  |
| objecten.pdb.maxUnavailable | int | `1` |  |
| objecten.pdb.minAvailable | string | `""` |  |
| objecten.persistence.existingClaim | string | `"objecten"` |  |
| objecten.persistence.mediaMountSubpath | string | `"objecten/media"` |  |
| objecten.persistence.size | string | `"10Gi"` |  |
| objecten.persistence.storageClassName | string | `"podiumd-standard"` |  |
| objecten.persistentVolume.storageClassName | string | `"podiumd-standard"` |  |
| objecten.persistentVolume.volumeAttributeShareName | string | `"objecten"` |  |
| objecten.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| objecten.podiumdEnvVars | list | `[{"name":"UWSGI_HOOK_MASTER_START","value":"unix_signal:15 gracefully_kill_them_all"},{"name":"REDIS_PASSWORD","valueFrom":{"secretKeyRef":{"key":"password","name":"redis-ha-auth","optional":true}}},{"name":"CACHE_DEFAULT","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.default }}"},{"name":"CACHE_AXES","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.axes }}"},{"name":"CACHE_OIDC","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.oidc }}"},{"name":"CELERY_BROKER_URL","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.brokerUrl }}"},{"name":"CELERY_RESULT_BACKEND","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.resultBackend }}"}]` | podiumd's entries of the app's env: UWSGI_HOOK_MASTER_START lets uWSGI finish requests in progress on SIGTERM (podiumd-chart-56); the redis-ha password, see openzaak.podiumdEnvVars. Own entries go in extraEnvVarsAppend. |
| objecten.resources.requests.cpu | string | `"100m"` |  |
| objecten.resources.requests.memory | string | `"256Mi"` |  |
| objecten.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| objecten.settings.allowedHosts | string | `".svc.cluster.local"` |  |
| objecten.settings.cache.axes | string | `"redis-ha-master:6379/1"` |  |
| objecten.settings.cache.default | string | `"redis-ha-master:6379/1"` |  |
| objecten.settings.cache.oidc | string | `"redis-ha-master:6379/1"` |  |
| objecten.settings.celery.brokerUrl | string | `"redis://redis-ha-master:6379/2"` |  |
| objecten.settings.celery.logLevel | string | `"warning"` | Set to debug for test/acceptance environments |
| objecten.settings.celery.resultBackend | string | `"redis://redis-ha-master:6379/2"` |  |
| objecten.settings.database.sslmode | string | `"require"` |  |
| objecten.settings.disable2fa | bool | `false` |  |
| objecten.settings.email.port | int | `587` |  |
| objecten.settings.email.useTLS | bool | `true` |  |
| objecten.settings.otel.disabled | bool | `true` |  |
| objecten.settings.siteDomain | string | `"objecten.example.nl"` |  |
| objecten.tags.redis | bool | `false` |  |
| objecten.worker.livenessProbe.enabled | bool | `true` |  |
| objecten.worker.maxWorkerLivenessDelta | string | `"300"` |  |
| objecten.worker.replicaCount | int | `1` |  |
| objecten.worker.resources.requests.cpu | string | `"50m"` |  |
| objecten.worker.resources.requests.memory | string | `"192Mi"` |  |
| objecttypenCompatService | object | `{"enabled":true}` | Service `objecttypen` that sends the old objecttypen Service name to the objecten web pods (Objecten 4 serves the Objecttypen API). Keeps gateway ExternalNames to objecttypen.<namespace>.svc working through the upgrade, so the old objecttypen hostname has no 502 window before the gateway is repointed. Selector and port follow objecten.nameOverride and objecten.service.port. Transitional: on by default in 4.10.x only; a later minor turns it off by default. Turn it off once every gateway and client uses objecten, on a fresh install that never had objecttypen, or when something else already provides an `objecttypen` Service in the namespace. |
| omc.enabled | bool | `false` |  |
| omc.fullnameOverride | string | `"omc"` |  |
| omc.image.digest | string | `"sha256:c5cf317953db6d3f89af50c9bd0ce8d2c30cd4e55876f657bf9e92da2b6a83ee"` |  |
| omc.image.tag | string | `"2.4.3"` |  |
| omc.settings.notify.api.baseUrl | string | `"https://api.notifynl.nl"` |  |
| omc.settings.omc.auth.jwt.audience | string | `"omc"` |  |
| omc.settings.omc.auth.jwt.issuer | string | `"omc"` |  |
| omc.settings.omc.auth.jwt.secret | string | `""` |  |
| omc.settings.omc.auth.jwt.userId | string | `"OMC (PodiumD)"` |  |
| omc.settings.omc.auth.jwt.userName | string | `"OMC (PodiumD)"` |  |
| omc.settings.omc.feature.workflow.version | int | `2` |  |
| omc.settings.zgw.auth.jwt.issuer | string | `""` |  |
| omc.settings.zgw.auth.jwt.secret | string | `""` |  |
| omc.settings.zgw.auth.jwt.userId | string | `"OMC (PodiumD)"` |  |
| omc.settings.zgw.auth.jwt.userName | string | `"OMC (PodiumD)"` |  |
| omc.settings.zgw.auth.key.openvtb | string | `"not-configured"` |  |
| omc.settings.zgw.endpoint.documenten | string | `""` | The Open Zaak Documenten API, e.g. `https://openzaak.example.nl/documenten/api/v1`. OMC downloads a bericht's bijlagen from it for the Berichtenbox (MOBB); without it OMC sends the bericht without them. The render fails while it is empty and `openVtb` is set. |
| omc.settings.zgw.endpoint.openVtb | string | `"https://openvtb.invalid"` |  |
| omc.settings.zgw.variable.objectType.decisionInfoObjectType.uuids | string | `"00000000-0000-1000-b000-000000000000"` |  |
| omc.settings.zgw.variable.objectType.ktoObjectType.uuid | string | `"00000000-0000-1000-b000-000000000000"` |  |
| omc.settings.zgw.variable.objectType.messageObjectType.uuid | string | `"00000000-0000-1000-b000-000000000000"` |  |
| omc.settings.zgw.variable.objectType.messageObjectType.version | int | `1` |  |
| omc.settings.zgw.variable.objectType.taskObjectType.uuid | string | `"00000000-0000-1000-b000-000000000000"` |  |
| openarchiefbeheer.beat.resources.requests.cpu | string | `"50m"` |  |
| openarchiefbeheer.beat.resources.requests.memory | string | `"128Mi"` |  |
| openarchiefbeheer.configuration.data | string | `""` |  |
| openarchiefbeheer.configuration.enabled | bool | `true` |  |
| openarchiefbeheer.configuration.job.backoffLimit | int | `12` |  |
| openarchiefbeheer.configuration.job.enabled | bool | `false` |  |
| openarchiefbeheer.configuration.job.resources | object | `{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources of the setup_configuration Job (one Django process). podiumd renders this Job (podiumd-chart-50), so it sets them. Peak measured on minikube 2026-11-18: 119-257 MiB. |
| openarchiefbeheer.configuration.job.restartPolicy | string | `"OnFailure"` |  |
| openarchiefbeheer.configuration.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://abc.example.nl`. |
| openarchiefbeheer.configuration.pkceEnabled | bool | `false` | Enable PKCE (S256) on the Keycloak client. |
| openarchiefbeheer.configuration.secrets.keycloak_client_secret | string | `""` |  |
| openarchiefbeheer.enabled | bool | `false` |  |
| openarchiefbeheer.extraEnvVars | string | `"{{ include \"podiumd.appExtraEnv\" . }}"` | Do not set: podiumd's template. It renders podiumdEnvVars merged with extraEnvVarsAppend. |
| openarchiefbeheer.extraEnvVarsAppend | list | `[]` | This environment's own environment variables of the app, in the subchart's extraEnvVars format. An entry with a name from podiumdEnvVars replaces podiumd's entry in place; the others follow podiumd's. Values may be templates, as in extraEnvVars. |
| openarchiefbeheer.extraVolumeMounts[0].mountPath | string | `"/app/src/openarchiefbeheer/conf/podiumd.py"` |  |
| openarchiefbeheer.extraVolumeMounts[0].name | string | `"podiumd-settings"` |  |
| openarchiefbeheer.extraVolumeMounts[0].readOnly | bool | `true` |  |
| openarchiefbeheer.extraVolumeMounts[0].subPath | string | `"podiumd.py"` |  |
| openarchiefbeheer.extraVolumes[0].configMap.name | string | `"openarchiefbeheer-podiumd-settings"` |  |
| openarchiefbeheer.extraVolumes[0].name | string | `"podiumd-settings"` |  |
| openarchiefbeheer.fullnameOverride | string | `"openarchiefbeheer"` |  |
| openarchiefbeheer.image.tag | string | `"2.2.0@sha256:890a7f77c0bd1483b96796d5dee9c71bf4c835a0868b026e20a6fc12d54c1468"` |  |
| openarchiefbeheer.nameOverride | string | `"openarchiefbeheer"` |  |
| openarchiefbeheer.nginx.existingConfigmap | string | `"openarchiefbeheer-nginx-podiumd"` | podiumd's copy of the chart's nginx config without the `csp_headers` map cycle (open-archiefbeheer-17), see templates/openarchiefbeheer-nginx-config.yaml. Set null to use the chart's own again. |
| openarchiefbeheer.nginx.image.pullPolicy | string | `"IfNotPresent"` |  |
| openarchiefbeheer.nginx.image.repository | string | `"nginx/nginx-unprivileged"` |  |
| openarchiefbeheer.nginx.image.tag | string | `"1.31.11@sha256:5eaa31d10e7c17074c2d5ab0fe71e7a232682ed896e5f909905343b9a3a1ea64"` |  |
| openarchiefbeheer.nginx.resources.requests.cpu | string | `"10m"` |  |
| openarchiefbeheer.nginx.resources.requests.memory | string | `"16Mi"` |  |
| openarchiefbeheer.pdb.create | bool | `true` |  |
| openarchiefbeheer.pdb.maxUnavailable | int | `1` |  |
| openarchiefbeheer.pdb.minAvailable | string | `""` |  |
| openarchiefbeheer.persistence.existingClaim | string | `"openarchiefbeheer"` |  |
| openarchiefbeheer.persistence.size | string | `"10Gi"` |  |
| openarchiefbeheer.persistence.storageClassName | string | `"podiumd-standard"` |  |
| openarchiefbeheer.persistentVolume.storageClassName | string | `"podiumd-standard"` |  |
| openarchiefbeheer.persistentVolume.volumeAttributeShareName | string | `"openarchiefbeheer"` |  |
| openarchiefbeheer.podiumdEnvVars | list | `[{"name":"UWSGI_HOOK_MASTER_START","value":"unix_signal:15 gracefully_kill_them_all"},{"name":"REDIS_PASSWORD","valueFrom":{"secretKeyRef":{"key":"password","name":"redis-ha-auth","optional":true}}},{"name":"CACHE_DEFAULT","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.default }}"},{"name":"CACHE_AXES","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.axes }}"},{"name":"CACHE_CHOICES","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.choices }}"},{"name":"CELERY_BROKER_URL","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.brokerUrl }}"},{"name":"CELERY_RESULT_BACKEND","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.resultBackend }}"}]` | podiumd's entries of the app's env: UWSGI_HOOK_MASTER_START lets uWSGI finish requests in progress on SIGTERM (podiumd-chart-56); the redis-ha password, see openzaak.podiumdEnvVars. Own entries go in extraEnvVarsAppend. |
| openarchiefbeheer.podiumdSettings.baseModule | string | `"openarchiefbeheer.conf.docker"` | Settings module the podiumd module imports first, e.g. an environment's own module that imports openarchiefbeheer.conf.docker. |
| openarchiefbeheer.replicaCount | int | `1` |  |
| openarchiefbeheer.resources.limits | object | `{}` |  |
| openarchiefbeheer.resources.requests.cpu | string | `"250m"` |  |
| openarchiefbeheer.resources.requests.memory | string | `"256Mi"` |  |
| openarchiefbeheer.settings.allowedHosts | string | `".svc.cluster.local"` |  |
| openarchiefbeheer.settings.cache.axes | string | `"redis-ha-master:6379/13"` |  |
| openarchiefbeheer.settings.cache.choices | string | `"redis-ha-master:6379/14"` |  |
| openarchiefbeheer.settings.cache.default | string | `"redis-ha-master:6379/13"` |  |
| openarchiefbeheer.settings.celery.brokerUrl | string | `"redis://redis-ha-master:6379/14"` |  |
| openarchiefbeheer.settings.celery.logLevel | string | `"info"` | Log level of the celery worker and beat. On warning beat logs only its startup banner and the worker a few lines a day, so they hardly show in Grafana. Set to debug for test/acceptance environments. |
| openarchiefbeheer.settings.celery.resultBackend | string | `"redis://redis-ha-master:6379/14"` |  |
| openarchiefbeheer.settings.djangoSettingsModule | string | `"openarchiefbeheer.conf.podiumd"` |  |
| openarchiefbeheer.settings.email.defaultFrom | string | `""` |  |
| openarchiefbeheer.settings.email.host | string | `"localhost"` |  |
| openarchiefbeheer.settings.email.port | int | `587` |  |
| openarchiefbeheer.settings.email.useTLS | bool | `true` |  |
| openarchiefbeheer.settings.environment | string | `""` | Name of the environment (used for displaying purposes) |
| openarchiefbeheer.settings.frontend.apiPath | string | `"/api/v1"` |  |
| openarchiefbeheer.settings.frontend.apiUrl | string | `""` |  |
| openarchiefbeheer.settings.frontend.zaakUrlTemplate | string | `""` |  |
| openarchiefbeheer.settings.frontendUrl | string | `""` |  |
| openarchiefbeheer.settings.logging.level | string | `"INFO"` | Log level of project code and of the OIDC library. Possible values: NOTSET, DEBUG, INFO, WARNING, ERROR, CRITICAL. |
| openarchiefbeheer.settings.logging.toStdout | bool | `true` | Write the application logs to stdout (true) or to a file in the container (false, subchart default). Grafana only collects container stdout/stderr, so the logs are only visible there with true. |
| openarchiefbeheer.settings.oidcRenewIdTokenExpirySeconds | int | `1800` |  |
| openarchiefbeheer.settings.postDestructionVisibilityPeriod | int | `7` | Number of days for which destruction lists will be visible after successful destruction. Defaults to 7. |
| openarchiefbeheer.settings.relatedCountDisabled | bool | `false` | If true, the inline presentation of related objects is disabled, reducing load on external registers. |
| openarchiefbeheer.settings.requestsReadTimeout | string | `"5000"` |  |
| openarchiefbeheer.settings.retry.backoffFactor | string | `""` |  |
| openarchiefbeheer.settings.retry.statusForcelist | string | `""` |  |
| openarchiefbeheer.settings.retry.total | string | `""` |  |
| openarchiefbeheer.settings.sessionCookieAge | int | `1800` |  |
| openarchiefbeheer.settings.waitingPeriod | int | `7` | Number of days to wait before destroying a list. Defaults to 7 in the application. |
| openarchiefbeheer.tags.redis | bool | `false` |  |
| openarchiefbeheer.worker.livenessProbe.enabled | bool | `true` |  |
| openarchiefbeheer.worker.resources.requests.cpu | string | `"100m"` |  |
| openarchiefbeheer.worker.resources.requests.memory | string | `"256Mi"` |  |
| openbao.configuration.bootstrapTokenSecret | string | `"openbao-bootstrap-token"` |  |
| openbao.configuration.cliLogin | bool | `false` | Allow `bao login -method=oidc` from a workstation: adds the redirect URI http://localhost:8250/oidc/callback to the Keycloak client and the OIDC role. Off by default (security review NW-13): any local process on port 8250 could catch the login. Without it, log in to the OpenBao UI and use its token. |
| openbao.configuration.enabled | bool | `true` |  |
| openbao.configuration.job.backoffLimit | int | `6` |  |
| openbao.configuration.job.image.repository | string | `"quay.io/openbao/openbao"` |  |
| openbao.configuration.job.image.tag | string | `"2.7.4@sha256:6e7c059d654591ae0bc342e9d86d7f8e8c63ecc3353d1b7ea9087da302969908"` |  |
| openbao.configuration.job.nodeSelector | object | `{}` |  |
| openbao.configuration.job.resources.limits.cpu | string | `"250m"` |  |
| openbao.configuration.job.resources.limits.memory | string | `"128Mi"` |  |
| openbao.configuration.job.resources.requests.cpu | string | `"50m"` |  |
| openbao.configuration.job.resources.requests.memory | string | `"64Mi"` |  |
| openbao.configuration.job.restartPolicy | string | `"Never"` |  |
| openbao.configuration.job.ttlSecondsAfterFinished | int | `600` |  |
| openbao.configuration.keycloak.realm | string | `"podiumd"` |  |
| openbao.configuration.keycloak.url | string | `"https://keycloak.example.nl"` |  |
| openbao.configuration.kvPath | string | `"secret"` |  |
| openbao.configuration.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://openbao.example.nl`. |
| openbao.configuration.secrets.keycloak_client_secret | string | `""` |  |
| openbao.configuration.tokenRenewal.enabled | bool | `true` | Render the openbao-token-renewal CronJob. |
| openbao.configuration.tokenRenewal.schedule | string | `"17 4 * * 1"` | Cron schedule (cluster time zone). Weekly leaves three retries within the 32-day period. |
| openbao.configuration.uploadersGroup | string | `"vault-uploaders"` |  |
| openbao.configuration.uploadersRole | string | `"uploaders"` |  |
| openbao.csi.image.repository | string | `"quay.io/openbao/openbao-csi-provider"` |  |
| openbao.csi.image.tag | string | `"2.0.3@sha256:ad30d5f6223f30f62e8df6e444b84af5b05402a70c09712415dd1d7f139c027e"` |  |
| openbao.database.host | string | `""` |  |
| openbao.database.name | string | `"openbao"` |  |
| openbao.database.password | string | `""` |  |
| openbao.database.port | int | `5432` |  |
| openbao.database.schemaJob.backoffLimit | int | `6` |  |
| openbao.database.schemaJob.image.pullPolicy | string | `"IfNotPresent"` |  |
| openbao.database.schemaJob.image.repository | string | `"library/postgres"` |  |
| openbao.database.schemaJob.image.tag | string | `"16.16-alpine@sha256:32d89e53fae4fdd5b1dfc4d5b3bab30ddc63bc11828467ac89f80e4fcb9ae585"` |  |
| openbao.database.schemaJob.nodeSelector | object | `{}` |  |
| openbao.database.schemaJob.resources.limits.cpu | string | `"250m"` |  |
| openbao.database.schemaJob.resources.limits.memory | string | `"128Mi"` |  |
| openbao.database.schemaJob.resources.requests.cpu | string | `"50m"` |  |
| openbao.database.schemaJob.resources.requests.memory | string | `"64Mi"` |  |
| openbao.database.schemaJob.ttlSecondsAfterFinished | int | `600` |  |
| openbao.database.secretName | string | `"openbao-db"` |  |
| openbao.database.sslmode | string | `"require"` |  |
| openbao.database.username | string | `"openbao-admin"` |  |
| openbao.enabled | bool | `false` |  |
| openbao.injector.enabled | bool | `false` |  |
| openbao.injector.image.repository | string | `"hashicorp/vault-k8s"` |  |
| openbao.injector.image.tag | string | `"1.7.7@sha256:ecb3a6f77a756d5e7209bd9c5ded027c71ce86691d6f308b0e5bf7b6e61b5eb0"` |  |
| openbao.seal.static.key | string | `""` | AES-256 key for the static seal: 32 raw characters, 64 hex, or base64 (44 standard / 43 unpadded URL-safe). Empty keeps the Shamir seal. Pipeline-substituted from the environment Key Vault, never committed. Setting it on an initialised Shamir vault requires a one-time `bao operator unseal -migrate` (docs §3.6). |
| openbao.seal.static.keyId | string | `"1"` | Permanent identifier of `key`; change it together with the key, never on its own. |
| openbao.seal.static.previousKey | string | `""` | Previous key during a rotation: set `key`/`keyId` to the new key and these to the old one until OpenBao has re-wrapped its root key, then clear them. |
| openbao.seal.static.previousKeyId | string | `""` | Identifier of `previousKey`; required when `previousKey` is set. |
| openbao.seal.static.secretName | string | `"openbao-seal"` | Secret the chart renders; must match `secretName` in both openbao-seal entries of openbao.server.volumes. |
| openbao.server.annotations | string | `"checksum/seal: {{ .Values.seal.static | toJson | sha256sum | quote }}\n"` | Pod annotations (string form is rendered with tpl in the subchart). checksum/seal restarts the pods when the static-seal key is set, rotated or removed: the seal config lives in a Secret, so without it the pod template would not change and the pods would keep running with the old seal. |
| openbao.server.configAnnotation | bool | `true` | Adds a config-checksum pod annotation, so a change to the server HCL (server.ha.config) restarts the pods; the static seal unseals them again. |
| openbao.server.dataStorage.enabled | bool | `false` |  |
| openbao.server.extraArgs | string | `"-config=/openbao/seal"` | Loads the static-seal config directory (see openbao.seal) as a second `-config`; keep it in any override. |
| openbao.server.extraLabels."azure.workload.identity/use" | string | `"true"` |  |
| openbao.server.extraSecretEnvironmentVars[0].envName | string | `"BAO_PG_CONNECTION_URL"` |  |
| openbao.server.extraSecretEnvironmentVars[0].secretKey | string | `"connection-url"` |  |
| openbao.server.extraSecretEnvironmentVars[0].secretName | string | `"openbao-db"` |  |
| openbao.server.ha.config | string | `"ui = true\n{{- if or (.Values.global.serverTelemetry).prometheusOperator .Values.serverTelemetry.serviceMonitor.enabled }}\n\n# Prometheus metrics on /v1/sys/metrics?format=prometheus. Only when the\n# subchart renders its ServiceMonitor: openbao.serverTelemetry.serviceMonitor.enabled\n# (see values-enable-observability.yaml) or\n# openbao.global.serverTelemetry.prometheusOperator. They are served without a token,\n# but only on the metrics-only listener on 9101 below; the API listener\n# on 8200 keeps requiring a token for them.\ntelemetry {\n  prometheus_retention_time = \"30s\"\n  disable_hostname          = true\n}\n{{- end }}\n\nlistener \"tcp\" {\n  tls_disable     = 1\n  address         = \"[::]:8200\"\n  cluster_address = \"[::]:8201\"\n  # The public openbao host must send it too, also where no edge adds it.\n  custom_response_headers {\n    \"default\" = {\n      \"X-Content-Type-Options\" = [\"nosniff\"]\n    }\n  }\n}\n{{- if or (.Values.global.serverTelemetry).prometheusOperator .Values.serverTelemetry.serviceMonitor.enabled }}\n\n# Metrics-only listener for the ServiceMonitor (Service port \"metrics\").\n# metrics_only blocks every other API path on it.\nlistener \"tcp\" {\n  tls_disable = 1\n  address     = \"[::]:9101\"\n  telemetry {\n    metrics_only                   = true\n    unauthenticated_metrics_access = true\n  }\n}\n{{- end }}\n\n# Loopback-only listener for break-glass root-token generation from the\n# recovery/unseal key. OpenBao >= 2.5.3 disables the unauthenticated\n# generate-root endpoints by default, and they must stay off on the\n# listener the Service exposes. This one is reachable only from inside\n# the pod (kubectl exec); scripts/openbao-activate.sh uses it on the\n# active pod to mint tokens on an initialised vault.\nlistener \"tcp\" {\n  tls_disable                              = 1\n  address                                  = \"127.0.0.1:8210\"\n  cluster_address                          = \"127.0.0.1:8211\"\n  disable_unauthed_generate_root_endpoints = false\n}\n\nstorage \"postgresql\" {\n  table      = \"openbao_kv_store\"\n  ha_enabled = \"true\"\n  ha_table   = \"openbao_ha_locks\"\n}\n\nservice_registration \"kubernetes\" {}\n"` |  |
| openbao.server.ha.enabled | bool | `true` |  |
| openbao.server.ha.raft.enabled | bool | `false` |  |
| openbao.server.ha.replicas | int | `3` |  |
| openbao.server.image.registry | string | `"quay.io"` |  |
| openbao.server.image.repository | string | `"openbao/openbao"` |  |
| openbao.server.image.tag | string | `"2.7.4@sha256:6e7c059d654591ae0bc342e9d86d7f8e8c63ecc3353d1b7ea9087da302969908"` |  |
| openbao.server.ingress.enabled | bool | `false` |  |
| openbao.server.livenessProbe | object | `{"enabled":true,"execCommand":["/bin/sh","-c","[ -f /openbao/seal/seal.hcl ] || exit 0; s=$(bao status -format=json 2>/dev/null); case \"$s\" in *'\"initialized\": true'*) ;; *) exit 0 ;; esac; case \"$s\" in *'\"migration\": true'*) exit 0 ;; esac; case \"$s\" in *'\"sealed\": true'*) exit 1 ;; esac; exit 0"],"failureThreshold":3,"initialDelaySeconds":60,"periodSeconds":10,"timeoutSeconds":5}` | Restarts a running node that sealed itself; only with the static seal (see the comment above). |
| openbao.server.readinessProbe.enabled | bool | `true` |  |
| openbao.server.readinessProbe.path | string | `"/v1/sys/health?standbyok=true&perfstandbyok=true&uninitcode=200&sealedcode=200"` |  |
| openbao.server.resources.limits.cpu | string | `"500m"` |  |
| openbao.server.resources.limits.memory | string | `"512Mi"` |  |
| openbao.server.resources.requests.cpu | string | `"100m"` |  |
| openbao.server.resources.requests.memory | string | `"256Mi"` |  |
| openbao.server.serviceAccount.annotations."azure.workload.identity/client-id" | string | `""` |  |
| openbao.server.serviceAccount.create | bool | `true` |  |
| openbao.server.serviceAccount.name | string | `"openbao"` |  |
| openbao.server.statefulSet.securityContext.container.allowPrivilegeEscalation | bool | `false` |  |
| openbao.server.statefulSet.securityContext.container.capabilities.drop[0] | string | `"ALL"` |  |
| openbao.server.updateStrategyType | string | `"RollingUpdate"` |  |
| openbao.server.volumeMounts | list | `[{"mountPath":"/openbao/seal","name":"openbao-seal-config","readOnly":true},{"mountPath":"/openbao/seal-key","name":"openbao-seal-key","readOnly":true}]` | Mount points of the openbao-seal volumes; `seal.hcl` in /openbao/seal, the key in /openbao/seal-key. |
| openbao.server.volumes | list | `[{"name":"openbao-seal-config","secret":{"items":[{"key":"seal.hcl","path":"seal.hcl"}],"optional":true,"secretName":"openbao-seal"}},{"name":"openbao-seal-key","secret":{"defaultMode":288,"items":[{"key":"key","path":"key"},{"key":"previous-key","path":"previous-key"}],"optional":true,"secretName":"openbao-seal"}}]` | Mounts the optional openbao-seal Secret (see openbao.seal); keep both entries in any override. |
| openbao.serverTelemetry.serviceMonitor.port | string | `"metrics"` |  |
| openbao.snapshotAgent.image.repository | string | `"ghcr.io/openbao/openbao-snapshot-agent"` |  |
| openbao.snapshotAgent.image.tag | string | `"0.4.5@sha256:ef2c80770e30bba3fcf4d7911cb829607efcea7e7c1a917210c9fa1ba55a8249"` |  |
| openbeheer.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"openbeheer"` |  |
| openbeheer.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| openbeheer.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].weight | int | `100` |  |
| openbeheer.configuration.data | string | `""` |  |
| openbeheer.configuration.enabled | bool | `true` |  |
| openbeheer.configuration.job.backoffLimit | int | `12` |  |
| openbeheer.configuration.job.enabled | bool | `false` |  |
| openbeheer.configuration.job.resources | object | `{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources of the setup_configuration Job (one Django process). podiumd renders this Job (podiumd-chart-50), so it sets them, as for the other apps. |
| openbeheer.configuration.job.restartPolicy | string | `"Never"` |  |
| openbeheer.configuration.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://openbeheer.example.nl`. |
| openbeheer.configuration.overwrite | bool | `false` |  |
| openbeheer.configuration.pkceEnabled | bool | `false` | Enable PKCE (S256) on the Keycloak client. Keep false: the app cannot send PKCE yet (mozilla-django-oidc-db has no OIDC_USE_PKCE setting, and oidc_use_pkce in configuration.data is not read), so with this on the login fails. See docs/apps/keycloak/keycloak-security-updates.md, PKCE Enforcement. |
| openbeheer.configuration.secrets.keycloak_client_secret | string | `""` |  |
| openbeheer.configuration.secrets.objecttypen_openbeheer_token | string | `""` |  |
| openbeheer.configuration.secrets.openzaak_openbeheer_secret | string | `""` |  |
| openbeheer.enabled | bool | `false` |  |
| openbeheer.extraEnvVars | string | `"{{ include \"podiumd.appExtraEnv\" . }}"` | Do not set: podiumd's template. It renders podiumdEnvVars merged with extraEnvVarsAppend. |
| openbeheer.extraEnvVarsAppend | list | `[]` | This environment's own environment variables of the app, in the subchart's extraEnvVars format. An entry with a name from podiumdEnvVars replaces podiumd's entry in place; the others follow podiumd's. Values may be templates, as in extraEnvVars. |
| openbeheer.fullnameOverride | string | `"openbeheer"` |  |
| openbeheer.image.pullPolicy | string | `"IfNotPresent"` |  |
| openbeheer.image.repository | string | `"maykinmedia/open-beheer"` |  |
| openbeheer.image.tag | string | `"0.9.1@sha256:7c1dfaff1d069afe5d45e421f813078d8112b13c3cf65b5f547e866f6aad4e31"` |  |
| openbeheer.nameOverride | string | `"openbeheer"` |  |
| openbeheer.nginx.image.pullPolicy | string | `"IfNotPresent"` |  |
| openbeheer.nginx.image.repository | string | `"nginx/nginx-unprivileged"` |  |
| openbeheer.nginx.image.tag | string | `"1.31.11@sha256:5eaa31d10e7c17074c2d5ab0fe71e7a232682ed896e5f909905343b9a3a1ea64"` |  |
| openbeheer.nginx.resources.requests.cpu | string | `"10m"` |  |
| openbeheer.nginx.resources.requests.memory | string | `"16Mi"` |  |
| openbeheer.pdb.create | bool | `true` |  |
| openbeheer.pdb.maxUnavailable | int | `1` |  |
| openbeheer.pdb.minAvailable | string | `""` |  |
| openbeheer.persistence.enabled | bool | `true` |  |
| openbeheer.persistence.existingClaim | string | `"openbeheer"` |  |
| openbeheer.persistence.mediaMountSubpath | string | `"openbeheer/media"` |  |
| openbeheer.persistence.size | string | `"1Gi"` |  |
| openbeheer.persistence.storageClassName | string | `"podiumd-standard"` |  |
| openbeheer.persistentVolume.storageClassName | string | `"podiumd-standard"` |  |
| openbeheer.persistentVolume.volumeAttributeShareName | string | `"openbeheer"` |  |
| openbeheer.podiumdEnvVars | list | `[{"name":"UWSGI_HOOK_MASTER_START","value":"unix_signal:15 gracefully_kill_them_all"},{"name":"REDIS_PASSWORD","valueFrom":{"secretKeyRef":{"key":"password","name":"redis-ha-auth","optional":true}}},{"name":"CACHE_DEFAULT","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.default }}"},{"name":"CACHE_AXES","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.axes }}"}]` | podiumd's entries of the app's env: UWSGI_HOOK_MASTER_START lets uWSGI finish requests in progress on SIGTERM (podiumd-chart-56); the redis-ha password, see openzaak.podiumdEnvVars. Own entries go in extraEnvVarsAppend. |
| openbeheer.replicaCount | int | `2` |  |
| openbeheer.resources.requests.cpu | string | `"100m"` |  |
| openbeheer.resources.requests.memory | string | `"256Mi"` |  |
| openbeheer.securityContext.capabilities.drop[0] | string | `"ALL"` |  |
| openbeheer.securityContext.readOnlyRootFilesystem | bool | `false` |  |
| openbeheer.securityContext.runAsNonRoot | bool | `true` |  |
| openbeheer.securityContext.runAsUser | int | `1000` |  |
| openbeheer.settings.allowedHosts | string | `".svc.cluster.local"` |  |
| openbeheer.settings.apiDomain | string | `""` |  |
| openbeheer.settings.apiPath | string | `"/api/v1"` |  |
| openbeheer.settings.cache.axes | string | `"redis-ha-master:6379/17"` |  |
| openbeheer.settings.cache.default | string | `"redis-ha-master:6379/17"` |  |
| openbeheer.settings.database.host | string | `""` |  |
| openbeheer.settings.database.name | string | `""` |  |
| openbeheer.settings.database.password | string | `""` |  |
| openbeheer.settings.database.port | int | `5432` |  |
| openbeheer.settings.database.sslmode | string | `"require"` |  |
| openbeheer.settings.database.username | string | `""` |  |
| openbeheer.settings.debug | bool | `false` |  |
| openbeheer.settings.djangoSettingsModule | string | `"openbeheer.conf.docker"` |  |
| openbeheer.settings.elasticapm.serviceName | string | `""` |  |
| openbeheer.settings.elasticapm.token | string | `""` |  |
| openbeheer.settings.elasticapm.url | string | `""` |  |
| openbeheer.settings.email.defaultFrom | string | `""` |  |
| openbeheer.settings.email.host | string | `"localhost"` |  |
| openbeheer.settings.email.password | string | `""` |  |
| openbeheer.settings.email.port | int | `25` |  |
| openbeheer.settings.email.useTLS | bool | `false` |  |
| openbeheer.settings.email.username | string | `""` |  |
| openbeheer.settings.environment | string | `""` |  |
| openbeheer.settings.isHttps | bool | `true` |  |
| openbeheer.settings.secretKey | string | `""` |  |
| openbeheer.settings.sentry.dsn | string | `""` |  |
| openbeheer.settings.sessionCookieAge | int | `900` |  |
| openbeheer.settings.throttling.enable | bool | `true` |  |
| openbeheer.settings.throttling.rateAnonymous | string | `"2500/hour"` |  |
| openbeheer.settings.throttling.rateUser | string | `"15000/hour"` |  |
| openbeheer.settings.useXForwardedHost | bool | `false` |  |
| openbeheer.settings.uwsgi.master | string | `"1"` |  |
| openbeheer.settings.uwsgi.maxRequests | string | `"1000"` |  |
| openbeheer.settings.uwsgi.processes | string | `"2"` |  |
| openbeheer.settings.uwsgi.threads | string | `"2"` |  |
| openbeheer.tags.redis | bool | `false` |  |
| openformulieren.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"openformulieren"` |  |
| openformulieren.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| openformulieren.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].weight | int | `100` |  |
| openformulieren.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"openformulieren-worker"` |  |
| openformulieren.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| openformulieren.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].weight | int | `100` |  |
| openformulieren.beat.resources.requests.cpu | string | `"10m"` |  |
| openformulieren.beat.resources.requests.memory | string | `"160Mi"` |  |
| openformulieren.clamavConfigJob | object | `{"activeDeadlineSeconds":1200,"backoffLimit":15,"clamavHost":"clamav","clamavPort":3310,"clamavTimeout":30,"enabled":true,"resources":{"limits":{"cpu":"200m","memory":"256Mi"},"requests":{"cpu":"50m","memory":"128Mi"}},"ttlSecondsAfterFinished":600}` | Seeds Open Forms' GlobalConfiguration singleton (enable_virus_scan, clamav_host/port/timeout) via `manage.py shell`. Open Forms has no declarative setup-configuration step for this — upstream only exposes it through the admin UI (docs/configuration/general/virus_scan.rst) — so this Job writes the same fields directly, verifying the ClamAV connection first the same way GlobalConfiguration.clean() does. On by default since 4.10.0. Rendered while ClamAV itself is deployed (clamav.enabled), or when clamavHost points at a clamd outside this chart (anything other than the default "clamav"). Set false to opt out. See templates/openformulieren-configure-clamav.yaml and docs/apps/openforms/openforms-BASICS.md. |
| openformulieren.clamavConfigJob.backoffLimit | int | `15` | Retries generously: on first deploy this Job can race both the openformulieren DB migration (image entrypoint) and ClamAV's own cold-start (up to ~5 minutes to load its signature database, see docs/apps/clamav/clamav-BASICS.md) — it fails fast and lets Kubernetes' Job backoff retry until both are ready, rather than needing a wait container or Helm hook ordering. |
| openformulieren.configuration.data | string | `""` |  |
| openformulieren.configuration.enabled | bool | `true` |  |
| openformulieren.configuration.job.backoffLimit | int | `12` |  |
| openformulieren.configuration.job.enabled | bool | `false` |  |
| openformulieren.configuration.job.resources | object | `{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources of the setup_configuration Job (one Django process). podiumd renders this Job (podiumd-chart-50), so it sets them. Peak measured on minikube 2026-11-18: 119-257 MiB. |
| openformulieren.configuration.job.restartPolicy | string | `"OnFailure"` |  |
| openformulieren.configuration.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://openformulieren.example.nl`. |
| openformulieren.configuration.pkceEnabled | bool | `false` | Enable PKCE (S256) on the Keycloak client. Keep false: the app cannot send PKCE yet (mozilla-django-oidc-db has no OIDC_USE_PKCE setting, and oidc_use_pkce in configuration.data is not read), so with this on the login fails. See docs/apps/keycloak/keycloak-security-updates.md, PKCE Enforcement. |
| openformulieren.configuration.secrets.keycloak_client_secret | string | `""` |  |
| openformulieren.customerInteractionsConfigJob | object | `{"activeDeadlineSeconds":240,"backoffLimit":6,"enabled":false,"groupIdentifier":"open-klant","groupName":"Open Klant","resources":{"limits":{"cpu":"200m","memory":"256Mi"},"requests":{"cpu":"50m","memory":"128Mi"}},"serviceIdentifier":"openklant-api","ttlSecondsAfterFinished":600}` | Creates/updates the "Customer interactions API group" that the Communication preferences prefill plugin and the Profile (customerProfile) component use to reach Open Klant, via `manage.py shell`. Open Forms has no setup-configuration step for this model (CustomerInteractionsAPIGroupConfig) — upstream only exposes it through the admin UI (docs/configuration/prefill/communication_preferences.rst). The Klanten API service itself (`api_type: kc`) IS declarative: define it under configuration.data -> zgw_consumers.services with identifier `serviceIdentifier`. Off by default: opt-in per gemeente. See templates/openformulieren-configure-customer-interactions.yaml and docs/_UPGRADE_PATHS/4.9.1-to-4.9.2-gemeente-specific.md. |
| openformulieren.customerInteractionsConfigJob.backoffLimit | int | `6` | A post-install/post-upgrade hook after openformulieren-config (which creates the service); the retries only cover a database still migrating. |
| openformulieren.customerInteractionsConfigJob.serviceIdentifier | string | `"openklant-api"` | zgw_consumers service identifier (Service.slug) of the Open Klant klantinteracties service; must have api_type `kc`. |
| openformulieren.extraEnvVars | string | `"{{ include \"podiumd.appExtraEnv\" . }}"` | Do not set: podiumd's template. It renders podiumdEnvVars merged with extraEnvVarsAppend. |
| openformulieren.extraEnvVarsAppend | list | `[]` | This environment's own environment variables of the app, in the subchart's extraEnvVars format. An entry with a name from podiumdEnvVars replaces podiumd's entry in place; the others follow podiumd's. Values may be templates, as in extraEnvVars. |
| openformulieren.flower.enabled | bool | `false` |  |
| openformulieren.fullnameOverride | string | `"openformulieren"` |  |
| openformulieren.image.tag | string | `"4.0.10@sha256:3b4985bc2e0934ae6976b269b4f673e4bf590bbafc5ada00fb836262cb100bdf"` |  |
| openformulieren.nameOverride | string | `"openformulieren"` |  |
| openformulieren.nginx.config.clientMaxBodySize | string | `"100M"` |  |
| openformulieren.nginx.image.pullPolicy | string | `"IfNotPresent"` |  |
| openformulieren.nginx.image.repository | string | `"nginx/nginx-unprivileged"` |  |
| openformulieren.nginx.image.tag | string | `"1.31.11@sha256:5eaa31d10e7c17074c2d5ab0fe71e7a232682ed896e5f909905343b9a3a1ea64"` |  |
| openformulieren.nginx.resources.requests.cpu | string | `"10m"` |  |
| openformulieren.nginx.resources.requests.memory | string | `"16Mi"` |  |
| openformulieren.nginx.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| openformulieren.pdb.create | bool | `true` |  |
| openformulieren.pdb.maxUnavailable | int | `1` |  |
| openformulieren.pdb.minAvailable | string | `""` |  |
| openformulieren.persistence.existingClaim | string | `"openformulieren"` |  |
| openformulieren.persistence.mediaMountSubpath | string | `"openformulieren/media"` |  |
| openformulieren.persistence.privateMediaMountSubpath | string | `"openformulieren/private_media"` |  |
| openformulieren.persistence.size | string | `"10Gi"` |  |
| openformulieren.persistence.storageClassName | string | `"podiumd-standard"` |  |
| openformulieren.persistentVolume.storageClassName | string | `"podiumd-standard"` |  |
| openformulieren.persistentVolume.volumeAttributeShareName | string | `"openformulieren"` |  |
| openformulieren.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| openformulieren.podiumdEnvVars | list | `[{"name":"UWSGI_HOOK_MASTER_START","value":"unix_signal:15 gracefully_kill_them_all"},{"name":"REDIS_PASSWORD","valueFrom":{"secretKeyRef":{"key":"password","name":"redis-ha-auth","optional":true}}},{"name":"CACHE_DEFAULT","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.default }}"},{"name":"CACHE_AXES","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.axes }}"},{"name":"CACHE_PORTALOCKER","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.default }}"},{"name":"CELERY_BROKER_URL","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.brokerUrl }}"},{"name":"CELERY_RESULT_BACKEND","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.resultBackend }}"}]` | podiumd's entries of the app's env: UWSGI_HOOK_MASTER_START lets uWSGI finish requests in progress on SIGTERM (podiumd-chart-56); the redis-ha password, see openzaak.podiumdEnvVars. Own entries go in extraEnvVarsAppend. |
| openformulieren.resources.requests.cpu | string | `"250m"` |  |
| openformulieren.resources.requests.memory | string | `"1792Mi"` |  |
| openformulieren.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| openformulieren.securityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| openformulieren.settings.allowedHosts | string | `".svc.cluster.local"` |  |
| openformulieren.settings.cache.axes | string | `"redis-ha-master:6379/9"` |  |
| openformulieren.settings.cache.default | string | `"redis-ha-master:6379/9"` |  |
| openformulieren.settings.celery.brokerUrl | string | `"redis://redis-ha-master:6379/10"` |  |
| openformulieren.settings.celery.logLevel | string | `"warning"` | Set to debug for test/acceptance environments |
| openformulieren.settings.celery.resultBackend | string | `"redis://redis-ha-master:6379/10"` |  |
| openformulieren.settings.cookieSamesite | string | `"Lax"` | New in 4.10.0: SameSite for the session, CSRF and language cookies (SESSION_/CSRF_/LANGUAGE_COOKIE_SAMESITE). Unset, Open Forms uses None on HTTPS so the SDK can be embedded on another site. Lax still allows embedding on the gemeente's own domain and the return from DigiD/eHerkenning via OIDC; set None per environment that embeds forms elsewhere or logs in through SAML with an HTTP-POST ACS. |
| openformulieren.settings.database.sslmode | string | `"require"` |  |
| openformulieren.settings.email.port | int | `587` |  |
| openformulieren.settings.email.useTLS | bool | `true` |  |
| openformulieren.tags.redis | bool | `false` |  |
| openformulieren.worker.livenessProbe.enabled | bool | `true` |  |
| openformulieren.worker.replicaCount | int | `1` |  |
| openformulieren.worker.resources.requests.cpu | string | `"200m"` |  |
| openformulieren.worker.resources.requests.memory | string | `"1536Mi"` |  |
| openinwoner.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"openinwoner"` |  |
| openinwoner.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| openinwoner.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].weight | int | `100` |  |
| openinwoner.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"openinwoner-worker"` |  |
| openinwoner.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| openinwoner.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].weight | int | `100` |  |
| openinwoner.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[2].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"openinwoner-low-latency-worker"` |  |
| openinwoner.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[2].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| openinwoner.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[2].weight | int | `100` |  |
| openinwoner.beat.resources.requests.cpu | string | `"50m"` |  |
| openinwoner.beat.resources.requests.memory | string | `"128Mi"` |  |
| openinwoner.celeryMonitor.resources.requests.cpu | string | `"50m"` |  |
| openinwoner.celeryMonitor.resources.requests.memory | string | `"64Mi"` |  |
| openinwoner.clamavConfigJob | object | `{"activeDeadlineSeconds":1200,"backoffLimit":15,"clamavHost":"clamav","clamavPort":3310,"clamavTimeout":30,"enabled":true,"resources":{"limits":{"cpu":"200m","memory":"256Mi"},"requests":{"cpu":"50m","memory":"128Mi"}},"ttlSecondsAfterFinished":600}` | Seeds Open Inwoner's SiteConfiguration singleton (enable_virus_scan, clamav_host/port/timeout) via `manage.py shell`, without the other SiteConfiguration fields: upstream's site_config step would overwrite all of them, the default for each one it is not given, on every run, so keep configuration.data's site_config_enable off. This Job writes them directly and pings clamd itself first (SiteConfiguration.clean() only checks clamav_host is non-empty, it doesn't test connectivity). On by default since 4.10.0. Rendered while ClamAV itself is deployed (clamav.enabled), or when clamavHost points at a clamd outside this chart (anything other than the default "clamav"). Set false to opt out. See templates/openinwoner-configure-clamav.yaml and docs/_UPGRADE_PATHS/4.8.5-to-4.9.0-gemeente-specific.md. |
| openinwoner.clamavConfigJob.backoffLimit | int | `15` | Retries generously: on first deploy this Job can race both the openinwoner DB migration (image entrypoint) and ClamAV's own cold-start (up to ~5 minutes to load its signature database, see docs/apps/clamav/clamav-BASICS.md) — it fails fast and lets Kubernetes' Job backoff retry until both are ready, rather than needing a wait container or Helm hook ordering. |
| openinwoner.configuration.data | string | `""` |  |
| openinwoner.configuration.enabled | bool | `true` |  |
| openinwoner.configuration.initContainer.enabled | bool | `false` |  |
| openinwoner.configuration.job.backoffLimit | int | `12` |  |
| openinwoner.configuration.job.enabled | bool | `false` |  |
| openinwoner.configuration.job.resources | object | `{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources of the setup_configuration Job (one Django process). podiumd renders this Job (podiumd-chart-50), so it sets them. Peak measured on minikube 2026-11-18: 119-257 MiB. |
| openinwoner.configuration.job.restartPolicy | string | `"OnFailure"` |  |
| openinwoner.configuration.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://openinwoner.example.nl`. |
| openinwoner.configuration.pkceEnabled | bool | `false` | Enable PKCE (S256) on the Keycloak client. Keep false: the app cannot send PKCE yet (mozilla-django-oidc-db has no OIDC_USE_PKCE setting, and oidc_use_pkce in configuration.data is not read), so with this on the login fails. See docs/apps/keycloak/keycloak-security-updates.md, PKCE Enforcement. |
| openinwoner.configuration.secrets.keycloak_client_secret | string | `""` |  |
| openinwoner.eck-elasticsearch.enabled | bool | `true` |  |
| openinwoner.eck-elasticsearch.http.tls.selfSignedCertificate.disabled | bool | `true` |  |
| openinwoner.eck-elasticsearch.image | string | `"docker.elastic.co/elasticsearch/elasticsearch:9.2.0@sha256:5dde04a980faf9105d6380c39469c645579684f1eab571f224989c22253c13e3"` | Elasticsearch image, pinned by digest. ECK does not append :version when spec.image is set, so it holds the full tag; keep the tag equal to version. ACR: change only the registry part. |
| openinwoner.eck-elasticsearch.version | string | `"9.2.0"` |  |
| openinwoner.eck-operator.enabled | bool | `false` |  |
| openinwoner.extraEnvVars | string | `"{{ include \"podiumd.appExtraEnv\" . }}"` | Do not set: podiumd's template. It renders podiumdEnvVars merged with extraEnvVarsAppend. |
| openinwoner.extraEnvVarsAppend | list | `[]` | This environment's own environment variables of the app, in the subchart's extraEnvVars format. An entry with a name from podiumdEnvVars replaces podiumd's entry in place; the others follow podiumd's. Values may be templates, as in extraEnvVars. |
| openinwoner.fullnameOverride | string | `"openinwoner"` |  |
| openinwoner.image.tag | string | `"2.5.2@sha256:e4e79a260a628517bd7f3654eed76e7fe76d59715a79aebfee0ad65863f34bef"` |  |
| openinwoner.kvk.apiKey | string | `""` | KvK API key. Empty when a proxy adds the key; when set, the chart stores it in the Secret `openinwoner-kvk`. With apiRoot set, the Job writes this value, also when empty. |
| openinwoner.kvk.apiRoot | string | `""` | KvK API root without version or endpoint, e.g. `http://api-proxy.podiumd.svc.cluster.local/api/` (a dotted host name or localhost: Django's URLField rejects `http://api-proxy/api/`). Empty: the chart leaves KvKConfig alone (configure it in the admin). |
| openinwoner.kvk.existingSecret | string | `""` | Existing Secret with the API key, instead of apiKey. Rename the Secret or the key to re-run the Job after rotating it. |
| openinwoner.kvk.existingSecretKey | string | `"apiKey"` | Key of the API key in existingSecret. |
| openinwoner.kvk.job.activeDeadlineSeconds | int | `1200` |  |
| openinwoner.kvk.job.backoffLimit | int | `15` | Retries until the openinwoner database migrations are done, like clamavConfigJob. |
| openinwoner.kvk.job.resources.limits.cpu | string | `"200m"` |  |
| openinwoner.kvk.job.resources.limits.memory | string | `"256Mi"` |  |
| openinwoner.kvk.job.resources.requests.cpu | string | `"50m"` |  |
| openinwoner.kvk.job.resources.requests.memory | string | `"128Mi"` |  |
| openinwoner.kvk.job.ttlSecondsAfterFinished | int | `600` |  |
| openinwoner.lowLatencyWorker | object | `{"replicaCount":1,"resources":{"requests":{"cpu":"100m","memory":"256Mi"}}}` | New in openinwoner 2.3.0 (chart 2.2.0): dedicated low-latency Celery worker for cache-seeding/warmup tasks. The chart creates this deployment by default (replicaCount 1) on upgrade; resources pinned here to match podiumd conventions. |
| openinwoner.nameOverride | string | `"openinwoner"` |  |
| openinwoner.nginx.config.basicAuth.enabled | bool | `false` |  |
| openinwoner.nginx.config.basicAuth.users | string | `""` |  |
| openinwoner.nginx.config.clientMaxBodySize | string | `"100M"` |  |
| openinwoner.nginx.config.securityHeaders.mediaContentSecurityPolicy | string | `"default-src 'none'; img-src 'self' data:; media-src 'self'; frame-ancestors 'none'; sandbox"` |  |
| openinwoner.nginx.config.securityHeaders.mediaDownloadExtensions[0] | string | `"html"` |  |
| openinwoner.nginx.config.securityHeaders.mediaDownloadExtensions[1] | string | `"htm"` |  |
| openinwoner.nginx.config.securityHeaders.mediaDownloadExtensions[2] | string | `"xhtml"` |  |
| openinwoner.nginx.config.securityHeaders.mediaDownloadExtensions[3] | string | `"xml"` |  |
| openinwoner.nginx.config.securityHeaders.mediaDownloadExtensions[4] | string | `"svg"` |  |
| openinwoner.nginx.config.securityHeaders.mediaEnabled | bool | `true` |  |
| openinwoner.nginx.config.securityHeaders.permissionsPolicy | string | `"accelerometer=(), camera=(), geolocation=(), gyroscope=(), magnetometer=(), microphone=(), payment=(), usb=()"` |  |
| openinwoner.nginx.config.securityHeaders.referrerPolicy | string | `"same-origin"` |  |
| openinwoner.nginx.config.securityHeaders.staticContentSecurityPolicy | string | `"default-src 'self'; font-src 'self' data:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none';"` |  |
| openinwoner.nginx.config.securityHeaders.staticEnabled | bool | `true` |  |
| openinwoner.nginx.config.securityHeaders.strictTransportSecurity | string | `"max-age=31536000"` |  |
| openinwoner.nginx.config.securityHeaders.xContentTypeOptions | string | `"nosniff"` |  |
| openinwoner.nginx.config.securityHeaders.xFrameOptions | string | `"DENY"` |  |
| openinwoner.nginx.image.pullPolicy | string | `"IfNotPresent"` |  |
| openinwoner.nginx.image.repository | string | `"nginx/nginx-unprivileged"` |  |
| openinwoner.nginx.image.tag | string | `"1.31.11@sha256:5eaa31d10e7c17074c2d5ab0fe71e7a232682ed896e5f909905343b9a3a1ea64"` |  |
| openinwoner.nginx.resources.requests.cpu | string | `"30m"` |  |
| openinwoner.nginx.resources.requests.memory | string | `"8Mi"` |  |
| openinwoner.nginx.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| openinwoner.pdb.create | bool | `true` |  |
| openinwoner.pdb.maxUnavailable | int | `1` |  |
| openinwoner.pdb.minAvailable | string | `""` |  |
| openinwoner.persistence.existingClaim | string | `"openinwoner"` |  |
| openinwoner.persistence.size | string | `"10Gi"` |  |
| openinwoner.persistence.storageClassName | string | `"podiumd-standard"` |  |
| openinwoner.persistentVolume.storageClassName | string | `"podiumd-standard"` |  |
| openinwoner.persistentVolume.volumeAttributeShareName | string | `"openinwoner"` |  |
| openinwoner.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| openinwoner.podiumdEnvVars | list | `[{"name":"UWSGI_HOOK_MASTER_START","value":"unix_signal:15 gracefully_kill_them_all"},{"name":"REDIS_PASSWORD","valueFrom":{"secretKeyRef":{"key":"password","name":"redis-ha-auth","optional":true}}},{"name":"CACHE_DEFAULT","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.default }}"},{"name":"CACHE_AXES","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.axes }}"},{"name":"CELERY_BROKER_URL","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.brokerUrl }}"},{"name":"CELERY_RESULT_BACKEND","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.resultBackend }}"}]` | podiumd's entries of the app's env: UWSGI_HOOK_MASTER_START lets uWSGI finish requests in progress on SIGTERM (podiumd-chart-56); the redis-ha password, see openzaak.podiumdEnvVars. Own entries go in extraEnvVarsAppend. |
| openinwoner.resources.requests.cpu | string | `"200m"` |  |
| openinwoner.resources.requests.memory | string | `"1Gi"` |  |
| openinwoner.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| openinwoner.securityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| openinwoner.settings.allowedHosts | string | `".svc.cluster.local"` |  |
| openinwoner.settings.brpVersion | string | `""` |  |
| openinwoner.settings.cache.axes | string | `"redis-ha-master:6379/11"` |  |
| openinwoner.settings.cache.default | string | `"redis-ha-master:6379/11"` |  |
| openinwoner.settings.cacheSeedingQueue | string | `""` | New in openinwoner 2.3.0: Celery queue for cache-seeding tasks. Empty defaults to the low-latency worker queue (see lowLatencyWorker below). |
| openinwoner.settings.cacheZgwZakenTimeout | string | `""` | New in openinwoner 2.3.0: per-request timeout (seconds) for cached ZGW zaken. Empty uses the application default (300s, raised from 60s upstream). |
| openinwoner.settings.celery.brokerUrl | string | `"redis://redis-ha-master:6379/12"` |  |
| openinwoner.settings.celery.logLevel | string | `"warning"` | Set to debug for test/acceptance environments |
| openinwoner.settings.celery.resultBackend | string | `"redis://redis-ha-master:6379/12"` |  |
| openinwoner.settings.cms4MigrationInitContainer | bool | `false` | New in openinwoner 2.3.0 (chart 2.2.0): runs an init container executing `manage.py cms4_migration` for the one-time Django CMS v3 → v4 migration, which every environment completed when it rolled out 4.8.0. Off since 4.9.4: from openinwoner 2.4.5 (django-cms 5.0.11) the command crashes with `FieldError: Unsupported lookup 'node__site_id'` and blocks the web pod. |
| openinwoner.settings.database.sslmode | string | `"require"` |  |
| openinwoner.settings.digidMock | string | `""` |  |
| openinwoner.settings.eherkenningMock | string | `""` |  |
| openinwoner.settings.email.port | int | `587` |  |
| openinwoner.settings.email.useTLS | bool | `true` |  |
| openinwoner.settings.oidcFrontendLogoutWithHints | bool | `true` |  |
| openinwoner.settings.otel.disabled | bool | `true` |  |
| openinwoner.settings.searchIndexInitContainer | bool | `true` |  |
| openinwoner.tags.redis | bool | `false` |  |
| openinwoner.worker.livenessProbe.enabled | bool | `true` |  |
| openinwoner.worker.livenessProbe.exec.command[0] | string | `"/bin/sh"` |  |
| openinwoner.worker.livenessProbe.exec.command[1] | string | `"-c"` |  |
| openinwoner.worker.livenessProbe.exec.command[2] | string | `"name=\"${CELERY_WORKER_NAME:-${CELERY_WORKER_QUEUE:-celery}@%n}\"\ncase \"$name\" in *@*) ;; *) name=\"celery@$name\" ;; esac\nname=$(printf '%s' \"$name\" | sed \"s/%[nh]/$(cat /proc/sys/kernel/hostname)/g\")\nexec maykin-common worker-health-check --skip-event-loop-liveness --broker=\"$CELERY_BROKER_URL\" --worker-name=\"$name\"\n"` |  |
| openinwoner.worker.livenessProbe.failureThreshold | int | `6` |  |
| openinwoner.worker.replicaCount | int | `1` |  |
| openinwoner.worker.resources.requests.cpu | string | `"200m"` |  |
| openinwoner.worker.resources.requests.memory | string | `"640Mi"` |  |
| openinwoner.zakenWebhookJob.activeDeadlineSeconds | int | `1200` |  |
| openinwoner.zakenWebhookJob.backoffLimit | int | `15` | Retries until Open Inwoner's setup configuration has created the service, like clamavConfigJob. |
| openinwoner.zakenWebhookJob.callbackUrl | string | `""` | Callback URL that Open Notificaties calls. Empty: openinwoner.configuration.oidcUrl followed by `/api/openzaak/notifications/webhook/zaken`. |
| openinwoner.zakenWebhookJob.clientId | string | `"open-notificaties-openinwoner"` | Client ID that Open Notificaties sends back with every notification. The Job generates the secret and keeps it in Open Inwoner's database only. |
| openinwoner.zakenWebhookJob.enabled | bool | `true` | Runs when Open Inwoner and Open Notificaties are both enabled. |
| openinwoner.zakenWebhookJob.resources.limits.cpu | string | `"200m"` |  |
| openinwoner.zakenWebhookJob.resources.limits.memory | string | `"256Mi"` |  |
| openinwoner.zakenWebhookJob.resources.requests.cpu | string | `"50m"` |  |
| openinwoner.zakenWebhookJob.resources.requests.memory | string | `"128Mi"` |  |
| openinwoner.zakenWebhookJob.serviceIdentifier | string | `"notificaties-api"` | Identifier (Service.slug) of Open Inwoner's existing Notificaties API service in configuration.data zgw_consumers.services (api_type `nrc`); the environments name it `notificaties-api`, with client `notificaties`. Its client needs scope `notificaties.consumeren` in Open Zaak's Autorisaties. The render fails when zgw_consumers.services exists without it. |
| openinwoner.zakenWebhookJob.ttlSecondsAfterFinished | int | `600` |  |
| openklant.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"openklant"` |  |
| openklant.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| openklant.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].weight | int | `100` |  |
| openklant.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"openklant-worker"` |  |
| openklant.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| openklant.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].weight | int | `100` |  |
| openklant.configuration.data | string | `""` |  |
| openklant.configuration.enabled | bool | `true` |  |
| openklant.configuration.initContainer.enabled | bool | `false` |  |
| openklant.configuration.job.backoffLimit | int | `12` |  |
| openklant.configuration.job.enabled | bool | `false` |  |
| openklant.configuration.job.resources | object | `{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources of the setup_configuration Job (one Django process). podiumd renders this Job (podiumd-chart-50), so it sets them. Peak measured on minikube 2026-11-18: 119-257 MiB. |
| openklant.configuration.job.restartPolicy | string | `"OnFailure"` |  |
| openklant.configuration.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://openklant.example.nl`. |
| openklant.configuration.pkceEnabled | bool | `false` | Enable PKCE (S256) on the Keycloak client. Keep false: the app cannot send PKCE yet (mozilla-django-oidc-db has no OIDC_USE_PKCE setting, and oidc_use_pkce in configuration.data is not read), so with this on the login fails. See docs/apps/keycloak/keycloak-security-updates.md, PKCE Enforcement. |
| openklant.configuration.secrets.keycloak_client_secret | string | `""` |  |
| openklant.extraEnvVars | string | `"{{ include \"podiumd.appExtraEnv\" . }}"` | Do not set: podiumd's template. It renders podiumdEnvVars merged with extraEnvVarsAppend. |
| openklant.extraEnvVarsAppend | list | `[]` | This environment's own environment variables of the app, in the subchart's extraEnvVars format. An entry with a name from podiumdEnvVars replaces podiumd's entry in place; the others follow podiumd's. Values may be templates, as in extraEnvVars. |
| openklant.flower.enabled | bool | `false` |  |
| openklant.fullnameOverride | string | `"openklant"` |  |
| openklant.image.repository | string | `"maykinmedia/open-klant"` |  |
| openklant.image.tag | string | `"2.19.2@sha256:f85ef0b31610cbf3ef6c09cbe217f113145e11623aa9ba140abd2e4ffb7bddff"` |  |
| openklant.nameOverride | string | `"openklant"` |  |
| openklant.nginx.image.pullPolicy | string | `"IfNotPresent"` |  |
| openklant.nginx.image.repository | string | `"nginx/nginx-unprivileged"` |  |
| openklant.nginx.image.tag | string | `"1.31.11@sha256:5eaa31d10e7c17074c2d5ab0fe71e7a232682ed896e5f909905343b9a3a1ea64"` |  |
| openklant.nginx.resources.requests.cpu | string | `"10m"` |  |
| openklant.nginx.resources.requests.memory | string | `"16Mi"` |  |
| openklant.nginx.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| openklant.pdb.create | bool | `true` |  |
| openklant.pdb.maxUnavailable | int | `1` |  |
| openklant.pdb.minAvailable | string | `""` |  |
| openklant.persistence.existingClaim | string | `"openklant"` |  |
| openklant.persistence.size | string | `"10Gi"` |  |
| openklant.persistence.storageClassName | string | `"podiumd-standard"` |  |
| openklant.persistentVolume.storageClassName | string | `"podiumd-standard"` |  |
| openklant.persistentVolume.volumeAttributeShareName | string | `"openklant"` |  |
| openklant.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| openklant.podiumdEnvVars | list | `[{"name":"UWSGI_HOOK_MASTER_START","value":"unix_signal:15 gracefully_kill_them_all"},{"name":"REDIS_PASSWORD","valueFrom":{"secretKeyRef":{"key":"password","name":"redis-ha-auth","optional":true}}},{"name":"CACHE_DEFAULT","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.default }}"},{"name":"CACHE_AXES","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.axes }}"},{"name":"CELERY_BROKER_URL","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.brokerUrl }}"},{"name":"CELERY_RESULT_BACKEND","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.resultBackend }}"}]` | podiumd's entries of the app's env: UWSGI_HOOK_MASTER_START lets uWSGI finish requests in progress on SIGTERM (podiumd-chart-56); the redis-ha password, see openzaak.podiumdEnvVars. Own entries go in extraEnvVarsAppend. |
| openklant.resources.requests.cpu | string | `"100m"` |  |
| openklant.resources.requests.memory | string | `"300Mi"` |  |
| openklant.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| openklant.settings.allowedHosts | string | `".svc.cluster.local"` |  |
| openklant.settings.cache.axes | string | `"redis-ha-master:6379/7"` |  |
| openklant.settings.cache.default | string | `"redis-ha-master:6379/7"` |  |
| openklant.settings.celery.brokerUrl | string | `"redis://redis-ha-master:6379/8"` |  |
| openklant.settings.celery.logLevel | string | `"warning"` | Set to debug for test/acceptance environments |
| openklant.settings.celery.resultBackend | string | `"redis://redis-ha-master:6379/8"` |  |
| openklant.settings.database.sslmode | string | `"require"` |  |
| openklant.settings.disable2fa | bool | `false` |  |
| openklant.settings.email.port | int | `587` |  |
| openklant.settings.email.useTLS | bool | `true` |  |
| openklant.settings.uwsgi.maxRequests | string | `"1000"` |  |
| openklant.settings.uwsgi.processes | string | `"2"` |  |
| openklant.settings.uwsgi.threads | string | `"4"` |  |
| openklant.tags.redis | bool | `false` |  |
| openklant.worker.livenessProbe.enabled | bool | `true` |  |
| openklant.worker.replicaCount | int | `1` |  |
| openklant.worker.resources.requests.cpu | string | `"50m"` |  |
| openklant.worker.resources.requests.memory | string | `"200Mi"` |  |
| opennotificaties.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"opennotificaties"` |  |
| opennotificaties.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| opennotificaties.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].weight | int | `100` |  |
| opennotificaties.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"opennotificaties-worker"` |  |
| opennotificaties.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| opennotificaties.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].weight | int | `100` |  |
| opennotificaties.beat.resources.requests.cpu | string | `"50m"` |  |
| opennotificaties.beat.resources.requests.memory | string | `"128Mi"` |  |
| opennotificaties.configuration.data | string | `""` |  |
| opennotificaties.configuration.http_request_job.enabled | bool | `false` |  |
| opennotificaties.configuration.initContainer.enabled | bool | `false` |  |
| opennotificaties.configuration.job.backoffLimit | int | `12` |  |
| opennotificaties.configuration.job.enabled | bool | `false` |  |
| opennotificaties.configuration.job.resources | object | `{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources of the setup_configuration Job (one Django process). podiumd renders this Job (podiumd-chart-50), so it sets them. Peak measured on minikube 2026-11-18: 119-257 MiB. |
| opennotificaties.configuration.job.restartPolicy | string | `"OnFailure"` |  |
| opennotificaties.configuration.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://opennotificaties.example.nl`. |
| opennotificaties.configuration.pkceEnabled | bool | `false` | Enable PKCE (S256) on the Keycloak client. Keep false: the app cannot send PKCE yet (mozilla-django-oidc-db has no OIDC_USE_PKCE setting, and oidc_use_pkce in configuration.data is not read), so with this on the login fails. See docs/apps/keycloak/keycloak-security-updates.md, PKCE Enforcement. |
| opennotificaties.configuration.secrets.keycloak_client_secret | string | `""` |  |
| opennotificaties.enableServiceLinks | bool | `false` | Off: with service links Kubernetes injects OPENNOTIFICATIES_PORT=tcp://<service-ip>:80 into the web pod, and the image's /start.sh reads that variable as uWSGI's port, so uWSGI fails to start (podiumd-chart-53). The chart sets this on the web pod only; the worker, beat and Job pods get the variable but nothing there reads it. Turning it back on needs OPENNOTIFICATIES_PORT: "8000" in the environment's own opennotificaties.extraEnvVarsAppend. |
| opennotificaties.extraEnvVars | string | `"{{ include \"podiumd.appExtraEnv\" . }}"` | Do not set: podiumd's template. It renders podiumdEnvVars merged with extraEnvVarsAppend. |
| opennotificaties.extraEnvVarsAppend | list | `[]` | This environment's own environment variables of the app, in the subchart's extraEnvVars format. An entry with a name from podiumdEnvVars replaces podiumd's entry in place; the others follow podiumd's. Values may be templates, as in extraEnvVars. |
| opennotificaties.flower.enabled | bool | `false` |  |
| opennotificaties.fullnameOverride | string | `"opennotificaties"` |  |
| opennotificaties.image.tag | string | `"1.17.0@sha256:5200540e78eb67993760bd9ad98d6c7f174ce61f5122b3e20627a690cbf3dfe0"` |  |
| opennotificaties.nameOverride | string | `"opennotificaties"` |  |
| opennotificaties.pdb.create | bool | `true` |  |
| opennotificaties.pdb.maxUnavailable | int | `1` |  |
| opennotificaties.pdb.minAvailable | string | `""` |  |
| opennotificaties.persistence.existingClaim | string | `"opennotificaties"` |  |
| opennotificaties.persistence.size | string | `"10Gi"` |  |
| opennotificaties.persistence.storageClassName | string | `"podiumd-standard"` |  |
| opennotificaties.persistentVolume.storageClassName | string | `"podiumd-standard"` |  |
| opennotificaties.persistentVolume.volumeAttributeShareName | string | `"opennotificaties"` |  |
| opennotificaties.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| opennotificaties.podiumdEnvVars | list | `[{"name":"UWSGI_HOOK_MASTER_START","value":"unix_signal:15 gracefully_kill_them_all"},{"name":"REDIS_PASSWORD","valueFrom":{"secretKeyRef":{"key":"password","name":"redis-ha-auth","optional":true}}},{"name":"CACHE_DEFAULT","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.default }}"},{"name":"CACHE_AXES","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.axes }}"},{"name":"CELERY_BROKER_URL","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.brokerUrl }}"},{"name":"CELERY_RESULT_BACKEND","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.resultBackend }}"},{"name":"PUBLISH_BROKER_URL","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.publishBrokerUrl }}"}]` | podiumd's entries of the app's env: UWSGI_HOOK_MASTER_START lets uWSGI finish requests in progress on SIGTERM (podiumd-chart-56); the redis-ha password, see openzaak.podiumdEnvVars. Own entries go in extraEnvVarsAppend. |
| opennotificaties.resources.requests.cpu | string | `"100m"` |  |
| opennotificaties.resources.requests.memory | string | `"256Mi"` |  |
| opennotificaties.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| opennotificaties.settings.allowedHosts | string | `".svc.cluster.local"` |  |
| opennotificaties.settings.cache.axes | string | `"redis-ha-master:6379/3"` |  |
| opennotificaties.settings.cache.default | string | `"redis-ha-master:6379/3"` |  |
| opennotificaties.settings.celery.brokerUrl | string | `"redis://redis-ha-master:6379/6"` |  |
| opennotificaties.settings.celery.logLevel | string | `"warning"` | Set to debug for test/acceptance environments |
| opennotificaties.settings.celery.publishBrokerUrl | string | `"redis://redis-ha-master:6379/6"` |  |
| opennotificaties.settings.celery.resultBackend | string | `"redis://redis-ha-master:6379/6"` |  |
| opennotificaties.settings.database.sslmode | string | `"require"` |  |
| opennotificaties.settings.disable2fa | bool | `false` |  |
| opennotificaties.settings.email.port | int | `587` |  |
| opennotificaties.settings.email.useTLS | bool | `true` |  |
| opennotificaties.settings.maxRetries | int | `5` |  |
| opennotificaties.settings.messageBroker.celeryResultBackend | string | `"redis://redis-ha-master:6379/6"` |  |
| opennotificaties.settings.notificationSecInterval | int | `5` | Seconds between execute_notifications runs (chart default 20, minimum 5). Lowered to the minimum so notifications go out with less delay. |
| opennotificaties.settings.requestsTimeout | int | `60` |  |
| opennotificaties.settings.retryBackoff | int | `3` |  |
| opennotificaties.settings.retryBackoffMax | int | `48` |  |
| opennotificaties.tags.redis | bool | `false` |  |
| opennotificaties.worker.livenessProbe.enabled | bool | `true` |  |
| opennotificaties.worker.maxWorkerLivenessDelta | string | `"300"` |  |
| opennotificaties.worker.replicaCount | int | `1` |  |
| opennotificaties.worker.resources.requests.cpu | string | `"50m"` |  |
| opennotificaties.worker.resources.requests.memory | string | `"386Mi"` |  |
| openvtb.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"openvtb"` |  |
| openvtb.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| openvtb.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].weight | int | `100` |  |
| openvtb.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"openvtb-worker"` |  |
| openvtb.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| openvtb.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].weight | int | `100` |  |
| openvtb.celery.beat.extraEnvVars | list | `[]` | Extra environment variables of the beat, after openvtb's web env (podiumdEnvVars and extraEnvVarsAppend), e.g. EVENTS_BERICHTEN_JOB_HOUR and EVENTS_BERICHTEN_JOB_MINUTE: bericht-gepubliceerd is sent once per that many hours (default every hour, at minute 0, UTC). |
| openvtb.celery.beat.resources | object | `{"limits":{"cpu":"200m","memory":"384Mi"},"requests":{"cpu":"10m","memory":"256Mi"}}` | Resources of the Celery beat (one process; always one replica). Measured on minikube: 224 MiB. |
| openvtb.celery.enabled | bool | `true` | Run the Open VTB Celery worker and beat (only while openvtb.enabled). |
| openvtb.celery.worker.extraEnvVars | list | `[]` | Extra environment variables of the worker, after openvtb's web env (podiumdEnvVars and extraEnvVarsAppend), e.g. CELERY_WORKER_CONCURRENCY (default 1). |
| openvtb.celery.worker.livenessProbe | object | `{"exec":{"command":["/bin/sh","-c","name=\"${CELERY_WORKER_NAME:-${CELERY_WORKER_QUEUE:-celery}@%n}\"\ncase \"$name\" in *@*) ;; *) name=\"celery@$name\" ;; esac\nname=$(printf '%s' \"$name\" | sed \"s/%[nh]/$(cat /proc/sys/kernel/hostname)/g\")\nexec maykin-common worker-health-check --skip-event-loop-liveness --broker=\"$CELERY_BROKER_URL\" --worker-name=\"$name\"\n"]}}` | Liveness probe command of the worker: the one of openinwoner.worker.livenessProbe (maykin-common-1). |
| openvtb.celery.worker.replicaCount | int | `1` | Number of Celery worker pods. |
| openvtb.celery.worker.resources | object | `{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"50m","memory":"320Mi"}}` | Resources of the Celery worker (one process, concurrency 1). Measured on minikube: 295 MiB, about 15m CPU. |
| openvtb.configuration.data | string | `""` |  |
| openvtb.configuration.enabled | bool | `true` |  |
| openvtb.configuration.job.backoffLimit | int | `12` |  |
| openvtb.configuration.job.enabled | bool | `false` |  |
| openvtb.configuration.job.resources | object | `{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources of the setup-configuration Job (one Django process). |
| openvtb.configuration.job.restartPolicy | string | `"Never"` |  |
| openvtb.configuration.job.ttlSecondsAfterFinished | int | `600` |  |
| openvtb.configuration.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://openvtb.example.nl`. |
| openvtb.configuration.overwrite | bool | `false` |  |
| openvtb.configuration.pkceEnabled | bool | `false` | Enable PKCE (S256) on the Keycloak client. Keep false: the app cannot send PKCE yet (mozilla-django-oidc-db has no OIDC_USE_PKCE setting, and oidc_use_pkce in configuration.data is not read), so with this on the login fails. See docs/apps/keycloak/keycloak-security-updates.md, PKCE Enforcement. |
| openvtb.configuration.secrets.keycloak_client_secret | string | `""` |  |
| openvtb.enabled | bool | `false` |  |
| openvtb.extraEnvVars | string | `"{{ include \"podiumd.appExtraEnv\" . }}"` | Do not set: podiumd's template. It renders podiumdEnvVars merged with extraEnvVarsAppend. |
| openvtb.extraEnvVarsAppend | list | `[]` | This environment's own environment variables of the app, in the subchart's extraEnvVars format. An entry with a name from podiumdEnvVars replaces podiumd's entry in place; the others follow podiumd's. Values may be templates, as in extraEnvVars. |
| openvtb.extraVolumeMounts[0].mountPath | string | `"/tmp"` |  |
| openvtb.extraVolumeMounts[0].name | string | `"tmp"` |  |
| openvtb.extraVolumeMounts[1].mountPath | string | `"/app/tmp"` |  |
| openvtb.extraVolumeMounts[1].name | string | `"app-tmp"` |  |
| openvtb.extraVolumeMounts[2].mountPath | string | `"/app/celerybeat"` |  |
| openvtb.extraVolumeMounts[2].name | string | `"celerybeat"` |  |
| openvtb.extraVolumes[0].emptyDir.sizeLimit | string | `"256Mi"` |  |
| openvtb.extraVolumes[0].name | string | `"tmp"` |  |
| openvtb.extraVolumes[1].emptyDir.sizeLimit | string | `"64Mi"` |  |
| openvtb.extraVolumes[1].name | string | `"app-tmp"` |  |
| openvtb.extraVolumes[2].emptyDir.sizeLimit | string | `"64Mi"` |  |
| openvtb.extraVolumes[2].name | string | `"celerybeat"` |  |
| openvtb.fullnameOverride | string | `"openvtb"` |  |
| openvtb.image.pullPolicy | string | `"IfNotPresent"` |  |
| openvtb.image.repository | string | `"maykinmedia/open-vtb"` |  |
| openvtb.image.tag | string | `"0.2.0@sha256:b382b2fdeb052994d6a785864f1277bffb2490e61de2a0222ad74379dede2f01"` |  |
| openvtb.nameOverride | string | `"openvtb"` |  |
| openvtb.pdb.create | bool | `true` |  |
| openvtb.pdb.maxUnavailable | int | `1` |  |
| openvtb.pdb.minAvailable | string | `""` |  |
| openvtb.persistence.enabled | bool | `true` |  |
| openvtb.persistence.existingClaim | string | `"openvtb"` |  |
| openvtb.persistence.mediaMountSubpath | string | `"openvtb/media"` |  |
| openvtb.persistence.size | string | `"1Gi"` |  |
| openvtb.persistence.storageClassName | string | `"podiumd-standard"` |  |
| openvtb.persistentVolume.storageClassName | string | `"podiumd-standard"` |  |
| openvtb.persistentVolume.volumeAttributeShareName | string | `"openvtb"` |  |
| openvtb.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| openvtb.podiumdEnvVars[0].name | string | `"OPENVTB_PORT"` |  |
| openvtb.podiumdEnvVars[0].value | string | `"8000"` |  |
| openvtb.podiumdEnvVars[1].name | string | `"NOTIFICATIONS_SOURCE"` |  |
| openvtb.podiumdEnvVars[1].value | string | `"openvtb"` |  |
| openvtb.podiumdEnvVars[2].name | string | `"UWSGI_HOOK_MASTER_START"` |  |
| openvtb.podiumdEnvVars[2].value | string | `"unix_signal:15 gracefully_kill_them_all"` |  |
| openvtb.podiumdEnvVars[3].name | string | `"REDIS_PASSWORD"` |  |
| openvtb.podiumdEnvVars[3].valueFrom.secretKeyRef.key | string | `"password"` |  |
| openvtb.podiumdEnvVars[3].valueFrom.secretKeyRef.name | string | `"redis-ha-auth"` |  |
| openvtb.podiumdEnvVars[3].valueFrom.secretKeyRef.optional | bool | `true` |  |
| openvtb.podiumdEnvVars[4].name | string | `"CACHE_DEFAULT"` |  |
| openvtb.podiumdEnvVars[4].value | string | `"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.default }}"` |  |
| openvtb.podiumdEnvVars[5].name | string | `"CACHE_AXES"` |  |
| openvtb.podiumdEnvVars[5].value | string | `"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.axes }}"` |  |
| openvtb.podiumdEnvVars[6].name | string | `"CELERY_BROKER_URL"` |  |
| openvtb.podiumdEnvVars[6].value | string | `"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.brokerUrl }}"` |  |
| openvtb.podiumdEnvVars[7].name | string | `"CELERY_RESULT_BACKEND"` |  |
| openvtb.podiumdEnvVars[7].value | string | `"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.resultBackend }}"` |  |
| openvtb.replicaCount | int | `2` |  |
| openvtb.resources | object | `{"limits":{"cpu":"500m","memory":"768Mi"},"requests":{"cpu":"100m","memory":"256Mi"}}` | Measured on johnb00: about 260Mi per pod idle (uWSGI 2 processes x 2 threads); the limit leaves room for load. |
| openvtb.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| openvtb.securityContext.capabilities.drop[0] | string | `"ALL"` |  |
| openvtb.securityContext.readOnlyRootFilesystem | bool | `true` |  |
| openvtb.securityContext.runAsNonRoot | bool | `true` |  |
| openvtb.securityContext.runAsUser | int | `1000` |  |
| openvtb.serviceAccount.create | bool | `false` |  |
| openvtb.serviceAccount.name | string | `"openvtb"` |  |
| openvtb.settings.allowedHosts | string | `".svc.cluster.local"` |  |
| openvtb.settings.cache.axes | string | `"redis-ha-master:6379/19"` |  |
| openvtb.settings.cache.default | string | `"redis-ha-master:6379/19"` |  |
| openvtb.settings.celery.brokerUrl | string | `"redis://redis-ha-master:6379/20"` |  |
| openvtb.settings.celery.resultBackend | string | `"redis://redis-ha-master:6379/20"` |  |
| openvtb.settings.database.host | string | `""` |  |
| openvtb.settings.database.name | string | `""` |  |
| openvtb.settings.database.password | string | `""` |  |
| openvtb.settings.database.port | int | `5432` |  |
| openvtb.settings.database.sslmode | string | `"require"` |  |
| openvtb.settings.database.username | string | `""` |  |
| openvtb.settings.debug | bool | `false` |  |
| openvtb.settings.djangoSettingsModule | string | `"openvtb.conf.docker"` |  |
| openvtb.settings.elasticapm.serviceName | string | `""` |  |
| openvtb.settings.elasticapm.token | string | `""` |  |
| openvtb.settings.elasticapm.url | string | `""` |  |
| openvtb.settings.email.defaultFrom | string | `""` |  |
| openvtb.settings.email.host | string | `"localhost"` |  |
| openvtb.settings.email.password | string | `""` |  |
| openvtb.settings.email.port | int | `25` |  |
| openvtb.settings.email.useTLS | bool | `false` |  |
| openvtb.settings.email.username | string | `""` |  |
| openvtb.settings.environment | string | `""` |  |
| openvtb.settings.isHttps | bool | `true` |  |
| openvtb.settings.otel.disabled | bool | `true` |  |
| openvtb.settings.secretKey | string | `""` |  |
| openvtb.settings.sentry.dsn | string | `""` |  |
| openvtb.settings.useXForwardedHost | bool | `false` |  |
| openvtb.settings.uwsgi.maxRequests | string | `"1000"` |  |
| openvtb.settings.uwsgi.processes | string | `"2"` |  |
| openvtb.settings.uwsgi.threads | string | `"2"` |  |
| openvtb.tags.redis | bool | `false` |  |
| openzaak.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"openzaak"` |  |
| openzaak.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| openzaak.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[0].weight | int | `100` |  |
| openzaak.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.labelSelector.matchLabels."app.kubernetes.io/name" | string | `"openzaak-worker"` |  |
| openzaak.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].podAffinityTerm.topologyKey | string | `"kubernetes.io/hostname"` |  |
| openzaak.affinity.podAntiAffinity.preferredDuringSchedulingIgnoredDuringExecution[1].weight | int | `100` |  |
| openzaak.beat.resources.requests.cpu | string | `"10m"` |  |
| openzaak.beat.resources.requests.memory | string | `"160Mi"` |  |
| openzaak.configuration.data | string | `""` |  |
| openzaak.configuration.enabled | bool | `true` |  |
| openzaak.configuration.initContainer.enabled | bool | `false` |  |
| openzaak.configuration.job.backoffLimit | int | `12` |  |
| openzaak.configuration.job.enabled | bool | `false` |  |
| openzaak.configuration.job.resources | object | `{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources of the setup_configuration Job (one Django process). podiumd renders this Job (podiumd-chart-50), so it sets them. Peak measured on minikube 2026-11-18: 119-257 MiB. |
| openzaak.configuration.job.restartPolicy | string | `"Never"` |  |
| openzaak.configuration.job.ttlSecondsAfterFinished | int | `600` |  |
| openzaak.configuration.notificaties.enabled | bool | `true` |  |
| openzaak.configuration.notificatiesAuthorization.enabled | bool | `true` |  |
| openzaak.configuration.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://openzaak.example.nl`. |
| openzaak.configuration.pkceEnabled | bool | `false` | Enable PKCE (S256) on the Keycloak client. Keep false: the app cannot send PKCE yet (mozilla-django-oidc-db has no OIDC_USE_PKCE setting, and oidc_use_pkce in configuration.data is not read), so with this on the login fails. See docs/apps/keycloak/keycloak-security-updates.md, PKCE Enforcement. |
| openzaak.configuration.secrets.keycloak_client_secret | string | `""` |  |
| openzaak.create_required_catalogi_job.activeDeadlineSeconds | int | `900` |  |
| openzaak.create_required_catalogi_job.backoffLimit | int | `10` |  |
| openzaak.create_required_catalogi_job.client_id | string | `"<openzaak_client_id>"` |  |
| openzaak.create_required_catalogi_job.e2eTestZaaktype.create | bool | `true` |  |
| openzaak.create_required_catalogi_job.enabled | bool | `true` |  |
| openzaak.create_required_catalogi_job.resources.limits.cpu | string | `"200m"` |  |
| openzaak.create_required_catalogi_job.resources.limits.memory | string | `"128Mi"` |  |
| openzaak.create_required_catalogi_job.resources.requests.cpu | string | `"50m"` |  |
| openzaak.create_required_catalogi_job.resources.requests.memory | string | `"64Mi"` |  |
| openzaak.create_required_catalogi_job.secret | string | `"<openzaak_secret>"` |  |
| openzaak.enableServiceLinks | bool | `false` | Off: with service links Kubernetes injects OPENZAAK_PORT=tcp://<service-ip>:80 into the web pod, and the image's /start.sh reads that variable as uWSGI's port, so uWSGI fails to start (podiumd-chart-53). The chart sets this on the web pod only; the worker, beat and Job pods get the variable but nothing there reads it. Turning it back on needs OPENZAAK_PORT: "8000" in the environment's own openzaak.extraEnvVarsAppend. |
| openzaak.extraEnvVars | string | `"{{ include \"podiumd.appExtraEnv\" . }}"` | Do not set: podiumd's template. It renders podiumdEnvVars merged with extraEnvVarsAppend. |
| openzaak.extraEnvVarsAppend | list | `[]` | This environment's own environment variables of the app, in the subchart's extraEnvVars format. An entry with a name from podiumdEnvVars replaces podiumd's entry in place; the others follow podiumd's. Values may be templates, as in extraEnvVars. |
| openzaak.flower.enabled | bool | `false` |  |
| openzaak.fullnameOverride | string | `"openzaak"` |  |
| openzaak.image.tag | string | `"1.31.1@sha256:63448221142145b0f56eabadaa9ef9578dd4aacc7f95476bd5368f767883ada0"` |  |
| openzaak.nameOverride | string | `"openzaak"` |  |
| openzaak.nginx.config.proxyConnectTimeoutSeconds | int | `1800` | Same as ZAC's nginx proxy_timeout: ZAC uploads large documents to Open Zaak in parts (bestandsdelen) through this nginx; the chart default is 300. |
| openzaak.nginx.config.proxyReadTimeoutSeconds | int | `1800` | See proxyConnectTimeoutSeconds. |
| openzaak.nginx.image.pullPolicy | string | `"IfNotPresent"` |  |
| openzaak.nginx.image.repository | string | `"nginx/nginx-unprivileged"` |  |
| openzaak.nginx.image.tag | string | `"1.31.11@sha256:5eaa31d10e7c17074c2d5ab0fe71e7a232682ed896e5f909905343b9a3a1ea64"` |  |
| openzaak.nginx.resources.requests.cpu | string | `"10m"` |  |
| openzaak.nginx.resources.requests.memory | string | `"16Mi"` |  |
| openzaak.nginx.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| openzaak.pdb.create | bool | `true` |  |
| openzaak.pdb.maxUnavailable | int | `1` |  |
| openzaak.pdb.minAvailable | string | `""` |  |
| openzaak.persistence.existingClaim | string | `"openzaak"` |  |
| openzaak.persistence.size | string | `"10Gi"` |  |
| openzaak.persistence.storageClassName | string | `"podiumd-standard"` |  |
| openzaak.persistentVolume.storageClassName | string | `"podiumd-standard"` |  |
| openzaak.persistentVolume.volumeAttributeShareName | string | `"openzaak"` |  |
| openzaak.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| openzaak.podiumdEnvVars | list | `[{"name":"CELERY_MAX_AGE","value":"315360000"},{"name":"UWSGI_HOOK_MASTER_START","value":"unix_signal:15 gracefully_kill_them_all"},{"name":"REDIS_PASSWORD","valueFrom":{"secretKeyRef":{"key":"password","name":"redis-ha-auth","optional":true}}},{"name":"CACHE_DEFAULT","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.default }}"},{"name":"CACHE_AXES","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.axes }}"},{"name":"CELERY_BROKER_URL","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.celery.brokerUrl }}"}]` | CELERY_MAX_AGE turns off the event-loop file check of the worker's liveness probe (maykin-common-1), see the CELERY_MAX_AGE entry of this list. UWSGI_HOOK_MASTER_START lets uWSGI finish requests in progress on SIGTERM (podiumd-chart-56); every Maykin app's list has it. podiumdEnvVars holds podiumd's entries of an app's env; extraEnvVars merges them with the environment's own extraEnvVarsAppend by name, so an environment never copies podiumd's entries. |
| openzaak.replicaCount | int | `2` |  |
| openzaak.resources.requests.cpu | string | `"1"` |  |
| openzaak.resources.requests.memory | string | `"1280Mi"` |  |
| openzaak.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| openzaak.settings.allowedHosts | string | `".svc.cluster.local"` |  |
| openzaak.settings.cache.axes | string | `"redis-ha-master:6379/4"` |  |
| openzaak.settings.cache.default | string | `"redis-ha-master:6379/4"` |  |
| openzaak.settings.celery.brokerUrl | string | `"redis://redis-ha-master:6379/5"` |  |
| openzaak.settings.celery.logLevel | string | `"warning"` | Set to debug for test/acceptance environments |
| openzaak.settings.celery.resultBackend | string | `"disabled"` | No result backend until Open Zaak ships redis-py 6.4.0 or later (open-zaak-21). |
| openzaak.settings.database.sslmode | string | `"require"` |  |
| openzaak.settings.disable2fa | bool | `false` |  |
| openzaak.settings.documentApiBackend | string | `"filesystem"` | Backend for the Documenten API. Supported values: filesystem | azure_blob_storage |
| openzaak.settings.email.port | int | `587` |  |
| openzaak.settings.email.useTLS | bool | `true` |  |
| openzaak.settings.uwsgi.harakiri | string | `"120"` | Seconds after which uWSGI restarts a process with a request still running (open-zaak-21). |
| openzaak.settings.uwsgi.maxRequests | string | `"1000"` |  |
| openzaak.settings.uwsgi.processes | string | `"3"` |  |
| openzaak.settings.uwsgi.threads | string | `"4"` |  |
| openzaak.tags.redis | bool | `false` |  |
| openzaak.worker.livenessProbe.enabled | bool | `true` |  |
| openzaak.worker.replicaCount | int | `1` |  |
| openzaak.worker.resources.requests.cpu | string | `"200m"` |  |
| openzaak.worker.resources.requests.memory | string | `"1Gi"` |  |
| pabc.datasetConfigMap | object | `{"enabled":false}` | When enabled, renders files/pabc-dataset.json into a ConfigMap named pabc-dataset, for a (one-shot) seed job running the migrations image with JSON_DATASET_PATH, or for migrations.dataSetPath (see caution above). Required by seedJob below. |
| pabc.enabled | bool | `true` |  |
| pabc.fullnameOverride | string | `"pabc"` |  |
| pabc.image.repository | string | `"ghcr.io/platform-autorisatie-beheer-component/pabc-api"` |  |
| pabc.image.tag | string | `"2.1.0@sha256:7e4f906ea46ba4eace1997a074099a5a54038e38901890d486d117583861a61d"` |  |
| pabc.initContainers.waitFor.image.pullPolicy | string | `"IfNotPresent"` |  |
| pabc.initContainers.waitFor.image.repository | string | `"docker.io/reportportal/k8s-wait-for"` |  |
| pabc.initContainers.waitFor.image.tag | string | `"2.1.7@sha256:21394b3462857f17b6cbfa12bd89d70feace9c663507866fde0428cceadf3d1e"` |  |
| pabc.migrations.image.repository | string | `"ghcr.io/platform-autorisatie-beheer-component/pabc-migrations"` |  |
| pabc.migrations.image.tag | string | `"2.1.0@sha256:75640f1ee9dc6a155800a31457574b9c36eb0cd41827c45333b9f39d05c94abb"` |  |
| pabc.migrations.nodeSelector | object | `{}` |  |
| pabc.migrations.prefill | object | `{"applications":[{"name":"zaakafhandelcomponent","roles":["behandelaar","beheerder","brp_zoeken","coordinator","raadpleger","recordmanager","zaakspecifiek_geautoriseerd"]}]}` | Applications and application roles the migrations job creates when they do not exist yet (PABC 2.1.0 prefill, PREFILL_PATH). Non-destructive: an existing application is skipped as a whole, with its roles, and nothing is ever changed or removed, so it is safe on curated environments. The default is the application roles ZAC 5.13.0 checks (policies/rollen.rego); functional roles, domains and mappings are not part of prefill. Set to [] per environment to turn it off. |
| pabc.nodeSelector | object | `{}` |  |
| pabc.podSecurityContext.runAsGroup | int | `1000` |  |
| pabc.podSecurityContext.runAsNonRoot | bool | `true` |  |
| pabc.podSecurityContext.runAsUser | int | `1000` |  |
| pabc.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| pabc.postgresql.enabled | bool | `false` |  |
| pabc.resources.limits.cpu | string | `"200m"` |  |
| pabc.resources.limits.memory | string | `"768Mi"` |  |
| pabc.resources.requests.cpu | string | `"10m"` |  |
| pabc.resources.requests.memory | string | `"384Mi"` |  |
| pabc.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| pabc.seedJob | object | `{"enabled":false,"keycloak":{"enabled":true,"resources":{"limits":{"memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}},"resources":{"limits":{"memory":"512Mi"},"requests":{"cpu":"10m","memory":"128Mi"}}}` | One-shot Job that seeds the PABC database from the pabc-dataset ConfigMap. Enable together with datasetConfigMap on an environment whose PABC is still empty: without it ZAC resolves no application roles at all and every user lands on "u heeft geen toestemming om deze pagina te bekijken".  The Job name carries a checksum of the dataset and of the rendered pod template, so it runs once and stays put across upgrades; editing files/pabc-dataset.json re-seeds on purpose, and so does a change that alters the Job itself, such as a migrations image tag bump. Seeding REPLACES all PABC content. On an environment that has already been curated through the PABC UI, leave this disabled. |
| pabc.settings.apiKeys | list | `[]` | API keys that PABC accepts in X-API-KEY, as quoted strings. Required (unless pabc.existingSecret holds them): the render fails when the list is empty, holds an empty key or a key with \ or ", or lacks zac.pabcApi.apiKey. |
| pabc.settings.database.host | string | `""` |  |
| pabc.settings.database.name | string | `"pabc"` |  |
| pabc.settings.database.password | string | `""` |  |
| pabc.settings.database.username | string | `"pabc"` |  |
| pabc.settings.keycloakAdmin.clientId | string | `"pabc-keycloak-admin"` |  |
| pabc.settings.keycloakAdmin.clientSecret | string | `""` |  |
| pabc.settings.keycloakAdmin.excludedRoles | list | `["default-roles-podiumd","offline_access","uma_authorization"]` | Realm roles the PABC UI's "import functional roles from Keycloak" never imports (exact name match): the podiumd realm's technical roles. |
| pabc.settings.oidc.authority | string | `""` |  |
| pabc.settings.oidc.clientId | string | `"pabc"` |  |
| pabc.settings.oidc.clientSecret | string | `""` |  |
| pabc.settings.oidc.emailClaimType | string | `"email"` |  |
| pabc.settings.oidc.functioneelBeheerderRole | string | `"administrator"` |  |
| pabc.settings.oidc.nameClaimType | string | `"name"` |  |
| pabc.settings.oidc.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://pabc.example.nl`. |
| pabc.settings.oidc.roleClaimType | string | `"roles"` |  |
| pabc.settings.zgwZaakregister | object | `{"catalogiBaseUrl":"","catalogusDomein":"","clientId":"pabc","clientSecret":"","enabled":false}` | Import zaaktypes from Open Zaak as PABC entity types (a button in the PABC UI). PABC authenticates as its own Open Zaak application (see the commented `pabc` entry under openzaak's vng_api_common_applicaties) and needs read access to the Catalogi API. When enabled, the render fails while catalogiBaseUrl, clientId, clientSecret or catalogusDomein is empty. |
| pabc.settings.zgwZaakregister.catalogiBaseUrl | string | `""` | Full base URL of the Open Zaak Catalogi API, with trailing slash. E.g. `https://openzaak.example.nl/catalogi/api/v1/`. |
| pabc.settings.zgwZaakregister.catalogusDomein | string | `""` | `domein` of the zaaktype catalogus to import from, e.g. `ALG`. PABC imports from one catalogus only. |
| pabc.settings.zgwZaakregister.clientId | string | `"pabc"` | Client ID of PABC's application in Open Zaak. |
| pabc.settings.zgwZaakregister.clientSecret | string | `""` | Secret of PABC's application in Open Zaak; PABC signs its ZGW JWTs with it. |
| pabc.settings.zgwZaakregister.enabled | bool | `false` | Turn on the zaaktype import. The render fails while catalogiBaseUrl, clientId, clientSecret or catalogusDomein is empty. |
| persistentVolume.nodeStageSecretRefName | string | `""` |  |
| persistentVolume.nodeStageSecretRefNamespace | string | `""` |  |
| persistentVolume.volumeAttributeResourceGroup | string | `""` |  |
| persistentVolume.volumeAttributeShareName | string | `""` |  |
| redis-operator.enabled | bool | `true` |  |
| redis-operator.featureGates.GenerateConfigInInitContainer | bool | `true` |  |
| redis-operator.podSecurityContext | object | `{"seccompProfile":{"type":"RuntimeDefault"}}` | Pod-level seccomp for the operator (WH-03). |
| redis-operator.redis-ha | object | `{"auth":{"password":""},"databases":32,"enabled":true,"image":{"repository":"quay.io/opstree/redis","tag":"v8.10.1@sha256:d3ef5a7f11eb501034b6612b842c864e1946088c52c04b29a22f38b1fe37c99b"},"initContainerImage":{"pullPolicy":"IfNotPresent","repository":"library/busybox","tag":"1.38.0-glibc@sha256:e4d2621adcb9d3faccbe09f959971a16c1b34e1fdeafa8b62d37f8b139abf67b"},"initContainerResources":{"limits":{"cpu":"50m","memory":"32Mi"},"requests":{"cpu":"10m","memory":"16Mi"}},"labelMasterCronJob":{"enabled":true,"image":{"repository":"docker.io/alpine/k8s","tag":"1.38.0@sha256:458c9a0c7d1d2b41405b932f03a55d0564b303d29ef65b6e7fbfdd0c989b47a9"},"nodeSelector":{},"resources":{"limits":{"cpu":"100m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}},"schedule":"*/2 * * * *"},"masterReadinessCheck":{"enabled":true},"pdb":{"enabled":true,"maxUnavailable":1},"podSecurityContext":{"fsGroup":1000,"runAsGroup":1000,"runAsNonRoot":true,"runAsUser":1000,"seccompProfile":{"type":"RuntimeDefault"}},"preDeleteJob":{"image":{"repository":"docker.io/alpine/k8s","tag":"1.38.0@sha256:458c9a0c7d1d2b41405b932f03a55d0564b303d29ef65b6e7fbfdd0c989b47a9"},"nodeSelector":{}},"redisConfig":{"additionalRedisConfig":""},"redisExporter":{"enabled":false,"image":{"repository":"quay.io/opstree/redis-exporter","tag":"v1.89.0@sha256:00a3628bdd3bb3423a15c5daefa328c471ee609798eed1744fe578c906d20cab"},"podMonitor":{"enabled":false,"interval":"30s","scrapeTimeout":"10s"},"resources":{"limits":{"cpu":"100m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}}},"replicaCount":3,"resources":{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"100m","memory":"256Mi"}},"sentinel":{"downAfterMilliseconds":"5000","enabled":true,"failoverTimeout":"10000","image":{"repository":"quay.io/opstree/redis-sentinel","tag":"v8.10.1@sha256:99c6953e947b8e958198b6670d44800f388240a5e1939414be39a74c05953c0e"},"labeller":{"image":{"repository":"docker.io/alpine/k8s","tag":"1.38.0@sha256:458c9a0c7d1d2b41405b932f03a55d0564b303d29ef65b6e7fbfdd0c989b47a9"},"interval":2,"nodeSelector":{},"repairAfter":10,"replicaCount":2,"resources":{"limits":{"cpu":"100m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}}},"pdb":{"maxUnavailable":1},"resources":{"limits":{"cpu":"100m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}},"size":3,"topologySpreadConstraints":[{"maxSkew":1,"topologyKey":"kubernetes.io/hostname","whenUnsatisfiable":"ScheduleAnyway"}]},"serviceName":"redis-ha","storage":{"volumeClaimTemplate":{"spec":{"accessModes":["ReadWriteOnce"],"resources":{"requests":{"storage":"2Gi"}},"storageClassName":"managed-csi-premiumv2"}}},"topologySpreadConstraints":[{"maxSkew":1,"topologyKey":"kubernetes.io/hostname","whenUnsatisfiable":"ScheduleAnyway"}]}` | Shared Redis HA cluster using the RedisReplication CRD from the OT Redis Operator. When redis-operator.redis-ha.enabled is true, individual Redis subcharts per service should be disabled:   servicename:     tags:       redis: false   # disables template references to .Subcharts.redis     redis:       enabled: false # prevents subchart installation  Database allocation:   objecten           : db 1  (cache), db 2  (celery) — since the objecten/objecttypen                        merge (H.3), also covers what used to be objecttypen's traffic;                        db 0 is freed.   opennotificaties   : db 3  (cache), db 6  (celery result backend; broker nu ook Redis i.p.v. RabbitMQ vanaf chart 2.0.0)   openzaak           : db 4  (cache), db 5  (celery)   openklant          : db 7  (cache), db 8  (celery)   openformulieren    : db 9  (cache), db 10 (celery)   openinwoner        : db 11 (cache), db 12 (celery)   openarchiefbeheer  : db 13 (cache+axes), db 14 (choices + celery)   referentielijsten  : db 15 (cache), db 16 (reserved — celery not yet used)   openbeheer         : db 17 (cache), db 18 (reserved — celery not yet used)   openvtb            : db 19 (cache+axes), db 20 (celery broker/result)   <future component> : db 21 (cache), db 22 (celery)   db 23–31           : unallocated See docs/apps/redis/redis-ha-databases.md for the full allocation table and guidance. |
| redis-operator.redis-ha.auth | object | `{"password":""}` | Password of redis-ha and its sentinels, in the Secret redis-ha-auth (key `password`). Empty: generated once and kept across upgrades. Letters and digits only, at least 16: the apps put it in their Redis URLs. |
| redis-operator.redis-ha.databases | int | `32` | Number of Redis databases to configure. Applied via an initContainer because `databases` is a startup-only parameter and the OT redis-operator does not include the additionalRedisConfig ConfigMap in the main redis.conf (operator limitation in v0.24.0). |
| redis-operator.redis-ha.initContainerImage | object | `{"pullPolicy":"IfNotPresent","repository":"library/busybox","tag":"1.38.0-glibc@sha256:e4d2621adcb9d3faccbe09f959971a16c1b34e1fdeafa8b62d37f8b139abf67b"}` | Image used by the initContainer that appends `databases N` to redis.conf. Override this in environments that restrict public Docker Hub pulls (e.g. point to an ACR mirror). |
| redis-operator.redis-ha.initContainerResources | object | `{"limits":{"cpu":"50m","memory":"32Mi"},"requests":{"cpu":"10m","memory":"16Mi"}}` | Resources for the initContainer that configures redis.conf. |
| redis-operator.redis-ha.labelMasterCronJob | object | `{"enabled":true,"image":{"repository":"docker.io/alpine/k8s","tag":"1.38.0@sha256:458c9a0c7d1d2b41405b932f03a55d0564b303d29ef65b6e7fbfdd0c989b47a9"},"nodeSelector":{},"resources":{"limits":{"cpu":"100m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}},"schedule":"*/2 * * * *"}` | CronJob that reconciles the redis-role labels on the redis-ha pods from RedisReplication.status.masterNode, every 2 minutes; it changes nothing when the labels already match. Required while masterReadinessCheck is on: an old master that comes back as a replica but keeps redis-role=master is NotReady, the operator then skips it, and only this Job removes the stale label. The render fails when masterReadinessCheck is on and neither this Job nor Sentinel is on. It was first a workaround for an OT Redis Operator 0.24.0 bug (PR #1720, missing labels after a simultaneous pod restart), fixed since operator 0.25.0. Not rendered while Sentinel is on: its master, status.masterNode, is stale during a failover, and the sentinel labeller takes over. See docs/apps/redis/redis-ha.md. |
| redis-operator.redis-ha.masterReadinessCheck | object | `{"enabled":true}` | Readiness check that keeps the `redis-ha-master` Service on the real master (IN-2961). During a failover the operator sets the new `redis-role=master` label before it removes the old one, so for some seconds the Service also points at a replica, and clients that connect then write to a read-only replica (IN-2869). With this check a pod labelled master that reports `role:slave` itself is NotReady and drops out of the Service. The pod reads its own labels through a downward API volume (/etc/podinfo). A correctly labelled replica is never NotReady, so rolling updates are not blocked. A replica also closes its app connections older than 10 s: apps that connected before replication was set up (fresh install) or during a failover keep them otherwise, and every write fails with READONLY (podiumd-chart-28). Disable to fall back to the operator's PING probe. |
| redis-operator.redis-ha.pdb | object | `{"enabled":true,"maxUnavailable":1}` | PodDisruptionBudget the redis-operator creates for the Redis pods: a node drain evicts one Redis pod at a time, so a replica is always left to take over as master. The operator selects the pods with `app: redis-ha` (the CR name) and `role: replication`, so the sentinel pods are not in it (they have redis-ha-sentinel). |
| redis-operator.redis-ha.podSecurityContext | object | `{"fsGroup":1000,"runAsGroup":1000,"runAsNonRoot":true,"runAsUser":1000,"seccompProfile":{"type":"RuntimeDefault"}}` | Pod security context for Redis pods. fsGroup must match the redis container's GID (1000) so that mounted PVC data directories are writable by the redis process. runAsUser 1000 also covers the operator's init-config, the busybox init and the redis-exporter (their images default to root or 65532); they only write the /etc/redis emptyDir and /data. |
| redis-operator.redis-ha.preDeleteJob | object | `{"image":{"repository":"docker.io/alpine/k8s","tag":"1.38.0@sha256:458c9a0c7d1d2b41405b932f03a55d0564b303d29ef65b6e7fbfdd0c989b47a9"},"nodeSelector":{}}` | pre-delete hook Job (templates/redis-ha-pre-delete.yaml) that drains the RedisReplication CR before the redis-operator's Deployment is torn down. |
| redis-operator.redis-ha.redisConfig.additionalRedisConfig | string | `""` | Optional extra redis.conf directives for runtime-configurable parameters. Note: startup-only parameters (e.g. databases) will NOT take effect here due to an operator limitation; use the databases field above instead. |
| redis-operator.redis-ha.redisExporter.podMonitor | object | `{"enabled":false,"interval":"30s","scrapeTimeout":"10s"}` | PodMonitor for the redis_exporter sidecar (port 9121). Requires Prometheus Operator CRDs (monitoring.coreos.com/v1). Enable via values-enable-observability.yaml. |
| redis-operator.redis-ha.redisExporter.resources | object | `{"limits":{"cpu":"100m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}}` | Resources of the redis_exporter sidecar. |
| redis-operator.redis-ha.sentinel | object | `{"downAfterMilliseconds":"5000","enabled":true,"failoverTimeout":"10000","image":{"repository":"quay.io/opstree/redis-sentinel","tag":"v8.10.1@sha256:99c6953e947b8e958198b6670d44800f388240a5e1939414be39a74c05953c0e"},"labeller":{"image":{"repository":"docker.io/alpine/k8s","tag":"1.38.0@sha256:458c9a0c7d1d2b41405b932f03a55d0564b303d29ef65b6e7fbfdd0c989b47a9"},"interval":2,"nodeSelector":{},"repairAfter":10,"replicaCount":2,"resources":{"limits":{"cpu":"100m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}}},"pdb":{"maxUnavailable":1},"resources":{"limits":{"cpu":"100m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}},"size":3,"topologySpreadConstraints":[{"maxSkew":1,"topologyKey":"kubernetes.io/hostname","whenUnsatisfiable":"ScheduleAnyway"}]}` | Automatic failover (podiumd-chart-24): three sentinels promote a replica when the master pod or its node goes, and the labeller moves `redis-ha-master` to it. Only with more than one Redis pod; with one pod nothing of this is rendered. The operator leaves the sentinels running when this is turned off or redis-ha goes back to one pod; labelMasterCronJob deletes them. See docs/apps/redis/redis-ha.md. |
| redis-operator.redis-ha.sentinel.downAfterMilliseconds | string | `"5000"` | Time without an answer from the master before a sentinel calls it down. |
| redis-operator.redis-ha.sentinel.labeller | object | `{"image":{"repository":"docker.io/alpine/k8s","tag":"1.38.0@sha256:458c9a0c7d1d2b41405b932f03a55d0564b303d29ef65b6e7fbfdd0c989b47a9"},"interval":2,"nodeSelector":{},"repairAfter":10,"replicaCount":2,"resources":{"limits":{"cpu":"100m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}}}` | Deployment that labels the master that a majority of sentinels reports (files/redis-ha/labeller.sh). It replaces labelMasterCronJob while Sentinel is on. |
| redis-operator.redis-ha.sentinel.labeller.interval | int | `2` | Seconds between two checks. |
| redis-operator.redis-ha.sentinel.labeller.repairAfter | int | `10` | Seconds a replica may follow another address than the master before the labeller points it at the master. |
| redis-operator.redis-ha.sentinel.labeller.replicaCount | int | `2` | Two pods, spread over the nodes as a preference: the labeller must also run when the master's node fails. |
| redis-operator.redis-ha.sentinel.pdb | object | `{"maxUnavailable":1}` | PodDisruptionBudget of the sentinel pods (the operator makes none for them). |
| redis-operator.redis-ha.sentinel.size | int | `3` | Number of sentinel pods, odd and at least 3; a failover needs a majority of them (the operator sets the quorum to size/2+1, and so does the labeller). |
| redis-operator.redis-ha.sentinel.topologySpreadConstraints | list | `[{"maxSkew":1,"topologyKey":"kubernetes.io/hostname","whenUnsatisfiable":"ScheduleAnyway"}]` | Spread the sentinels over the nodes, so one node failure leaves a majority. The template adds the sentinel pods' selector to an item without its own labelSelector. |
| redis-operator.redis-ha.serviceName | string | `"redis-ha"` | Grafana/Loki `app` + `service_name` label for the redis-ha pods (IN-2060). Without an explicit value the pods inherit `app.kubernetes.io/name: podiumd` from the shared chart labels and show up in Grafana as "podiumd" instead of "redis-ha". Set to "" to omit the override. redis-operator 0.28 labels the pods app: redis-ha (the CR name) and the sentinels app: redis-ha-s whatever this is set to. |
| redis-operator.redis-ha.storage.volumeClaimTemplate.spec.resources.requests.storage | string | `"2Gi"` | Default storage per Redis replica. To increase, override in your environment values file. Note: managed-csi-premiumv2 supports online volume expansion — patch the PVC directly after resizing:   kubectl patch pvc <pvc-name> -n <namespace> -p '{"spec":{"resources":{"requests":{"storage":"8Gi"}}}}' |
| redis-operator.redis-ha.topologySpreadConstraints | list | `[{"maxSkew":1,"topologyKey":"kubernetes.io/hostname","whenUnsatisfiable":"ScheduleAnyway"}]` | Spread the Redis pods over the nodes, so one node failure or drain takes out at most one of them. ScheduleAnyway: on a cluster with fewer nodes than replicas the pods still start. The template adds the selector (app: redis-ha; the sentinel pods carry app: redis-ha-s) to an item without its own labelSelector. Set to [] to schedule freely. |
| redis-operator.redisOperator.imageName | string | `"quay.io/opstree/redis-operator"` |  |
| redis-operator.redisOperator.imageTag | string | `"v0.28.1@sha256:2edc1b2564876aa6be16ae4fe09fe450c4b6b7ff3eca09a52ee36882a735f429"` |  |
| redis-operator.redisOperator.initContainerImageTag | string | `"v0.28.1@sha256:2edc1b2564876aa6be16ae4fe09fe450c4b6b7ff3eca09a52ee36882a735f429"` | Chart default for initContainerImageTag is a plain (non-digest-pinned) "v0.28.1"; override explicitly so the init container is digest-pinned like every other image here. It runs the operator image, so it aliases imageTag (a lockstep pair). |
| redis-operator.resources.limits.cpu | string | `"500m"` |  |
| redis-operator.resources.limits.memory | string | `"256Mi"` |  |
| redis-operator.resources.requests.cpu | string | `"100m"` |  |
| redis-operator.resources.requests.memory | string | `"128Mi"` |  |
| redis-operator.securityContext | object | `{"allowPrivilegeEscalation":false,"capabilities":{"drop":["ALL"]},"runAsNonRoot":true,"runAsUser":65532}` | The operator image runs as uid 65532; enforce non-root (runAsNonRoot audit 2026-10-21). |
| referentielijsten.configuration.data | string | `""` |  |
| referentielijsten.configuration.enabled | bool | `true` |  |
| referentielijsten.configuration.initContainer.enabled | bool | `false` |  |
| referentielijsten.configuration.job.backoffLimit | int | `12` |  |
| referentielijsten.configuration.job.enabled | bool | `false` |  |
| referentielijsten.configuration.job.resources | object | `{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"50m","memory":"256Mi"}}` | Resources of the setup_configuration Job (one Django process). podiumd renders this Job (podiumd-chart-50), so it sets them. Peak measured on minikube 2026-11-18: 119-257 MiB. |
| referentielijsten.configuration.job.restartPolicy | string | `"OnFailure"` |  |
| referentielijsten.configuration.job.ttlSecondsAfterFinished | int | `600` |  |
| referentielijsten.configuration.oidcUrl | string | `""` | Public https URL of this component; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://referentielijsten.example.nl`. |
| referentielijsten.configuration.pkceEnabled | bool | `false` | Enable PKCE (S256) on the Keycloak client. Keep false: the app cannot send PKCE yet (mozilla-django-oidc-db has no OIDC_USE_PKCE setting, and oidc_use_pkce in configuration.data is not read), so with this on the login fails. See docs/apps/keycloak/keycloak-security-updates.md, PKCE Enforcement. |
| referentielijsten.configuration.secrets.keycloak_client_secret | string | `""` |  |
| referentielijsten.enabled | bool | `false` |  |
| referentielijsten.extraEnvVars | string | `"{{ include \"podiumd.appExtraEnv\" . }}"` | Do not set: podiumd's template. It renders podiumdEnvVars merged with extraEnvVarsAppend. |
| referentielijsten.extraEnvVarsAppend | list | `[]` | This environment's own environment variables of the app, in the subchart's extraEnvVars format. An entry with a name from podiumdEnvVars replaces podiumd's entry in place; the others follow podiumd's. Values may be templates, as in extraEnvVars. |
| referentielijsten.fullnameOverride | string | `"referentielijsten"` |  |
| referentielijsten.image.pullPolicy | string | `"IfNotPresent"` |  |
| referentielijsten.image.repository | string | `"maykinmedia/referentielijsten-api"` |  |
| referentielijsten.image.tag | string | `"0.7.5@sha256:d4d86ff802eec5272724e7f9ad7db3cb32ed667bd268e9b92c07630d8a3325f1"` |  |
| referentielijsten.pdb.create | bool | `true` |  |
| referentielijsten.pdb.maxUnavailable | int | `1` |  |
| referentielijsten.pdb.minAvailable | string | `""` |  |
| referentielijsten.persistence.enabled | bool | `true` |  |
| referentielijsten.persistence.existingClaim | string | `"referentielijsten"` |  |
| referentielijsten.persistence.size | string | `"10Gi"` |  |
| referentielijsten.persistence.storageClassName | string | `"podiumd-standard"` |  |
| referentielijsten.persistentVolume.storageClassName | string | `"podiumd-standard"` |  |
| referentielijsten.persistentVolume.volumeAttributeShareName | string | `"referentielijsten"` |  |
| referentielijsten.podiumdEnvVars | list | `[{"name":"UWSGI_HOOK_MASTER_START","value":"unix_signal:15 gracefully_kill_them_all"},{"name":"REDIS_PASSWORD","valueFrom":{"secretKeyRef":{"key":"password","name":"redis-ha-auth","optional":true}}},{"name":"CACHE_DEFAULT","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.default }}"},{"name":"CACHE_AXES","value":"{{ include \"podiumd.redisHa.withPassword\" .Values.settings.cache.axes }}"}]` | podiumd's entries of the app's env: UWSGI_HOOK_MASTER_START lets uWSGI finish requests in progress on SIGTERM (podiumd-chart-56); the redis-ha password, see openzaak.podiumdEnvVars. Own entries go in extraEnvVarsAppend. |
| referentielijsten.replicaCount | int | `1` |  |
| referentielijsten.resources.requests.cpu | string | `"100m"` |  |
| referentielijsten.resources.requests.memory | string | `"320Mi"` |  |
| referentielijsten.settings.allowedHosts | string | `".svc.cluster.local"` |  |
| referentielijsten.settings.cache.axes | string | `"redis-ha-master:6379/15"` |  |
| referentielijsten.settings.cache.default | string | `"redis-ha-master:6379/15"` |  |
| referentielijsten.settings.debug | bool | `false` |  |
| referentielijsten.settings.disable2fa | bool | `false` |  |
| referentielijsten.settings.djangoSettingsModule | string | `"referentielijsten.conf.docker"` |  |
| referentielijsten.settings.email.port | int | `587` |  |
| referentielijsten.settings.email.useTLS | bool | `true` |  |
| referentielijsten.settings.environment | string | `""` |  |
| referentielijsten.settings.isHttps | bool | `true` |  |
| referentielijsten.settings.logging.outgoingRequests.resetDBSaveAfter | string | `"0"` | "0" (a string: the subchart drops a numeric 0) turns off the reset task, which needs a Celery broker that referentielijsten does not have; with 60 every log save fails with log_saving_failed (podiumd-chart-64) |
| referentielijsten.settings.secretKey | string | `""` |  |
| referentielijsten.settings.useXForwardedHost | bool | `false` |  |
| referentielijsten.settings.uwsgi.maxRequests | string | `"1000"` |  |
| referentielijsten.settings.uwsgi.processes | string | `"2"` |  |
| referentielijsten.settings.uwsgi.threads | string | `"2"` |  |
| referentielijsten.tags.redis | bool | `false` |  |
| serviceAccount.annotations | object | `{}` |  |
| serviceAccount.automount | bool | `false` |  |
| serviceAccount.create | bool | `true` |  |
| serviceAccount.name | string | `""` |  |
| setupConfigurationChecks.zgwServices | object | `{"enabled":true,"image":{"pullPolicy":"IfNotPresent","repository":"library/postgres","tag":"16.16-alpine@sha256:32d89e53fae4fdd5b1dfc4d5b3bab30ddc63bc11828467ac89f80e4fcb9ae585"},"renames":[],"resources":{"limits":{"cpu":"200m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}}}` | Pre-upgrade hook per Maykin-style component: fails the upgrade when its database has a zgw_consumers Service whose api_root the values give to another identifier, which would fail the component's setup-configuration (zgw_consumers_service_api_root_key) during the deploy. |
| setupConfigurationChecks.zgwServices.renames | list | `[]` | Renames the check makes itself, before the deploy: `{component, from, to}`, with `from` the slug in the database ("" for an empty one) and `to` the values' identifier. Only when that Service holds the api_root and no Service has slug `to` yet; one transaction per component. Remove them after the deploy. |
| tags."eck-operator.enabled" | bool | `false` |  |
| tags.redis | bool | `false` |  |
| zaakbrug | object | `{"enabled":false,"frank":{"zakenApi":{"jwt":{"password":"","username":"zaakbrug"}}},"image":{"registry":"wearefrank","repository":"zaakbrug","tag":"1.27.3@sha256:267a3aa2b1233a08ad11e033fed318ba5af9835e07fc60e99717b4700aceac1e"},"oauthRoleMapping":{"IbisAdmin":"administrators","IbisDataAdmin":"dataadmin","IbisTester":"zaakbrug_admin"},"resources":{"limits":{"cpu":"2","memory":"6Gi"},"requests":{"cpu":"250m","memory":"5Gi"}},"staging":{"enabled":false}}` | --------------------------------------------------------------------------- |
| zaakbrug.frank | object | `{"zakenApi":{"jwt":{"password":"","username":"zaakbrug"}}}` | ------------------------------------------------------------------------- |
| zaakbrug.oauthRoleMapping | object | `{"IbisAdmin":"administrators","IbisDataAdmin":"dataadmin","IbisTester":"zaakbrug_admin"}` | ------------------------------------------------------------------------- |
| zac.auth.clientId | string | `"zac"` |  |
| zac.auth.enablePkce | bool | `true` | PKCE (S256) for ZAC's login. One switch for both sides: the ZAC sub-chart reads it as AUTH_ENABLE_PKCE (oidc.json `enable-pkce`, ZAC 5.4.5 and later), and keycloak-podiumd-realm-config sets `pkce.code.challenge.method: S256` on the zac client, so Keycloak requires it. Replaces zac.auth.pkceEnabled (Keycloak side only), which now fails the render. |
| zac.auth.realm | string | `"podiumd"` |  |
| zac.auth.secret | string | `"changeme"` |  |
| zac.auth.server | string | `"https://keycloak.example.nl"` |  |
| zac.bagApi.apiKey | string | `"dummy"` |  |
| zac.bagApi.url | string | `"https://bag.example.nl"` |  |
| zac.brpApi.apiKey.header | string | `"x-api-key"` |  |
| zac.brpApi.apiKey.value | string | `"dummy"` |  |
| zac.brpApi.logLevel | string | `"OFF"` |  |
| zac.brpApi.protocollering.doelbinding.header | string | `""` |  |
| zac.brpApi.protocollering.doelbinding.perZaaktype | bool | `false` |  |
| zac.brpApi.protocollering.doelbinding.raadpleegmet | string | `"BRPACT-ZacPersoonBasis"` |  |
| zac.brpApi.protocollering.doelbinding.zoekmet | string | `"BRPACT-ZoekenAlgemeen"` |  |
| zac.brpApi.protocollering.enabled | bool | `false` |  |
| zac.brpApi.protocollering.gebruiker.header | string | `""` |  |
| zac.brpApi.protocollering.originOin.header | string | `""` |  |
| zac.brpApi.protocollering.originOin.oin | string | `""` |  |
| zac.brpApi.protocollering.toepassing.header | string | `""` |  |
| zac.brpApi.protocollering.toepassing.value | string | `""` |  |
| zac.brpApi.protocollering.verwerking.extendWithZaaktype | bool | `false` | New in chart 1.0.297+: whether to extend the verwerking register with the zaaktype, i.e. "<register>@<zaaktype>" instead of "<register>" on its own. Must be true for iConnect; leave false for eServices/2Secure. |
| zac.brpApi.protocollering.verwerking.header | string | `""` |  |
| zac.brpApi.protocollering.verwerking.register | string | `""` |  |
| zac.brpApi.url | string | `"https://brp.example.nl"` |  |
| zac.catalogusDomein | string | `"ALG"` |  |
| zac.contextUrl | string | `""` | Public URL of ZAC; the Keycloak client's redirect URIs are built from it. No default: the render fails while the component is enabled and this is empty or an example.nl URL. E.g. `https://zac.example.nl`. |
| zac.db.host | string | `"postgres"` |  |
| zac.db.name | string | `"zac"` |  |
| zac.db.password | string | `"changeme"` |  |
| zac.db.user | string | `"zac"` |  |
| zac.enabled | bool | `true` |  |
| zac.fullnameOverride | string | `"zac"` |  |
| zac.gemeente.code | string | `"007"` |  |
| zac.gemeente.mail | string | `"noreply@example.nl"` |  |
| zac.gemeente.naam | string | `"Example Gemeente"` |  |
| zac.global.curlImage.pullPolicy | string | `"IfNotPresent"` |  |
| zac.global.curlImage.repository | string | `"curlimages/curl"` |  |
| zac.global.curlImage.tag | string | `"8.24.0@sha256:7e4453d5b75226300a567e6b7b865d8c0da503d1550bbf5cd57849d69c8d9d4c"` |  |
| zac.image.pullPolicy | string | `"IfNotPresent"` |  |
| zac.image.tag | string | `"5.14.0@sha256:d8f14297b7a850e287ccb9fe68b40c9aa2b9e386adc01d9230d714e437a0658f"` |  |
| zac.initContainer.enabled | bool | `true` |  |
| zac.initContainer.resources.requests.cpu | string | `"50m"` |  |
| zac.initContainer.resources.requests.memory | string | `"256Mi"` |  |
| zac.initContainer.securityContext.runAsGroup | string | `nil` |  |
| zac.initContainer.securityContext.runAsNonRoot | bool | `true` |  |
| zac.initContainer.securityContext.runAsUser | int | `100` |  |
| zac.keycloak.adminClient.id | string | `"zac-admin-client"` |  |
| zac.keycloak.adminClient.secret | string | `"changeme"` |  |
| zac.klantinteractiesApi.token | string | `"openklanttoken"` |  |
| zac.klantinteractiesApi.url | string | `"https://open-klant.example.nl"` |  |
| zac.kvkApi.apiKey | string | `"dummy"` |  |
| zac.kvkApi.url | string | `"https://kvk.example.nl"` |  |
| zac.mail.smtp.password | string | `"dummy"` |  |
| zac.mail.smtp.port | string | `"587"` |  |
| zac.mail.smtp.server | string | `"mail.example.nl"` |  |
| zac.mail.smtp.username | string | `"dummy"` |  |
| zac.nameOverride | string | `"zac"` |  |
| zac.nginx.enabled | bool | `true` |  |
| zac.nginx.image.pullPolicy | string | `"IfNotPresent"` |  |
| zac.nginx.image.repository | string | `"nginx/nginx-unprivileged"` |  |
| zac.nginx.image.tag | string | `"1.31.11@sha256:5eaa31d10e7c17074c2d5ab0fe71e7a232682ed896e5f909905343b9a3a1ea64"` |  |
| zac.nginx.resources.limits.memory | string | `"256Mi"` |  |
| zac.nginx.resources.requests.cpu | string | `"50m"` |  |
| zac.nginx.resources.requests.memory | string | `"64Mi"` |  |
| zac.nginx.securityContext.allowPrivilegeEscalation | bool | `false` |  |
| zac.notificationsSecretKey | string | `"changeme"` |  |
| zac.objectenApi.token | string | `"objectentoken"` |  |
| zac.objectenApi.url | string | `"https://objecten.example.nl"` |  |
| zac.office_converter.env.API_TIMEOUT | string | `"50s"` |  |
| zac.office_converter.image.tag | string | `"9.10.2@sha256:daede2c52129da3b9eef655fdad5de0c0a978f1119bb1c459ee88388982b1b70"` |  |
| zac.office_converter.password | string | `"dummy"` | Basic auth password for the office converter; see username. |
| zac.office_converter.resources.limits.memory | string | `"2Gi"` |  |
| zac.office_converter.resources.requests.cpu | string | `"100m"` |  |
| zac.office_converter.resources.requests.memory | string | `"512Mi"` |  |
| zac.office_converter.securityContext.runAsGroup | string | `nil` |  |
| zac.office_converter.securityContext.runAsNonRoot | bool | `true` |  |
| zac.office_converter.securityContext.runAsUser | int | `1001` |  |
| zac.office_converter.username | string | `"dummy"` | Basic auth user shared by ZAC and its office converter (Gotenberg). Override per environment: the converter Service is reachable from any pod in the cluster. |
| zac.opa.image.tag | string | `"1.23.0-static@sha256:5eda3af02ff7b2c5f12bbf893a5bdebfde3adb8d6338e7fcf1f37d90b819e88d"` |  |
| zac.opa.resources.requests.cpu | string | `"10m"` |  |
| zac.opa.resources.requests.memory | string | `"20Mi"` |  |
| zac.opa.securityContext.runAsGroup | string | `nil` |  |
| zac.opa.securityContext.runAsNonRoot | bool | `true` |  |
| zac.opa.securityContext.runAsUser | int | `1000` |  |
| zac.opa.sidecar | bool | `true` |  |
| zac.openForms.url | string | `"https://open-forms.example.nl"` |  |
| zac.opentelemetry-collector.image.repository | string | `"otel/opentelemetry-collector-contrib"` |  |
| zac.opentelemetry-collector.image.tag | string | `"0.166.0@sha256:3e18fe04181de50bdd72e23ad4a4d6214b54351e63d496f1c58127cc4541ad7f"` |  |
| zac.organizations.bron.rsin | string | `"000000000"` |  |
| zac.organizations.verantwoordelijke.rsin | string | `"000000000"` |  |
| zac.pabcApi.apiKey | string | `""` |  |
| zac.pabcApi.url | string | `""` |  |
| zac.restartAfterOpenzaakConfig | object | `{"enabled":true,"image":{"repository":"docker.io/alpine/k8s","tag":"1.38.0@sha256:458c9a0c7d1d2b41405b932f03a55d0564b303d29ef65b6e7fbfdd0c989b47a9"},"nodeSelector":{},"resources":{"limits":{"cpu":"100m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}},"timeoutSeconds":1200}` | Job (templates/zac-restart-after-openzaak-config.yaml) that restarts ZAC when its deployment failed because ZAC started before Open Zaak had its client and catalogus (podiumd-chart-30). Keep it on: /health/live does not fail on a failed deployment, so without it nothing restarts ZAC. |
| zac.restartAfterOpenzaakConfig.timeoutSeconds | int | `1200` | Seconds to wait for openzaak-config and create-required-catalogi-job; after that the Job gives up without restarting ZAC. |
| zac.securityContext.runAsGroup | string | `nil` |  |
| zac.securityContext.runAsNonRoot | bool | `true` |  |
| zac.securityContext.runAsUser | int | `1001` |  |
| zac.smartDocuments.authentication | string | `""` |  |
| zac.smartDocuments.enabled | bool | `false` |  |
| zac.smartDocuments.fixedUserName | string | `""` |  |
| zac.smartDocuments.url | string | `""` |  |
| zac.solr-operator.enabled | bool | `true` | turn functionality on/off |
| zac.solr-operator.image.tag | string | `"v0.9.1@sha256:4db34508137f185d3cad03c7cf7c2b5d6533fb590822effcde9125cff5a90aa2"` |  |
| zac.solr-operator.nodeSelector | object | `{}` |  |
| zac.solr-operator.resources.limits.cpu | string | `"500m"` |  |
| zac.solr-operator.resources.limits.memory | string | `"256Mi"` |  |
| zac.solr-operator.resources.requests.cpu | string | `"100m"` |  |
| zac.solr-operator.resources.requests.memory | string | `"128Mi"` |  |
| zac.solr-operator.securityContext | object | `{"allowPrivilegeEscalation":false,"capabilities":{"drop":["ALL"]},"runAsNonRoot":true,"seccompProfile":{"type":"RuntimeDefault"}}` | The chart has no pod-level securityContext, so seccomp goes on the container (WH-03). The image runs as 65532:65532. |
| zac.solr-operator.solr.busyBoxImage.pullPolicy | string | `"IfNotPresent"` |  |
| zac.solr-operator.solr.busyBoxImage.repository | string | `"library/busybox"` |  |
| zac.solr-operator.solr.busyBoxImage.tag | string | `"1.38.0-glibc@sha256:e4d2621adcb9d3faccbe09f959971a16c1b34e1fdeafa8b62d37f8b139abf67b"` |  |
| zac.solr-operator.solr.dataStorage.persistent.reclaimPolicy | string | `"Retain"` | Retain PVCs when the operator scales down Solr (e.g. during node rotation). The default "Delete" causes the operator to destroy PVC data on scale-down, which requires a full index resync from another replica. |
| zac.solr-operator.solr.enabled | bool | `true` | set enabled to provision solrcloud as well |
| zac.solr-operator.solr.image.tag | string | `"9.11.0-slim@sha256:ad318c4407aef2f1a860b5886026818ca86ade57f99536bb87c15564a0aa77de"` |  |
| zac.solr-operator.solr.javaMem | string | `"-Xms512m -Xmx768m"` | define memory settings for solr in the solrcloud |
| zac.solr-operator.solr.jobs | object | `{}` |  |
| zac.solr-operator.solr.resources.limits.cpu | string | `"2000m"` |  |
| zac.solr-operator.solr.resources.limits.memory | string | `"2Gi"` |  |
| zac.solr-operator.solr.resources.requests.cpu | string | `"500m"` |  |
| zac.solr-operator.solr.resources.requests.memory | string | `"512Mi"` |  |
| zac.solr-operator.watchNamespaces | string | `"podiumd"` | Namespaces to watch for solr-operator. MUST equal the namespace the chart is deployed into (Helm cannot template values.yaml with `.Release.Namespace`). Default assumes `podiumd`; override when deploying elsewhere (e.g. `--set zac.solr-operator.watchNamespaces=<namespace>` or ci/values-namespace-scope.example.yaml). Empty ("") watches ALL namespaces and needs cluster-scoped RBAC — avoided by design. See docs/misc/deploying-to-a-custom-namespace.md. |
| zac.solr-operator.zookeeper-operator | object | `{"crd":{"create":false},"hooks":{"image":{"repository":"docker.io/alpine/k8s","tag":"1.38.0@sha256:458c9a0c7d1d2b41405b932f03a55d0564b303d29ef65b6e7fbfdd0c989b47a9"},"resources":{"limits":{"cpu":"100m","memory":"64Mi"},"requests":{"cpu":"10m","memory":"32Mi"}},"securityContext":{"allowPrivilegeEscalation":false,"capabilities":{"drop":["ALL"]},"runAsGroup":65534,"runAsNonRoot":true,"runAsUser":65534,"seccompProfile":{"type":"RuntimeDefault"}}},"image":{"tag":"0.2.15@sha256:b2bc4042fdd8fea6613b04f2f602ba4aff1201e79ba35cd0e2df9f3327111b0e"},"install":false,"podSecurityContext":{"runAsNonRoot":true,"runAsUser":65532,"seccompProfile":{"type":"RuntimeDefault"}},"resources":{"limits":{"cpu":"200m","memory":"128Mi"},"requests":{"cpu":"50m","memory":"64Mi"}},"securityContext":{"allowPrivilegeEscalation":false,"capabilities":{"drop":["ALL"]}},"use":true,"watchNamespace":"podiumd","zookeeper":{"image":{"tag":"0.2.15@sha256:c498ebfb76a66f038075e2fa6148528d74d31ca1664f3257fdf82ee779eec9c8"},"resources":{"limits":{"cpu":"500m","memory":"512Mi"},"requests":{"cpu":"100m","memory":"256Mi"}},"storage":{"reclaimPolicy":"Retain"}}}` | install crds using https://github.com/pravega/zookeeper-operator/blob/master/charts/zookeeper-operator/templates/zookeeper.pravega.io_zookeeperclusters_crd.yaml |
| zac.solr-operator.zookeeper-operator.podSecurityContext | object | `{"runAsNonRoot":true,"runAsUser":65532,"seccompProfile":{"type":"RuntimeDefault"}}` | Read by podiumd's own operator Deployment (templates/zookeeper-operator.yaml); the image runs as uid 65532 (WH-03). |
| zac.solr-operator.zookeeper-operator.watchNamespace | string | `"podiumd"` | Namespaces to watch for zookeeper-operator. MUST equal the namespace the chart is deployed into (Helm cannot template values.yaml with `.Release.Namespace`). Default assumes `podiumd`; override when deploying elsewhere (e.g. `--set zac.solr-operator.zookeeper-operator.watchNamespace=<namespace>` or ci/values-namespace-scope.example.yaml). Empty ("") watches ALL namespaces and needs cluster-scoped RBAC — avoided by design. See docs/misc/deploying-to-a-custom-namespace.md. |
| zac.solr-operator.zookeeper-operator.zookeeper.storage.reclaimPolicy | string | `"Retain"` | Retain PVCs when the operator scales down ZooKeeper (e.g. during node rotation). The default "Delete" causes the operator to destroy PVC data on scale-down, which prevents the cluster from recovering quorum after a node replacement event. |
| zac.solr.password | string | `""` | Basic auth password of the external Solr; required when url is set. |
| zac.solr.url | string | `""` | URL of an external Solr, instead of the solr-operator managed one. |
| zac.solr.username | string | `""` | Basic auth user of the external Solr; required when url is set. Configure the matching user in that Solr's security.json. |
| zac.zacInternalEndpointsApiKey | string | `"dummy"` |  |
| zac.zgwApis.clientId | string | `"zac"` |  |
| zac.zgwApis.secret | string | `"changeme"` |  |
| zac.zgwApis.url | string | `"https://open-zaak.example.nl"` | Open Zaak base URL ZAC calls. Override per environment; an https example, so a copied default does not make plaintext ZGW calls (security review NW-18). |
| zac.zgwApis.urlExtern | string | `"https://open-zaak.example.nl"` |  |
| zgw-office-addin.backend.image.tag | string | `"0.12.0@sha256:886c4616c7cb88769013c8b96d72fbde8b6db6c8947e49e83cd2d2d538175bca"` |  |
| zgw-office-addin.backend.msalSecret | string | `""` |  |
| zgw-office-addin.backend.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| zgw-office-addin.backend.resources.requests.cpu | string | `"100m"` |  |
| zgw-office-addin.backend.resources.requests.memory | string | `"256Mi"` |  |
| zgw-office-addin.backend.zgwApis | object | `{"secret":"","url":"https://open-zaak.example.nl"}` | ZGW API configuration for integration with the ZGW APIs provider (OpenZaak) |
| zgw-office-addin.common.appEnv | string | `"production"` | Name of the environment (used for display purposes). Default "production" means that no indicator is appended to the DiscplayName in the manifests. |
| zgw-office-addin.common.frontendUrl | string | `"https://zgw-office-addin.example.nl"` | The frontend public URL where the manifest files and static js file are served |
| zgw-office-addin.common.msalClientId | string | `""` | MS Azure Client ID assigned to the Office Add-in application |
| zgw-office-addin.common.msalTenantId | string | `""` | MS Azure Tenant ID of the Office Add-in application |
| zgw-office-addin.common.podLabels | object | `{"app":"office-addin","service_name":"office-addin"}` | IN-2060: Grafana/Loki app + service_name labels on the office-addin pods. Without these the pods are attributed to the Helm release name ("podiumd"). Requires zgw-office-addin chart >= 0.0.89 (adds podLabels support). |
| zgw-office-addin.enabled | bool | `true` |  |
| zgw-office-addin.frontend.image.tag | string | `"0.12.0@sha256:11fa2df3546def1fcfec0704d6ed55009ea0c8dcca49a7b6e848936ed9d93584"` |  |
| zgw-office-addin.frontend.podSecurityContext.seccompProfile.type | string | `"RuntimeDefault"` |  |
| zgw-office-addin.frontend.resources.requests.cpu | string | `"50m"` |  |
| zgw-office-addin.frontend.resources.requests.memory | string | `"64Mi"` |  |
| zgw-office-addin.fullnameOverride | string | `"zgw-office-addin"` |  |
