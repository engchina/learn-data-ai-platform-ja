#!/usr/bin/env bash
# 変えたファイルだけに、Airflow の検査を掛ける。使い方：static.sh <元のコミット>
export SKIP=mypy-airflow-core SKIP_BREEZE_PREK_HOOKS=1  # Kerberos の部品と Breeze が要る検査は飛ばす
log=$SHIOSAI_SRC/prek.log
prek run --from-ref "$1" --stage pre-commit > "$log" 2>&1; code=$?
echo "prek：通った $(grep -c 'Passed$' "$log")、失敗 $(grep -c 'Failed$' "$log")（終了コード $code）"
grep 'Failed$' "$log"
# 型の検査は、飛ばした代わりに、変えたファイルだけを直接調べる
export UV_PROJECT_ENVIRONMENT=$SHIOSAI_SRC/mypy
uv sync -q --frozen --project airflow-core --group mypy \
  --no-install-package gssapi --no-install-package krb5 --no-install-package pykerberos
echo "mypy：$("$SHIOSAI_SRC/mypy/bin/mypy" $(git diff --name-only "$1" -- '*.py') | tail -1)"
