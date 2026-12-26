"""「Airflow」：朝の仕事が時刻どおりに始まるかと、遅れたときに見る所"""
ZERO = [(None, "green"), (1, "red")]
ALIVE = [(None, "red"), (1, "green")]


def average(name, by=""):
    """StatsD の時間の指標の、直近 1 分の平均（秒）"""
    return f"sum {by}(rate(airflow_{name}_sum[1m])) / sum {by}(rate(airflow_{name}_count[1m]))"


def beats(name):
    """合図は数秒ごとに数が増える。1 分間に増えなければ、止まっている"""
    return f"clamp_max(sum(increase(airflow_{name}_heartbeat[1m])), 1)"


BOARD = board("airflow", "Airflow", [
    ("1. 時刻どおりに始まっているか", [
        ("graph", "始まるまでの遅れ（直近 1 分の平均）", 16, "s", None, [
            (average("dagrun_schedule_delay"), "実行が始まるまで"),
            (average("task_scheduled_duration"), "タスクが枠を待つ"),
            (average("task_queued_duration"), "Pod を作り、コードが始まるまで")]),
        ("graph", "始まったタスク（1 分あたり）", 8, "none", None, [("sum(increase(airflow_ti_start[1m]))", "タスク")]),
    ]),
    ("2. 何が待たせているか", [
        ("graph", "エグゼキューターの枠", 8, "none", None, [
            ('airflow_executor_running_tasks{executor=""}', "使用中"), ('airflow_executor_open_slots{executor=""}', "空き"),
            ('airflow_executor_queued_tasks{executor=""}', "Pod を作る順番を待つ")]),
        ("graph", "枠が足りず始められないタスク", 8, "none", None, [("airflow_scheduler_tasks_starving", "プールの枠が足りない")]),
        ("graph", "スケジューラーの 1 周の時間", 8, "s", None, [
            (average("scheduler_scheduler_loop_duration"), "1 周の全体"), (average("scheduler_critical_section_duration"), "始めるタスクを選ぶ部分")]),
    ]),
    ("3. 部品は動いているか", [
        ("stat", "スケジューラー", 6, "none", ALIVE, [(beats("scheduler"), "")]),
        ("stat", "DAG プロセッサー", 6, "none", ALIVE, [(beats("dag_processor"), "")]),
        ("stat", "トリガラー", 6, "none", ALIVE, [(beats("triggerer"), "")]),
        ("stat", "トリガラーで待つ仕事", 6, "none", None, [("sum(airflow_triggers_running)", "")]),
    ]),
    ("4. DAG のファイルは読めているか", [
        ("stat", "読めないファイル", 6, "none", ZERO, [("airflow_dag_processing_import_errors", "")]),
        ("stat", "読んだ DAG", 6, "none", None, [("airflow_dagbag_size", "")]),
        ("stat", "読む順番を待つファイル", 6, "none", None, [("airflow_dag_processing_file_path_queue_size", "")]),
        ("stat", "1 ファイルを読む時間", 6, "s", [(None, "green"), (2, "orange")], [("max(airflow_dag_processing_last_duration{quantile=\"0.99\"})", "")]),
    ]),
])
