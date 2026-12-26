#!/usr/bin/env bash
# 指標の API と同じ部品で、手元の Python のプログラムを動かす：labs/metrics/py.sh <ファイル> [引数…]
cd "$(dirname "$0")/../.." || exit 1
PYTHONPATH=labs exec uv run -q --python 3.12 --with duckdb==2.0.1 --with pydantic==2.14.4 --with pyyaml==6.0.5 \
  --with sqlglot==30.41.0 python "$@"
