#!/usr/bin/env bash
# models.txt のモデルを、書いてある版（コミット）で、ボリュームの /models/<名前> に取る。ログインは要らない
set -euo pipefail
cd "$(dirname "$0")"
get() {
  docker compose run --rm -T --no-deps -e HF_HUB_OFFLINE=0 --entrypoint hf vllm \
    download "$2" --revision "$3" --local-dir "/models/$1" >/dev/null 2>&1 </dev/null
}
while read -r name repo commit; do get "$name" "$repo" "$commit"; done < models.txt
docker compose run --rm -T --no-deps --entrypoint bash vllm -c '
  cd /models; for m in '"$(cut -d' ' -f1 models.txt | xargs)"'; do f=$m/README.md
    echo "$m：$(du -shL --apparent-size --exclude=.cache $m | cut -f1)、$(grep -m1 "^license:" $f)、$(head -2 $m/LICENSE | xargs)"
  done' 2>/dev/null
