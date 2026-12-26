#!/usr/bin/env bash
# RustFS、PostgreSQL、Polaris の管理者の秘密を、乱数で作って Secret に入れる。すでにあれば、そのまま残す
k() { kubectl --context kind-shiosai-a -n lakehouse "$@"; }
new() { k get secret "$1" >/dev/null 2>&1 && { echo "$1：あります"; return; }; k create secret generic "$@"; }
random() { openssl rand -hex 20; }
new rustfs-root --from-literal=RUSTFS_ACCESS_KEY=admin --from-literal=RUSTFS_SECRET_KEY="$(random)"
new polaris-db --from-literal=username=polaris --from-literal=password="$(random)" \
  --from-literal=jdbcUrl=jdbc:postgresql://polaris-db:5432/polaris
root=$(random)
new polaris-root --from-literal=credential="root:$root" \
  --from-literal=realms.yaml="POLARIS: {client-id: root, client-secret: $root}"
