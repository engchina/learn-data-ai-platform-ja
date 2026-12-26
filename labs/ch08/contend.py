#!/usr/bin/env python3
"""第8章：集計チームの大きなジョブが動いているところへ、分析チームの小さなジョブを出し、待ち時間を測る

    labs/ch08/contend.py
"""
import json
import subprocess
import time
import urllib.request

JAR = "/opt/hadoop/share/hadoop/mapreduce/hadoop-mapreduce-client-jobclient-3.4.3-tests.jar"
API = "http://localhost:8088/ws/v1/cluster"


def get(path):
    return json.load(urllib.request.urlopen(API + path))


def submit(user, tasks, seconds):
    """tasks 個のタスクが、それぞれ seconds 秒だけ動くジョブを出す"""
    return subprocess.Popen(["docker", "exec", "-e", f"HADOOP_USER_NAME={user}", "shiosai-client", "yarn", "jar", JAR, "sleep",
                             "-m", str(tasks), "-r", "0", "-mt", str(seconds * 1000)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


started = time.time() * 1000
big = submit("batch", 33, 40)
time.sleep(25)
small = submit("analysis", 4, 5)
print("経過(秒)  使用中のコア  " + "  ".join(f"{q:>8}" for q in ("default", "batch", "analysis")))
began = time.time()
while small.poll() is None:
    m = get("/metrics")["clusterMetrics"]
    queues = {q["queueName"]: q["resourcesUsed"]["vCores"] for q in get("/scheduler")["scheduler"]["schedulerInfo"]["queues"]["queue"]}
    print(f"{time.time() - began:>7.0f}{m['allocatedVirtualCores']:>10}/{m['totalVirtualCores']}  "
          + "  ".join(f"{queues.get(q, '-'):>8}" for q in ("default", "batch", "analysis")), flush=True)
    time.sleep(10)
big.wait()
print()
for app in sorted(get("/apps")["apps"]["app"], key=lambda a: a["startedTime"]):
    if app["startedTime"] >= started:
        print(f"{app['user']:<8} キュー {app['queue'].split('.')[-1]:<9} 始まるまで {(app['launchTime'] - app['startedTime']) / 1000:>5.1f} 秒  "
              f"全体 {app['elapsedTime'] / 1000:>6.1f} 秒  返した枠 {app['numNonAMContainerPreempted']}")
