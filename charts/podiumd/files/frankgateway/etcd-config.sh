#!/bin/sh
# Writes this etcd member's config file. A member with data keeps the plain
# peer listener on 2380 while the cluster still stores a plain peer URL (a
# cluster from before 4.11.0, until frankgateway-etcd-auth has moved it), when
# no other member answers to say so, or when the ConfigMap holds the key
# plain-peer-listener (a rollback to 4.10, see the 4.11.0 upgrade guide, F).
# Env: POD_NAME, POD_IP, NAMESPACE, REPLICAS, APISIX_PASSWORD.
set -eu
HEADLESS="frankgateway-etcd-headless.${NAMESPACE}.svc.cluster.local"
SELF="${POD_NAME}.${HEADLESS}"
PEERS="https://0.0.0.0:2381"

etcd_post() {
  url=$1
  body=$2
  shift 2
  curl -sS --max-time 3 --cacert /tls/ca.crt --cert /tls/client.crt --key /tls/client.key \
    -X POST "${url}" -d "${body}" "$@" 2>/dev/null
}

if [ -e /scripts/plain-peer-listener ]; then
  echo "plain-peer-listener is set"
  PEERS="http://0.0.0.0:2380,${PEERS}"
elif [ -d /etcd-data/member ]; then
  plain=unknown
  i=0
  while [ "${i}" -lt "${REPLICAS}" ]; do
    other="frankgateway-etcd-${i}"
    i=$((i + 1))
    [ "${other}" != "${POD_NAME}" ] || continue
    url="https://${other}.${HEADLESS}:2379"
    # Once authentication is on, the member list needs a login.
    token=$(etcd_post "${url}/v3/auth/authenticate" "{\"name\":\"apisix\",\"password\":\"${APISIX_PASSWORD}\"}" |
      sed -n 's/.*"token":"\([^"]*\)".*/\1/p') || token=""
    members=$(etcd_post "${url}/v3/cluster/member/list" '{}' ${token:+-H "Authorization: ${token}"}) || continue
    case "${members}" in
      *'"members"'*'"http://'*) plain=yes; break ;;
      *'"members"'*) plain=no; break ;;
    esac
  done
  echo "stored plain peer URL: ${plain}"
  [ "${plain}" = no ] || PEERS="http://0.0.0.0:2380,${PEERS}"
fi

cluster=""
i=0
while [ "${i}" -lt "${REPLICAS}" ]; do
  cluster="${cluster:+${cluster},}frankgateway-etcd-${i}=https://frankgateway-etcd-${i}.${HEADLESS}:2381"
  i=$((i + 1))
done

cat >/etc/etcd-config/etcd.yaml <<EOF
name: ${POD_NAME}
data-dir: /etcd-data
listen-client-urls: https://0.0.0.0:2379
# /readyz and /livez for the kubelet's probes, on the pod's own address only;
# the NetworkPolicy admits no pod to this port.
listen-metrics-urls: http://${POD_IP}:2382
advertise-client-urls: https://${SELF}:2379
listen-peer-urls: ${PEERS}
# Only read on the first start of an empty data dir; a member with data
# rejoins from what it already knows.
initial-advertise-peer-urls: https://${SELF}:2381
initial-cluster: ${cluster}
initial-cluster-state: new
initial-cluster-token: frankgateway-etcd
client-transport-security:
  cert-file: /tls/tls.crt
  key-file: /tls/tls.key
  trusted-ca-file: /tls/ca.crt
  client-cert-auth: true
peer-transport-security:
  cert-file: /tls/tls.crt
  key-file: /tls/tls.key
  trusted-ca-file: /tls/ca.crt
  client-cert-auth: true
EOF
echo "peer listeners: ${PEERS}"
