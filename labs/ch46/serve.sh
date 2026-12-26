#!/usr/bin/env bash
# vLLM を起動し直して、応答できるまで待つ。使い方：serve.sh <models.txt の名前> [vllm serve の設定…]
set -euo pipefail
cd "$(dirname "$0")"
model=/models/$1; shift
export VLLM_ARGS="$model --served-model-name writer --dtype float16 --max-model-len 4096
  --gpu-memory-utilization 0.6
  --default-chat-template-kwargs '{\"enable_thinking\": false}' $*"
docker compose up -d --force-recreate vllm >/dev/null 2>&1
for _ in $(seq 150); do
  curl -sf http://localhost:8046/health >/dev/null && exec python3 memory.py
  [ "$(docker inspect -f '{{.State.Running}}' shiosai-ch46-vllm)" = true ] || break
  sleep 2
done
docker logs shiosai-ch46-vllm 2>&1 | grep -E "Error|error" | tail -5; exit 1
