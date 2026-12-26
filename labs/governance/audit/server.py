"""監査の記録を受け取り、一行の JSON にして、日ごとのファイルの後ろに足す

    POST /trino   Trino から。終わった問い合わせが、どの表のどの列を読んだか
    POST /logs    OPA から。どの列を隠すと判断したか、どんな目的を名乗っていたか

SQL の文は、氏名などの値を含むことがあるので、残さない。
"""
import gzip
import json
import os
import re
import signal
import sys
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

FOLDER = Path(os.environ.get("AUDIT_DIR", "/audit"))
JAPAN = timezone(timedelta(hours=9))


def refused(message):
    """断ったときの文から、しようとしたことと、表の名前だけを残す"""
    found = re.search(r"Cannot (.+?)(?: columns \[.*\] in)? table(?: or view)? \w+\.(\S+)", message)
    return " ".join(found.groups()) if found else message


def query(event):
    """Trino の知らせから、残す項目を選ぶ"""
    about, failure = event["metadata"], event.get("failureInfo") or {}
    error = (failure.get("errorCode") or {}).get("name")
    return {"kind": "query", "query_id": about["queryId"], "who": event["context"]["user"], "error": error,
            "refused": refused(failure["failureMessage"]) if error == "PERMISSION_DENIED" else None,
            "row_count": event["statistics"]["outputRows"],
            "read_columns": sorted(f"{t['schema']}.{t['table']}.{c['column']}" for t in about.get("tables") or [] for c in t.get("columns") or [])}


def decision(entry):
    """OPA の判断のうち、列を隠すかどうかを決めたもの"""
    if not entry.get("path", "").endswith("batchColumnMasks"):
        return None
    context = entry["input"]["context"]
    fields = [r["column"] for r in entry["input"]["action"]["filterResources"]]
    hidden = [fields[m["index"]] for m in entry.get("result") or []]
    return {"kind": "decision", "query_id": context["queryId"], "who": context["identity"]["user"],
            "purpose": (context["identity"].get("extraCredentials") or {}).get("purpose"),
            "hidden": sorted(f"{c['schemaName']}.{c['tableName']}.{c['columnName']}" for c in hidden if "$" not in c["columnName"])}


class Server(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        body = json.loads(gzip.decompress(body) if self.headers.get("Content-Encoding") == "gzip" else body)
        lines = [query(body)] if self.path == "/trino" else [d for e in body if (d := decision(e))]
        now = datetime.now(JAPAN)
        with open(FOLDER / f"{now:%Y-%m-%d}.jsonl", "a") as f:
            for line in lines:
                f.write(json.dumps({"ts": f"{now:%Y-%m-%d %H:%M:%S}"} | line, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())             # 受け取ったと答える前に、必ず残す
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *_):
        pass


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, lambda *_: sys.exit())
    ThreadingHTTPServer(("", 8000), Server).serve_forever()
