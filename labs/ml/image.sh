#!/usr/bin/env bash
# 第8部のイメージを作り、kind のノードへ配る。約 2.3GB あるので、数分かかる
set -e; cd "$(dirname "$0")"
docker build -q -t shiosai-ml:1 . >/dev/null
kind load docker-image shiosai-ml:1 --name shiosai-a >/dev/null 2>&1
echo "イメージを配ったノード：$(kind get nodes --name shiosai-a | wc -l)"
