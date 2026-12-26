"""256MiB の置き場所に、書き続ける（第50章）。はじめは 1 秒に 200KiB、5 分後から 500KiB。空きを、指標で出す"""
import http.server
import shutil
import threading
import time

start, full = time.time(), None


class Metrics(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        disk = shutil.disk_usage("/spool")
        body = (f"spool_free_bytes {disk.free}\nspool_size_bytes {disk.total}\n"
                + (f"spool_full_timestamp_seconds {full}\n" if full else ""))
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; version=0.0.4")
        self.end_headers()
        self.wfile.write(body.encode())

    def log_message(self, *args):
        pass


threading.Thread(target=http.server.HTTPServer(("", 8000), Metrics).serve_forever, daemon=True).start()
with open("/spool/log", "ab", buffering=0) as out:
    while True:
        rate = 200 if time.time() - start < 300 else 500
        try:
            out.write(b"x" * rate * 1024)
        except OSError as e:
            full = full or time.time()
            print("書けません：", e)
            time.sleep(30)
        time.sleep(1)
