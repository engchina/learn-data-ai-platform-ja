#!/usr/bin/env bash
# 第31章：オペレーターをテストし、イメージを作り、クラスターに入れる
set -o pipefail; cd "$(dirname "$0")/../.." || exit 1
mvn -B -f labs/ch31/operator/pom.xml package > /tmp/pipeline-operator.log 2>&1 ||
  { grep -E "ERROR|FAIL" /tmp/pipeline-operator.log | head -20; exit 1; }
python3 - <<'P'
import xml.etree.ElementTree as E
from pathlib import Path
import re
src = Path("labs/ch31/operator/src/test/java/shiosai/operator/PipelineTest.java").read_text()
names = {m[1]: m[0] for m in re.findall(r'@DisplayName\("(.*?)"\)\s+void (\w+)', src)}
for t in E.parse("labs/ch31/operator/target/surefire-reports/TEST-shiosai.operator.PipelineTest.xml").getroot().iter("testcase"):
    bad = t.find("failure") is not None or t.find("error") is not None
    print("失敗" if bad else "成功", names.get(t.get("name").rstrip("()"), t.get("name")), f"（{float(t.get('time')):.1f} 秒）")
P
docker build -q -t shiosai-pipeline-operator:1 labs/ch31/operator >/dev/null
kind load docker-image shiosai-pipeline-operator:1 --name shiosai-a >/dev/null 2>&1
echo "shiosai-pipeline-operator:1 を作り、クラスターに入れました"
