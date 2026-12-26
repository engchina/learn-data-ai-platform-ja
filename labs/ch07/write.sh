#!/usr/bin/env bash
# 第7章：client から、指定した秒数だけ小さいファイルを書き続ける
#   labs/ch07/write.sh <秒数> [NameNode につながるまで待つミリ秒。省くと既定の 20000]
docker exec shiosai-client bash -c '/opt/java/17/bin/java $HADOOP_CLIENT_OPTS \
  -cp "$(hadoop classpath)" /labs/ch07/Writer.java "$1" /shiosai/ha $2 2>/dev/null' _ "$@"
