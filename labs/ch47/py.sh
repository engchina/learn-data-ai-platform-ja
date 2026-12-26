#!/usr/bin/env bash
# 第47章の Python を、決めた版の部品で動かす。例：labs/ch47/py.sh split_users.py
cd "$(dirname "$0")" || exit 1
exec uv run -q --python 3.12 --with numpy==2.5.5 --with pyarrow==26.0.1 --with duckdb==2.0.1 --with boto3==1.45.8 python "$@"
