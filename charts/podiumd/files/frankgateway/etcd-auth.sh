#!/bin/sh
# Sets up etcd's users and turns its authentication on, through etcd's JSON
# API, and moves the peer URLs of a cluster from before 4.11.0 to TLS. Safe to
# rerun: existing users and roles are kept, passwords are set to the Secret's
# values. While the members roll it waits, up to WAIT seconds per step and
# logging each wait, instead of failing.
# Env: ETCD (client URL), ROOT_PASSWORD, APISIX_PASSWORD, NAMESPACE.
set -eu
WAIT=600
TOKEN=""
R=""
SA=/var/run/secrets/kubernetes.io/serviceaccount
STS="https://kubernetes.default.svc/apis/apps/v1/namespaces/${NAMESPACE}/statefulsets/frankgateway-etcd"

etcd_curl() {
  curl --cacert /tls/ca.crt --cert /tls/client.crt --key /tls/client.key "$@"
}

kube() {
  curl -sS --fail --max-time 10 --cacert "${SA}/ca.crt" -H "Authorization: Bearer $(cat "${SA}/token")" "$@"
}

# Runs "$@" until it succeeds; $1 says what is awaited.
retry() {
  what=$1
  shift
  start=$(date +%s)
  until "$@"; do
    [ $(($(date +%s) - start)) -lt "${WAIT}" ] || { echo "gave up after ${WAIT}s: ${what}" >&2; return 1; }
    echo "waiting: ${what}" >&2
    sleep 5
  done
}

# One call; a connection error or an answer etcd gives while a member rolls
# (no leader, timeout) counts as not yet done. etcd 3.6 answers an error as
# {"code":..,"message":".."} without a "header", and success always with one.
call_once() {
  R=$(etcd_curl -sS --max-time 10 -X POST ${TOKEN:+-H "Authorization: ${TOKEN}"} \
    -H 'Content-Type: application/json' "${ETCD}$1" -d "$2" 2>&1) || { echo "${R}" >&2; return 1; }
  case "${R}" in
    *'"header"'*) return 0 ;;
    *'leader'* | *'timed out'* | *'unavailable'* | *'too many requests'*) echo "${R}" >&2; return 1 ;;
    '{'*) return 0 ;;
    *) echo "${R}" >&2; return 1 ;;
  esac
}

call() {
  retry "etcd $1" call_once "$1" "$2"
  printf '%s' "${R}"
}

# An error other than the one named in $2 fails the Job.
check() {
  case "$1" in
    *'"header"'*) ;;
    *) case "$1" in *"$2"*) ;; *) echo "etcd: $1" >&2; exit 1 ;; esac ;;
  esac
}

token_of() {
  sed -n 's/.*"token":"\([^"]*\)".*/\1/p'
}

# The first "<key>":<value> in the API server's compact JSON; spec comes
# before status, so "replicas" is spec.replicas.
field() {
  echo "$2" | grep -o "\"$1\":\"\{0,1\}[^\",}]*" | head -1 | sed 's/.*:"\{0,1\}//'
}

# The StatefulSet's last change has reached every member and all are Ready.
rolled() {
  s=$(kube "${STS}") || return 1
  [ "$(field generation "${s}")" = "$(field observedGeneration "${s}")" ] &&
    [ "$(field replicas "${s}")" = "$(field updatedReplicas "${s}")" ] &&
    [ "$(field replicas "${s}")" = "$(field readyReplicas "${s}")" ] &&
    [ "$(field currentRevision "${s}")" = "$(field updateRevision "${s}")" ]
}

# Sets TOKEN to a fresh root token. etcd keeps its simple tokens in memory
# only, so a member restart invalidates the one from before.
login_root() {
  TOKEN=""
  TOKEN=$(call /v3/auth/authenticate "{\"name\":\"root\",\"password\":\"${ROOT_PASSWORD}\"}" | token_of)
  [ -n "${TOKEN}" ] || { echo "etcd: root login failed" >&2; exit 1; }
}

# The gateways' wait-for-etcd starts APISIX only once this key exists, so a
# gateway does not connect while the members still restart. Read back, so a
# put that etcd refused fails the Job instead of leaving the gateways waiting.
DONE_KEY=$(printf '%s' /podiumd/etcd-ready | base64)
mark_done() {
  check "$(call /v3/kv/put "{\"key\":\"${DONE_KEY}\",\"value\":\"$(printf '%s' "$1" | base64)\"}")" "_never_"
  got=$(call /v3/kv/range "{\"key\":\"${DONE_KEY}\"}")
  case "${got}" in
    *'"kvs"'*) ;;
    *) echo "etcd: /podiumd/etcd-ready is missing after the put: ${got}" >&2; exit 1 ;;
  esac
}

