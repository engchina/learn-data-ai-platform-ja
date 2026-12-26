#!/usr/bin/env bash
# 第12章：道具のテスト、クォータ、HDFS 全体の状態を確かめる
set -uo pipefail
ng=0; ok() { if [ "$1" = "$2" ]; then echo "OK  $3：$1"; else echo "NG  $3：$1（本来は $2）"; ng=1; fi; }
tools=~/shiosai-tools; [ -f "$tools/hdfs_care.py" ] || tools=$(dirname "$0")/answer
ok "$(cd "$tools" && python3 -m unittest tests.test_hdfs_care 2>&1 | tail -1)" OK "hdfs-care のテスト"
read -r names _ space _ < <(docker exec shiosai-client hdfs dfs -count -q /user/analysis 2>/dev/null)
ok "$names" 1000 "/user/analysis の名前のクォータ"
ok "$space" 2147483648 "/user/analysis の容量のクォータ（バイト）"
ok "$(docker exec shiosai-client hdfs fsck / 2>/dev/null | grep -oP '^Status: \K\w+')" HEALTHY "HDFS 全体の状態"
exit $ng
