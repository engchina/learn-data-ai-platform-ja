#!/usr/bin/env bash
# Trino の証明書、利用者のパスワード、内部の鍵を作り、Secret に入れる。値は画面に出さない。もうあれば、作らない
set -euo pipefail
k() { kubectl --context kind-shiosai-a -n lakehouse "$@"; }
if k get secret trino >/dev/null 2>&1; then echo "Secret trino：あります"; exit; fi
umask 077; d=$(mktemp -d); trap 'rm -rf "$d"' EXIT; cd "$d"
# 演習用の認証局と、Trino のサーバー証明書（1 年）
openssl req -x509 -newkey rsa:3072 -nodes -days 365 -subj "/CN=shiosai-lab-ca" -keyout ca.key -out ca.crt 2>/dev/null
openssl req -newkey rsa:3072 -nodes -subj "/CN=trino" -keyout server.key -out server.csr 2>/dev/null
printf 'subjectAltName=DNS:trino,DNS:trino.lakehouse,DNS:trino.lakehouse.svc,DNS:localhost\n' > san
openssl x509 -req -in server.csr -CA ca.crt -CAkey ca.key -days 365 -extfile san -out server.crt 2>/dev/null
cat server.key server.crt > server.pem
# 利用者ごとのパスワード。Trino が持つのは、bcrypt で一方向に変えた値だけ
uv run -q --python 3.12 --with bcrypt==5.1.0 python - <<'P'
import pathlib, secrets
import bcrypt
users = ["analyst", "support", "accountant"]
plain = {u: secrets.token_urlsafe(18) for u in users}
pathlib.Path("password.db").write_text("".join(f"{u}:{bcrypt.hashpw(p.encode(), bcrypt.gensalt(10)).decode().replace('$2b$', '$2y$', 1)}\n" for u, p in plain.items()))
for u, p in plain.items():
    pathlib.Path(f"user-{u}").write_text(p)
P
k create secret generic trino --from-file=server.pem --from-file=password.db --from-literal=shared-secret="$(openssl rand -hex 32)" >/dev/null
k create secret generic trino-ca --from-file=ca.crt >/dev/null
k create secret generic trino-users $(for f in user-*; do echo "--from-file=${f#user-}=$f"; done) >/dev/null
echo "Secret trino（証明書、パスワードの照合用の値、内部の鍵）、trino-ca、trino-users を作りました"
