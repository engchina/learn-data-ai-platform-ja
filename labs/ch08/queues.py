#!/usr/bin/env python3
"""第8章：ResourceManager に聞いて、キューの割当てと、最後に出たジョブを表示する

    labs/ch08/queues.py            キューの割当て
    labs/ch08/queues.py <利用者>   その利用者が最後に出したジョブ
"""
import json
import sys
import urllib.request


def get(path):
    return json.load(urllib.request.urlopen("http://localhost:8088/ws/v1/cluster/" + path))


if len(sys.argv) > 1:
    app = max(get("apps?user=" + sys.argv[1])["apps"]["app"], key=lambda a: a["startedTime"])
    print(f"利用者 {app['user']}  キュー {app['queue']}  結果 {app['finalStatus']}")
else:
    print(f"動いている NodeManager：{get('metrics')['clusterMetrics']['activeNodes']}")
    for q in get("scheduler")["scheduler"]["schedulerInfo"]["queues"]["queue"]:
        print(f"{q['queueName']:<9} 割当て {q['capacity']:>4.0f}%  上限 {q['maxCapacity']:>4.0f}%")
