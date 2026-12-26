#!/usr/bin/env bash
# 第11章：client で、読み書きを裏で続ける
#   labs/ch11/traffic.sh start   始める
#   labs/ch11/traffic.sh stop    止めて、成功と失敗の数、待った時間を表示する
set -euo pipefail
case $1 in
  start)
    docker exec shiosai-client rm -f /tmp/stop /tmp/traffic.log
    docker exec -d shiosai-client bash -c '/opt/java/17/bin/java $HADOOP_CLIENT_OPTS \
      -cp "$(hadoop classpath)" /labs/ch11/Traffic.java /tmp/stop >/tmp/traffic.log 2>/dev/null; touch /tmp/finished'
    sleep 5; echo "読み書きを始めました" ;;
  stop)
    docker exec shiosai-client bash -c 'rm -f /tmp/finished; touch /tmp/stop; until [ -e /tmp/finished ]; do sleep 0.5; done; cat /tmp/traffic.log' ;;
esac
