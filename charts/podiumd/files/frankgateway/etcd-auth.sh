#!/bin/sh
# Sets up etcd's users and turns its authentication on, through etcd's JSON API.
# Safe to rerun: existing users and roles are kept, passwords are set to the
# Secret's values. Env: ETCD (client URL), ROOT_PASSWORD, APISIX_PASSWORD,
# MOVE_PEER_URLS ("true" on a cluster from before 4.11.0), NAMESPACE.
set -eu
TOKEN=""

etcd_curl() {
  curl --cacert /tls/ca.crt --cert /tls/client.crt --key /tls/client.key "$@"
}

call() {
  etcd_curl -sS --max-time 10 -X POST ${TOKEN:+-H "Authorization: ${TOKEN}"} \
    -H 'Content-Type: application/json' "${ETCD}$1" -d "$2"
}

# An error other than the one named in $2 fails the Job.
check() {
  case "$1" in
    *'"error"'*) case "$1" in *"$2"*) ;; *) echo "etcd: $1" >&2; exit 1 ;; esac ;;
  esac
}

token_of() {
  sed -n 's/.*"token":"\([^"]*\)".*/\1/p'
}

i=0
until etcd_curl -sf --max-time 3 "${ETCD}/health" | grep -q '"health":"true"'; do
  i=$((i + 1))
  [ "${i}" -lt 60 ] || { echo "etcd is not healthy after 5 minutes" >&2; exit 1; }
  sleep 5
done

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
  TOKEN=$(call /v3/auth/authenticate "{\"name\":\"root\",\"password\":\"${ROOT_PASSWORD}\"}" | token_of)
  [ -n "${TOKEN}" ] || { echo "etcd: root login failed after enabling authentication" >&2; exit 1; }
fi
ROOT_TOKEN=${TOKEN}
TOKEN=""
apisix_token=$(call /v3/auth/authenticate "{\"name\":\"apisix\",\"password\":\"${APISIX_PASSWORD}\"}" | token_of)
TOKEN=${ROOT_TOKEN}
[ -n "${apisix_token}" ] || { echo "etcd: user apisix cannot log in" >&2; exit 1; }
echo "users root and apisix are set up"

[ "${MOVE_PEER_URLS}" = "true" ] || exit 0
# Peer URLs of a cluster from before 4.11.0: http://<member>:2380 -> https://<member>:2381.
members=$(call /v3/cluster/member/list '{}')
check "${members}" "_never_"
echo "${members}" | grep -o '{"ID":"[0-9]*","name":"[^"]*","peerURLs":\["http://[^"]*:2380"\]' |
  sed 's/{"ID":"\([0-9]*\)".*"peerURLs":\["http:\/\/\([^"]*\):2380"\]/\1 \2/' |
  while read -r id host; do
    check "$(call /v3/cluster/member/update "{\"ID\":\"${id}\",\"peerURLs\":[\"https://${host}:2381\"]}")" "_never_"
    echo "member ${host}: peer URL https://${host}:2381"
  done
members=$(call /v3/cluster/member/list '{}')
case "${members}" in
  *'"http://'*) echo "etcd: a member still has a plain peer URL: ${members}" >&2; exit 1 ;;
esac
SA=/var/run/secrets/kubernetes.io/serviceaccount
curl -sS --fail --max-time 10 --cacert "${SA}/ca.crt" -H "Authorization: Bearer $(cat "${SA}/token")" \
  -X PATCH -H 'Content-Type: application/merge-patch+json' \
  "https://kubernetes.default.svc/apis/apps/v1/namespaces/${NAMESPACE}/statefulsets/frankgateway-etcd" \
  -d '{"metadata":{"annotations":{"podiumd.nl/etcd-peer-urls":"https"}}}' >/dev/null
echo "every member has a TLS peer URL; the next upgrade drops the plain peer listener"
