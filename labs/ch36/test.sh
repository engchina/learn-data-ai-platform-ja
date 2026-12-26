#!/usr/bin/env bash
# テストを動かし、失敗したものと合計だけを表示する。使い方：test.sh <ファイル>… [-k 条件]
.venv/bin/pytest -q -p no:icdiff "$@" 2>&1 | grep -aE '^(FAILED|E  +[A-Za-z]*(Error|assert)|=.*(passed|failed))' |
  sed 's#airflow-core/tests/unit/models/test_taskinstance.py::##; s/=\{3,\} *//g' | fold -sw 72
