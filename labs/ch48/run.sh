#!/usr/bin/env bash
# labs/ch48 のプログラムを、Pod の tools の中で動かす：labs/ch48/run.sh <プログラム> [引数…] < 渡すファイル
program=$1; shift
kubectl --context kind-shiosai-a -n rag exec -i deploy/tools -- \
  python -c "$(cat "$(dirname "$0")/$program")" "$@"
