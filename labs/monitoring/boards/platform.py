"""「基盤の状態」：朝いちばんに見る四つの問い。数字が緑なら、その問いは「はい」と読める"""
ZERO = [(None, "green"), (1, "red")]                        # 0 なら緑
NN = 'fs_namesystem_{}{{hastate="active"}}'.format           # NameNode の指標は、active の側の値だけを使う
KUBE = 'sum(kube_pod_status_phase{{namespace="lakehouse", phase="{}"}} * on(pod) group_left kube_pod_labels{{label_spark_role="driver"}})'.format

BOARD = board("platform", "基盤の状態", [
    ("1. データを失わず、書けるか（HDFS）", [
        ("stat", "active の NameNode", 4, "none",
         [(None, "red"), (1, "green"), (2, "red")],
         [(f"count({NN('capacity_total')}) or vector(0)", "")]),
        ("stat", "生きている DataNode", 4, "none",
         [(None, "red"), (3, "green")],
         [(f"max({NN('num_live_data_nodes')})", "")]),
        ("stat", "複製が足りない", 4, "none", ZERO,
         [(f"max({NN('low_redundancy_blocks')})", "")]),
        ("stat", "どこにもない", 4, "none", ZERO,
         [(f"max({NN('missing_blocks')})", "")]),
        ("stat", "使った容量", 4, "percentunit",
         [(None, "green"), (0.7, "orange"), (0.85, "red")],
         [(f"max(1 - {NN('capacity_remaining')}"
           f" / {NN('capacity_total')})", "")]),
        ("stat", "集められない相手", 4, "none", ZERO,
         [("count(up{job!='pods'} == 0) or vector(0)", "")]),
    ]),
    ("2. ジョブを待たせていないか（YARN と YuniKorn）", [
        ("graph", "使っているコア", 8, "none", None, [
            ('yunikorn_queue_resource{queue!="root", resource="vcore", state="allocated"} / 1000', "{{queue}}"),
            ('sum(queue_metrics_allocated_v_cores{queue="root"})', "YARN")]),
        ("graph", "割り当てを待つコア", 8, "none", None, [
            ('yunikorn_queue_resource{queue!="root", resource="vcore", state="pending"} / 1000', "{{queue}}"),
            ('sum(queue_metrics_pending_v_cores{queue="root"})', "YARN")]),
        ("graph", "始まるのを待つジョブ", 8, "none", None, [
            ('yunikorn_queue_app{state="accepted"}', "{{queue}}"), ('sum(queue_metrics_apps_pending{queue="root"})', "YARN")]),
    ]),
    ("3. ジョブは進んでいるか（Kubernetes の Spark）", [
        ("graph", "動いているタスク", 8, "none", None, [("sum by (application_name) (metrics_executor_activeTasks)", "{{application_name}}")]),
        ("graph", "1 秒に終わったタスク", 8, "none", None, [("sum by (application_name) (rate(metrics_executor_completedTasks_total[30s]))", "{{application_name}}")]),
        ("stat", "失敗したジョブ", 4, "none", ZERO, [(f'{KUBE("Failed")} or vector(0)', "")]),
        ("stat", "動いているジョブ", 4, "none", None, [(f'{KUBE("Running")} or vector(0)', "")]),
    ]),
    ("4. 端末に余りはあるか", [
        ("graph", "CPU の使用率", 8, "percentunit", None, [('1 - avg(rate(node_cpu_seconds_total{mode="idle"}[1m]))', "CPU")]),
        ("graph", "使えるメモリー", 8, "bytes", None, [("node_memory_MemAvailable_bytes", "使える"), ("node_memory_MemTotal_bytes", "全体")]),
        ("graph", "空きディスク", 8, "bytes", None, [('max(node_filesystem_avail_bytes{fstype="ext4"})', "空き")]),
    ]),
])
