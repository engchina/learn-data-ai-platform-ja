#!/usr/bin/env bash
# 第45章：Triton を動かす。前のものは消す
#   serve.sh cpu        CPU だけで動かす
#   serve.sh gpu        GPU も使う（WSL2 では、GPU の入口と、Windows のドライバーのファイルを渡す）
name=shiosai-ch45-triton D=~/shiosai-ml/serving
docker rm -f $name >/dev/null 2>&1; mkdir -p $D/cache; chmod 777 $D/cache
gpu=(); [ "$1" = gpu ] && gpu=(--device /dev/dxg -v /usr/lib/wsl:/usr/lib/wsl:ro -e LD_LIBRARY_PATH=/usr/lib/wsl/lib)
docker run -d --name $name --cpus 4 --memory 8g --shm-size 1g -p 127.0.0.1:8045:8000 -p 127.0.0.1:8545:8001 \
  -v $D/repo:/models:ro -v $D/cache:/cache "${gpu[@]}" nvcr.io/nvidia/tritonserver:26.12-py3 \
  tritonserver --model-repository /models >/dev/null
start=$SECONDS
until curl -sf localhost:8045/v2/health/ready >/dev/null; do
  [ "$(docker inspect -f '{{.State.Running}}' $name)" = true ] || { docker logs --tail 20 $name; exit 1; }
  [ $((SECONDS - start)) -gt 600 ] && { docker logs --tail 20 $name; exit 1; }
  sleep 1
done
echo "$((SECONDS - start)) 秒で、応答できるようになりました"
docker logs $name 2>&1 | grep -A60 '^| Model ' | awk -F'|' 'NF > 4 {gsub(/ +/, " "); print $2, $3, $4}'
