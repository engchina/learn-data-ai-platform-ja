"""「Flink の状態」：流れは追いついているか、どこが忙しいか、保存できているか（第29章）"""
T = "flink_taskmanager_job_task"
J = "flink_jobmanager_job"

BOARD = board("flink", "Flink の状態", [
    ("1. 流れに追いついているか", [
        ("graph", "まだ読んでいない件数", 12, "locale", None, [(f"sum by (job_name) ({T}_operator_pendingRecords)", "{{job_name}}")]),
        ("graph", "1 秒に読んだ件数", 12, "locale", None, [(f'sum by (job_name) ({T}_numRecordsInPerSecond{{task_name=~"Source.*"}})', "{{job_name}}")])]),
    ("2. 人手は足りているか", [
        ("graph", "並列度（いちばん多い演算子）", 12, "none", None, [(f"max by (job_name) (count by (job_name, task_name) ({T}_busyTimeMsPerSecond))", "{{job_name}}")]),
        ("graph", "いちばん忙しい担当の忙しさ", 12, "percentunit", None, [(f"max by (job_name) ({T}_busyTimeMsPerSecond) / 1000", "{{job_name}}")])]),
    ("3. 落ちても戻れるか", [
        ("graph", "チェックポイントにかかった時間", 12, "ms", None, [(f"max by (job_name) ({J}_lastCheckpointDuration)", "{{job_name}}")]),
        ("stat", "失敗したチェックポイント", 6, "none", [(None, "green"), (1, "red")], [(f"max by (job_name) ({J}_numberOfFailedCheckpoints)", "{{job_name}}")]),
        ("stat", "自動でやり直した回数", 6, "none", [(None, "green"), (1, "orange")], [(f"max by (job_name) ({J}_numRestarts)", "{{job_name}}")])]),
])
