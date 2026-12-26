"""shiosai-a の名前空間 lakehouse を操作する、小さい共通の関数"""
import base64
import contextlib
import json
import subprocess
import time
import urllib.error
import urllib.request

K = ["kubectl", "--context", "kind-shiosai-a", "-n", "lakehouse"]


def secret(name):
    """Secret の中身を辞書で返す。なければ None"""
    p = subprocess.run([*K, "get", "secret", name, "-o", "json"], capture_output=True, text=True)
    return {k: base64.b64decode(v).decode() for k, v in json.loads(p.stdout)["data"].items()} if p.returncode == 0 else None


def save_secret(name, **values):
    """Secret を作る。値は標準入力で渡し、コマンドの引数に出さない"""
    body = {"apiVersion": "v1", "kind": "Secret", "metadata": {"name": name}, "stringData": values}
    subprocess.run([*K, "apply", "-f", "-"], input=json.dumps(body), text=True, check=True, capture_output=True)


@contextlib.contextmanager
def forward(service, port, space="lakehouse"):
    """クラスターの中の Service に、この端末からつなぐ。URL を返す"""
    p = subprocess.Popen([*K, "-n", space, "port-forward", f"svc/{service}", f":{port}"], stdout=subprocess.PIPE, text=True)
    try:
        yield "http://127.0.0.1:" + p.stdout.readline().split("127.0.0.1:")[1].split()[0]
    finally:
        p.terminate()


def http(method, url, data=None, headers=None, allow=()):
    """HTTP で送り、(状態コード, 本文) を返す。allow にない失敗なら止まる"""
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, data, headers or {}, method=method), timeout=30)
        return r.status, r.read()
    except urllib.error.HTTPError as e:
        body = e.read()
        if e.code in allow:
            return e.code, body
        raise SystemExit(f"{method} {url.split('?')[0].split('/', 3)[3]}：{e.code} {body.decode()[:300]}")
