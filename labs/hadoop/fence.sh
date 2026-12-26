#!/usr/bin/env bash
# 第7章：古い active を締め出すときに、ZKFC が呼ぶスクリプト。演習では、呼ばれたことを書き残すだけ。
# 仕事では、相手の電源を切るなど、相手が動けなくなる操作を入れ、できなければ 0 以外で終える。
echo "$(date '+%H:%M:%S') ${target_host} の締め出しを頼まれた" >> /data/fence.log
exit 0
