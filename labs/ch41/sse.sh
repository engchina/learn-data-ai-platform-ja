#!/usr/bin/env bash
# 第41章：保存の暗号化を、別の小さな RustFS で試す。共有の RustFS は変えない。終わったら、自分で消す
set -euo pipefail
name=shiosai-ch41-rustfs; trap 'docker rm -f $name >/dev/null' EXIT
export RUSTFS_SECRET_KEY=$(openssl rand -hex 16) RUSTFS_SSE_S3_MASTER_KEY=$(openssl rand -base64 32)
docker run -d --name $name -p 127.0.0.1::9000 -e RUSTFS_ACCESS_KEY=lab -e RUSTFS_SECRET_KEY \
  -e RUSTFS_SSE_S3_MASTER_KEY rustfs/rustfs:1.1.0 >/dev/null
export PORT=$(docker port $name 9000 | cut -d: -f2)
until curl -s -o /dev/null "http://127.0.0.1:$PORT/health"; do sleep 1; done
uv run -q --python 3.12 --with boto3==1.45.8 python "$(dirname "$0")/sse.py"
for key in before after; do
  lines=$(docker exec $name sh -c "cat /data/try/$key/*/part.1" | grep -ac user1@example.com || true)
  [ "$lines" -gt 0 ] && seen=見えます || seen=見えません
  echo "ディスクの $key：メールアドレスが$seen"
done
