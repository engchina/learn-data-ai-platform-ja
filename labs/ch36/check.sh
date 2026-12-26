#!/usr/bin/env bash
# 第36章：コミットの形とテストを確かめ、上流へ何も送っていないことを確かめる
cd "$(dirname "$0")/../.."
. labs/ch35/env.sh
base=e4607408404ce99b46fd17b99c3185b72bb264ad
cd "$SHIOSAI_SRC/airflow-main" || exit 1
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
ok "$(git rev-list --count $base..HEAD)" 1 "コミットの数"
ok "$(git diff --name-only $base HEAD | wc -l)" 3 "変えたファイルの数"
ok "$(git log -1 --format=%s | awk '{print (length($0) < 70) ? "70 字より短い" : "長い"}')" "70 字より短い" "題"
ok "$(git log -1 --format=%B | grep -ci co-authored-by)" 0 "共同の著者の行"
ok "$(.venv/bin/pytest -q airflow-core/tests/unit/models/test_taskinstance.py -k "weight_once or sees_complete" 2>&1 |
  tail -1 | grep -oE '[0-9]+ (passed|failed)' | xargs)" "3 passed" "足したテスト"
ok "$(git branch -r --contains HEAD | wc -l)" 0 "このコミットがある、リモートのブランチ"
exit $ng
