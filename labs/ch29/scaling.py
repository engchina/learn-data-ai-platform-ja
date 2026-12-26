"""第29章：並列度と負荷の移り変わりを、Prometheus から読んで並べる

    python3 labs/ch29/scaling.py <何分前から> [ジョブの名前]
"""
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "monitoring"))
from ask import ask, table  # noqa: E402

minutes, job = sys.argv[1], (sys.argv[2:] or ["clicks-load-per-minute"])[0].replace("-", "_")      # 指標では、- が _ になる
T = "flink_taskmanager_job_task"
queries = {
    "届いた件数／秒": 'sum(rate(kafka_server_brokertopicmetrics_messagesinpersec_total{topic="clicks-load"}[1m]))',
    "読んだ件数／秒": f'sum({T}_numRecordsInPerSecond{{job_name="{job}",task_name=~"Source.*"}})',
    "残り": f'sum(max_over_time({T}_operator_pendingRecords{{job_name="{job}"}}[30s]))',
    "読む係": f'count({T}_busyTimeMsPerSecond{{job_name="{job}",task_name=~"Source.*"}})',
    "数える係": f'count({T}_busyTimeMsPerSecond{{job_name="{job}",task_name!~"Source.*"}})',
}
rows, now = {}, time.time() // 30 * 30
for name, query in queries.items():
    for _, values in ask(query, f"{minutes}m", "30s", now):
        for t, v in values:
            rows.setdefault(t, {})[name] = v
out, last = [["時刻", *queries]], None
for i, (t, r) in enumerate(sorted(rows.items())):
    count = tuple(r.get(k, 0) for k in ("読む係", "数える係"))
    if count != last or i % 4 == 0:          # 係の数が変わった時と、2 分ごと
        out.append([datetime.fromtimestamp(t).strftime("%H:%M:%S"), *(f"{r.get(k, 0):,.0f}" for k in queries)])
    last = count
table(out)
