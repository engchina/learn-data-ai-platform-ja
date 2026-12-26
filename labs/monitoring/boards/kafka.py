"""「Kafka の状態」：注文とクリックの道が、欠けずに流れているか"""
ZERO = [(None, "green"), (1, "red")]                        # 0 なら緑
BROKER = 'pod=~"shiosai-kafka-broker-.*"'

BOARD = board("kafka", "Kafka の状態", [
    ("1. 書けて、読めるか", [
        ("stat", "動いているブローカー", 4, "none", [(None, "red"), (3, "green")], [(f"sum(up{{{BROKER}}}) or vector(0)", "")]),
        ("stat", "リーダーのいないパーティション", 5, "none", ZERO, [("max(kafka_controller_kafkacontroller_offlinepartitionscount) or vector(0)", "")]),
        ("stat", "書込みを断るパーティション", 5, "none", ZERO, [(f"sum(kafka_server_replicamanager_underminisrpartitioncount{{{BROKER}}}) or vector(0)", "")]),
        ("stat", "決める人（コントローラー）", 5, "none", [(None, "red"), (1, "green"), (2, "red")], [("sum(kafka_controller_kafkacontroller_activecontrollercount) or vector(0)", "")]),
    ]),
    ("2. 複製は足りているか", [
        ("graph", "複製が足りないパーティション", 12, "none", None, [(f"kafka_server_replicamanager_underreplicatedpartitions{{{BROKER}}}", "{{pod}}")]),
        ("graph", "リーダーを受け持つ数", 12, "none", None, [(f"kafka_server_replicamanager_leadercount{{{BROKER}}}", "{{pod}}")]),
    ]),
    ("3. 流れているか", [
        ("graph", "1 秒に届いた件数", 12, "none", None, [('sum by (topic) (rate(kafka_server_brokertopicmetrics_messagesinpersec_total{topic!="", topic!~"__.*"}[30s]))', "{{topic}}")]),
        ("graph", "トピックの大きさ", 12, "bytes", None, [('sum by (topic) (kafka_log_log_size{topic!~"__.*"})', "{{topic}}")]),
    ]),
])