healthy() {
  etcd_curl -sf --max-time 3 "${ETCD}/health" | grep -q '"health":"true"'
}

retry "the etcd members to roll" rolled
retry "etcd to be healthy" healthy

r=$(call /v3/auth/authenticate "{\"name\":\"root\",\"password\":\"${ROOT_PASSWORD}\"}")
case "${r}" in
  *'"token"'*) TOKEN=$(echo "${r}" | token_of); echo "authentication is on" ;;
  *'authentication is not enabled'*) echo "authentication is off; turning it on" ;;
  *) echo "etcd: root login failed: ${r}" >&2; exit 1 ;;
esac

check "$(call /v3/auth/user/add "{\"name\":\"root\",\"password\":\"${ROOT_PASSWORD}\"}")" "user name already exists"
check "$(call /v3/auth/user/grant "{\"user\":\"root\",\"role\":\"root\"}")" "_never_"
check "$(call /v3/auth/role/add '{"name":"apisix"}')" "role name already exists"
# The whole key space ("\0" to the end): etcd holds only Frank!Gateway's data.
check "$(call /v3/auth/role/grant '{"name":"apisix","perm":{"permType":"READWRITE","key":"AA==","range_end":"AA=="}}')" "_never_"
check "$(call /v3/auth/user/add "{\"name\":\"apisix\",\"password\":\"${APISIX_PASSWORD}\"}")" "user name already exists"
check "$(call /v3/auth/user/changepw "{\"name\":\"apisix\",\"password\":\"${APISIX_PASSWORD}\"}")" "_never_"
check "$(call /v3/auth/user/grant "{\"user\":\"apisix\",\"role\":\"apisix\"}")" "_never_"
if [ -z "${TOKEN}" ]; then
  check "$(call /v3/auth/enable '{}')" "_never_"
  login_root
fi
ROOT_TOKEN=${TOKEN}
TOKEN=""
apisix_token=$(call /v3/auth/authenticate "{\"name\":\"apisix\",\"password\":\"${APISIX_PASSWORD}\"}" | token_of)
TOKEN=${ROOT_TOKEN}
[ -n "${apisix_token}" ] || { echo "etcd: user apisix cannot log in" >&2; exit 1; }
echo "users root and apisix are set up"

# Peer URLs of a cluster from before 4.11.0: http://<member>:2380 -> https://<member>:2381.
members=$(call /v3/cluster/member/list '{}')
check "${members}" "_never_"
case "${members}" in
  *'"http://'*) ;;
  *) mark_done "tls"; echo "every member has a TLS peer URL"; exit 0 ;;
esac
echo "${members}" | grep -o '{"ID":"[0-9]*","name":"[^"]*","peerURLs":\["http://[^"]*:2380"\]' |
  sed 's/{"ID":"\([0-9]*\)".*"peerURLs":\["http:\/\/\([^"]*\):2380"\]/\1 \2/' |
  while read -r id host; do
    check "$(call /v3/cluster/member/update "{\"ID\":\"${id}\",\"peerURLs\":[\"https://${host}:2381\"]}")" "_never_"
    echo "member ${host}: peer URL https://${host}:2381"
  done
moved() {
  call_once /v3/cluster/member/list '{}' || return 1
  case "${R}" in *'"http://'*) return 1 ;; esac
}
retry "every member to have a TLS peer URL" moved

# A restarted member finds only TLS peer URLs stored and drops its plain
# peer listener (files/frankgateway/etcd-config.sh).
kube -X PATCH -H 'Content-Type: application/strategic-merge-patch+json' "${STS}" \
  -d "{\"spec\":{\"template\":{\"metadata\":{\"annotations\":{\"podiumd.nl/peer-urls-moved\":\"$(date -u +%Y-%m-%dT%H:%M:%SZ)\"}}}}}" >/dev/null
echo "restarting the etcd members without the plain peer listener"
retry "the etcd members to restart" rolled
retry "etcd to be healthy" healthy
login_root
mark_done "tls"
echo "every member has a TLS peer URL and only TLS peer listeners"
