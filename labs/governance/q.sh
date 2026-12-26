#!/usr/bin/env bash
# Trino に、利用者を選んで SQL を打つ
#   labs/governance/q.sh -u analyst "SELECT …"
#   labs/governance/q.sh -u support -p inquiry "SELECT …"     目的を名乗る
user=analyst; purpose=()
while getopts u:p: o; do case $o in u) user=$OPTARG ;; p) purpose=(--extra-credential "purpose=$OPTARG") ;; *) exit 2 ;; esac; done
shift $((OPTIND - 1))
k() { kubectl --context kind-shiosai-a -n lakehouse "$@"; }
k get secret trino-users -o go-template="{{index .data \"$user\" | base64decode}}" |      # パスワードは、引数に書かずに渡す
  k exec -i deploy/trino -- bash -c '
    TRINO_PASSWORD=$(cat) exec trino --server https://localhost:8443 --truststore-path /etc/trino-ca/ca.crt \
      --user "$1" --password --catalog shiosai --output-format ALIGNED --progress=false "${@:3}" --execute "$2"' _ "$user" "$1" "${purpose[@]}" 2>&1 |
  grep -vE "^WARNING|^\s*$|jline|^command terminated|^[A-Z][a-z]{2} [0-9]+, " | sed -E 's/^Query [0-9a-z_]+ failed: (line [0-9:]+ )?(Access Denied: )?/断られました：/; s/ in table or view /\n  in table or view /'
