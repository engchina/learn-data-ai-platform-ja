"""第41章：クラスターの中の入口に、TLS でつないでみて、暗号化の有無を調べる。Pod の中で動かす

    kubectl -n lakehouse exec -i deploy/metrics-api -- python - < labs/ch41/wire.py
"""
import socket
import ssl
import struct
import unicodedata

WAYS = [("人 → Trino", "trino", 8443), ("人 → Airflow の画面", "airflow-api-server.airflow", 8080), ("人 → Grafana の画面", "grafana.monitoring", 3000),
        ("Spark・Trino → Polaris", "polaris", 8181), ("Spark・Trino → RustFS", "rustfs-svc", 9000), ("Trino → OPA", "opa.governance", 8181),
        ("Trino・OPA → audit", "audit.governance", 8000), ("Kafka の利用者 → ブローカー", "shiosai-kafka-kafka-bootstrap.kafka", 9092),
        ("Kafka のブローカーどうし", "shiosai-kafka-kafka-bootstrap.kafka", 9091), ("Polaris → PostgreSQL", "polaris-db", 5432)]
trust_all = ssl.create_default_context()
trust_all.check_hostname, trust_all.verify_mode = False, ssl.CERT_NONE       # 有無だけを調べる。証明書は確かめない


def tls(host, port):
    try:
        s = socket.create_connection((host, port), timeout=5)
    except TimeoutError:
        return "この Pod からはつながらない"
    with s:
        s.settimeout(5)
        if port == 5432:                          # PostgreSQL は、先に「TLS にしたい」と送り、S か N を受け取る
            s.sendall(struct.pack("!ii", 8, 80877103))
            if s.recv(1) != b"S":
                return None
        try:
            with trust_all.wrap_socket(s, server_hostname=host) as t:
                return t.version()
        except (ssl.SSLError, OSError):
            return None


rows = [("経路", "ポート", "暗号化"), *((title, str(port), tls(host, port) or "なし") for title, host, port in WAYS)]
wide = lambda s: sum(2 if unicodedata.east_asian_width(c) in "WFA" else 1 for c in s)
sizes = [max(wide(r[i]) for r in rows) for i in range(3)]
for r in rows:
    print("  ".join(c + " " * (n - wide(c)) for c, n in zip(r, sizes)).rstrip())
