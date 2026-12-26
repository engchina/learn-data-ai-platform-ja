#!/usr/bin/env bash
# 第12章：NameNode のファイルの一覧（fsimage）を取り、data/out/ch12/image.tsv にする
#   一覧は、最後に作られた時点のもの。演習では、いままでの変更がすべて入った一覧ができるまで待つ（最長 8 分ほど）
set -euo pipefail
out=data/out/ch12; mkdir -p "$out"
python3 - > "$out/now" <<'P'
import json, time, urllib.request
def active():
    for port in (9870, 9871):
        url = f"http://localhost:{port}/jmx?qry=Hadoop:service=NameNode,name=FSNamesystem"
        bean = json.load(urllib.request.urlopen(url))["beans"][0]
        if bean["tag.HAState"] == "active":
            return bean
time.sleep(11)     # 画面の値は 10 秒ごとに新しくなる
goal = active()["LastWrittenTransactionId"]
while (bean := active())["LastWrittenTransactionId"] - bean["TransactionsSinceLastCheckpoint"] < goal:
    time.sleep(5)
print(time.strftime("%Y-%m-%d %H:%M"))
P
docker exec shiosai-client bash -c '
  rm -rf /tmp/care && mkdir /tmp/care && cd /tmp/care
  hdfs dfsadmin -fetchImage . >/dev/null 2>&1
  hdfs oiv -i fsimage_* -o image.tsv -p Delimited -ec >/dev/null 2>&1'
docker exec shiosai-client cat /tmp/care/image.tsv > "$out/image.tsv"
echo "一覧の日時 $(cat "$out/now")、$(($(wc -l < "$out/image.tsv") - 1)) 行"
