#!/usr/bin/env bash
# Airflow のソースの置き場所に、テストを動かす環境（.venv）を作る。使い方：setup.sh <置き場所>
set -e
if [ ! -x "$SHIOSAI_SRC/tools/bin/prek" ]; then
  # 端末の uv は変えず、ここだけ新しくする
  uv venv -q "$SHIOSAI_SRC/tools"
  uv pip install -q --python "$SHIOSAI_SRC/tools" uv==0.13.13 prek==0.6.0
fi
cd "$1"
# 組み立てに Kerberos の開発用の部品が要るものは、入れない
skip=(gssapi krb5 pykerberos)
packages=(core providers-postgres
  shared-secrets-masker shared-module-loading)
"$SHIOSAI_SRC/tools/bin/uv" sync -q --frozen \
  "${packages[@]/#/--package=apache-airflow-}" \
  "${skip[@]/#/--no-install-package=}"
