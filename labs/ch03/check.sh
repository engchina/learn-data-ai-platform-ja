#!/usr/bin/env bash
# 第3章：small のデータを、埋め込んだ正解と照らす
set -euo pipefail
cd "$(dirname "$0")/../.."
python3 data/verify.py small
