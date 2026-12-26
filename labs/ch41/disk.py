"""第41章：保存の場所にあるファイルを、認証も鍵も使わずに読めるかを調べる。中身の値は、表示しない

    labs/metrics/py.sh labs/ch41/disk.py
"""
import subprocess
import tempfile
from pathlib import Path

import duckdb

K = ["kubectl", "--context", "kind-shiosai-a"]
run = lambda *a: subprocess.run([*K, *a], capture_output=True, check=True).stdout

# RustFS は、一つのファイルを、part.1 という名前で置く。始めの 32 バイトは、壊れていないかを調べる値
box = ["-n", "lakehouse", "exec", "deploy/rustfs", "-c", "rustfs", "--"]
found = run(*box, "sh", "-c", "find /data/shiosai-lake/warehouse/internal/users/data -name part.1").decode().split()
with tempfile.TemporaryDirectory() as d:
    for i, path in enumerate(found):
        Path(d, f"{i}.parquet").write_bytes(run(*box, "cat", path)[32:])
    seen = duckdb.sql(f"SELECT count(*), count(name), count(email) FROM '{d}/*.parquet'").fetchall()[0]
print(f"RustFS のディスク：internal.users の {seen[0]:,} 行を、鍵なしで読めました（氏名 {seen[1]:,}、メール {seen[2]:,}）")

# Secret は、etcd に入る。暗号化してあれば、始めが k8s:enc: になる
pki = "/etc/kubernetes/pki/etcd"
raw = run("-n", "kube-system", "exec", "etcd-shiosai-a-control-plane", "--", "etcdctl", "--endpoints=https://127.0.0.1:2379", f"--cacert={pki}/ca.crt",
          f"--cert={pki}/server.crt", f"--key={pki}/server.key", "get", "/registry/secrets/lakehouse/trino-users", "--print-value-only")
print("etcd の Secret trino-users：" + ("暗号化してあります" if raw.startswith(b"k8s:enc:") else "暗号化してありません"))
