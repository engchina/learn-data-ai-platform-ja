#!/usr/bin/env bash
# 第35章：版、選ぶ順のテスト、改造した後の選び方を確かめる
cd "$(dirname "$0")/../.."
. labs/ch35/env.sh
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
ok "$(git -C "$AIRFLOW_SRC" describe --tags --match 3.4.1)" 3.4.1 "ソースの版"
tests=$(cd "$AIRFLOW_SRC" && .venv/bin/pytest -q airflow-core/tests/unit/jobs/test_scheduler_job.py \
  -k "deadline_priority or order_priority" 2>&1 | tail -1 | grep -oE '[0-9]+ (passed|failed)' | xargs)
ok "$tests" "8 passed" "選ぶ順のテスト"
ok "$("$AIRFLOW_SRC/.venv/bin/python" labs/ch35/compare.py --patched | tail -1 | awk '{print $(NF-2), $(NF-1)}')" \
  "やり直し、やり直し 集計、やり直し" "4:00 と 5:10 に選ぶもの"
exit $ng
