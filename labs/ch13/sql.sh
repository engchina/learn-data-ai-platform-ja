#!/usr/bin/env bash
# 第13、14章：SQL を、Iceberg の設定を足した Spark で動かす
#   labs/ch13/sql.sh labs/ch13/create.sql     ファイルの SQL
#   labs/ch13/sql.sh "SELECT ..."             直接書いた SQL
#   -v を付けると、1 行の結果を縦に並べる
shape() { column -t -s $'\t'; }
[ "$1" = -v ] && { shift; shape() { awk -F'\t' '{for (i = 1; i <= NF; i++) if (NR == 1) name[i] = $i; else printf "%-40s %s\n", name[i], $i}'; }; }
[ -f "$1" ] && run=(-f "/$1") || run=(-e "$1")
docker exec -e HADOOP_USER_NAME=batch shiosai-spark /opt/spark/bin/spark-sql \
  --load-spark-defaults --properties-file /labs/hadoop/spark/iceberg.conf \
  --conf spark.sql.cli.print.header=true "${run[@]}" 2>/tmp/ch13-error |
  grep -v '^Response code$' | shape
[ "${PIPESTATUS[0]}" = 0 ] || { grep -E "^\[[A-Z_.]+\]|Error|Exception" /tmp/ch13-error | head -1 | cut -c1-400; exit 1; }
