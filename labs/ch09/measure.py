"""第9、10章：問合せを動かし、かかった時間と、ステージの測定値を Spark の REST API から集める"""
import json
import time
import urllib.request


class Measure:
    def __init__(self, spark):
        self.spark, self.sc = spark, spark.sparkContext
        self.api = f"http://localhost:{self.sc.uiWebUrl.rsplit(':', 1)[1]}/api/v1/applications/{self.sc.applicationId}"

    def get(self, path):
        return json.load(urllib.request.urlopen(self.api + path))

    def run(self, name, action):
        """action() を動かし、{seconds, shuffle, spill, gc, broadcast, stages} を返す"""
        group = f"{name}-{time.time_ns()}"
        self.sc.setJobGroup(group, name)
        began = time.time()
        action()
        seconds = time.time() - began
        time.sleep(1)  # 画面の数字に反映されるのを待つ
        jobs = [j for j in self.get("/jobs") if j.get("jobGroup") == group]
        ids = {i for j in jobs for i in j["stageIds"]}
        stages = [s for s in self.get("/stages?status=complete") if s["stageId"] in ids]
        sql = [q for q in self.get("/sql?details=true&length=1000") if {j["jobId"] for j in jobs} & set(q["successJobIds"])]
        sent = [m["value"] for q in sql for n in q["nodes"] if n["nodeName"].startswith("BroadcastExchange")
                for m in n["metrics"] if m["name"] == "data size"]
        return {"seconds": seconds, "broadcast": sent, "stages": stages,
                "shuffle": sum(s["shuffleWriteBytes"] for s in stages),
                "spill": sum(s["diskBytesSpilled"] for s in stages),
                "gc": sum(s["jvmGcTime"] for s in stages) / 1000}
