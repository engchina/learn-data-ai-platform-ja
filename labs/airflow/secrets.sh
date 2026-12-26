#!/usr/bin/env bash
# Airflow の秘密を、乱数で作って Secret に入れる。すでにあれば、そのまま残す
k() { kubectl --context kind-shiosai-a -n airflow "$@"; }
new() {   # 値は標準入力で渡し、コマンドの引数に出さない
  k get secret "$1" >/dev/null 2>&1 && { echo "$1：あります"; return; }
  k create secret generic "$1" --from-env-file=/dev/stdin
}
random() { openssl rand -hex 24; }
db=$(random)
new airflow-db <<X
username=airflow
password=$db
connection=postgresql://airflow:$db@airflow-db:5432/airflow
X
new airflow-keys <<X
fernet-key=$(openssl rand -base64 32 | tr '+/' '-_')
api-secret-key=$(random)
jwt-secret=$(random)$(random)
X
new airflow-admin <<X
password=$(random)
X
# ログの置き場所。RustFS の利用者 airflow のキーを、Airflow の接続の形にする
key() { kubectl --context kind-shiosai-a -n lakehouse get secret rustfs-airflow \
  -o go-template="{{index .data \"$1\" | base64decode}}"; }
new airflow-logs <<X
connection={"conn_type":"aws","login":"$(key access)","password":"$(key secret)","extra":{"endpoint_url":"http://rustfs-svc.lakehouse:9000","region_name":"us-east-1"}}
X
