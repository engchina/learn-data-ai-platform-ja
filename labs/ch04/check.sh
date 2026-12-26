#!/usr/bin/env bash
# 第4章：~/shiosai-tools の logcheck.py を、テストと正解の両方で確かめる
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
(cd "$HOME/shiosai-tools" && python3 -m unittest discover -s tests 2>&1 | tail -3)
python3 "$here/accept.py"
