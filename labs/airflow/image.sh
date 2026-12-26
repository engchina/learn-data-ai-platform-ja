#!/usr/bin/env bash
# イメージを作り、kind のノードへ配る。plugins/ を変えたときも、これを動かす
set -e; cd "$(dirname "$0")"
docker build -q -t shiosai-airflow:3.4.1 . >/dev/null
kind load docker-image shiosai-airflow:3.4.1 --name shiosai-a >/dev/null 2>&1
echo "イメージを配ったノード：$(kind get nodes --name shiosai-a | wc -l)"
