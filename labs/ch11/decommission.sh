#!/usr/bin/env bash
# 第11章：退役が終わるまで、10 秒ごとに状態を表示する
#   labs/ch11/decommission.sh <DataNode>
began=$SECONDS
while true; do
  line=$(docker exec shiosai-client hdfs dfsadmin -report 2>/dev/null | awk -v h="$1" '
    /^Hostname:/ {on = ($2 == h)} on && /^Decommission Status/ {sub(/.*: /, ""); print; exit}')
  left=$(curl -s "http://localhost:9870/jmx?qry=Hadoop:service=NameNode,name=FSNamesystem" "http://localhost:9871/jmx?qry=Hadoop:service=NameNode,name=FSNamesystem" \
    | grep -oP '"(UnderReplicatedBlocks|PendingReplicationBlocks)" : \K\d+' | sort -rn | head -1)
  printf '%4d 秒  %-30s 写し終えていないブロック %s\n' $((SECONDS - began)) "$line" "$left"
  case $line in Decommissioned*) break ;; esac
  sleep 10
done
