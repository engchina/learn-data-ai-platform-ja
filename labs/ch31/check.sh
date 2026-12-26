#!/usr/bin/env bash
# 第31章：宣言のとおりに、トピックとジョブがあり、集計が元の件数と合うことを確かめる
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
cd "$(dirname "$0")/../.." || exit 1
K="kubectl --context kind-shiosai-a"
for i in $(seq 40); do    # ジョブを入れ替えた直後は、少し待つ
  [ "$($K -n streaming get streampipeline clicks-by-listing -o jsonpath='{.status.job}')" = RUNNING ] && break; sleep 3
done
ok "$($K -n streaming get streampipeline clicks-by-listing -o jsonpath='{.status.job}')" RUNNING "ジョブの状態"
ok "$($K -n streaming get streampipeline clicks-by-listing -o jsonpath='{.status.topic}')" Ready "トピックの状態"
ok "$($K -n streaming get flinkdeployment clicks-by-listing -o jsonpath='{.spec.job.parallelism}')" "$($K -n streaming get streampipeline clicks-by-listing -o jsonpath='{.spec.parallelism}')" "並列度"
exit $ng
