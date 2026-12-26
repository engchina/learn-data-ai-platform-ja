#!/usr/bin/env bash
# 第42章：学習データに未来の値が入っていないか、定義の版が同じかを確かめる
set -uo pipefail
exec uv run -q --python 3.12 --with duckdb==2.0.1 --with numpy==2.5.5 python "$(dirname "$0")/check.py"
