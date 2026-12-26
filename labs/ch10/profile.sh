#!/usr/bin/env bash
# 第10章：ジョブを動かし、エグゼキューター 1 つの中で、時間を使っている処理とヒープの中身を記録する
#   labs/ch10/profile.sh <段階>   結果は .lab/ch10/ の flame-<段階>.html、flame-<段階>.collapsed、heap-<段階>.txt
set -euo pipefail
stage=$1 out=.lab/ch10
labs/ch10/run.sh "$stage" >$out/run-$stage.txt &
nm() { docker exec -e PATH=/tmp/ap/bin:/opt/java/17/bin:/usr/bin:/bin -e JAVA_HOME=/opt/java/17 shiosai-nm1 "$@"; }
# エグゼキューターが立ち上がるのを待ち、そのプロセス番号を調べる
until pid=$(nm pgrep -f 'YarnCoarseGrainedExecutorBackend.*--executor-id' | tail -1) && [ -n "$pid" ]; do sleep 0.5; done
nm asprof -d 30 -e ctimer -f /tmp/cpu.jfr "$pid" >/dev/null 2>&1 &
prof=$!
sleep 24
nm jcmd "$pid" GC.class_histogram -all | sed -n '2,9p' >$out/heap-$stage.txt
wait $prof
for kind in html collapsed; do
  nm jfrconv --cpu -o $kind /tmp/cpu.jfr /tmp/flame.$kind >/dev/null 2>&1
  docker cp -q shiosai-nm1:/tmp/flame.$kind $out/flame-$stage.$kind
done
wait
