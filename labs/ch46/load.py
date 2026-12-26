#!/usr/bin/env python3
"""同時の利用者を増やしながら説明文を頼み、待ち時間と処理量を測る。

    python3 labs/ch46/load.py base 1 4 16             # 名前と、同時の利用者の数
    python3 labs/ch46/load.py short 16 --max-tokens 64

利用者は、応答を最後まで受け取ると、すぐ次を頼む。最初の 5 秒は捨て、続く 30 秒（--seconds）を測る。
結果は、段階ごとに .lab/ch46/<名前>-<利用者>.json へ残す。同じ名前の結果があれば飛ばすので、
途中で止まっても、同じコマンドで続きから測れる。測り直すときは --again を付ける。
"""
import argparse
import http.client
import json
import os
import random
import re
import subprocess
import threading
import time
import urllib.request
from pathlib import Path

from prompts import listings, prompt

ROOT = Path(__file__).resolve().parents[2]
WARM, REST = 5, 5            # 測る前に捨てる時間と、次の段階までの休み（秒）
SMI = "/usr/lib/wsl/lib/nvidia-smi"
# Qwen3 の説明にある、考える過程を出さないときの値
SAMPLING = {"temperature": 0.7, "top_p": 0.8, "top_k": 20}


def counters():
    """vLLM の /metrics から、測り始めからの合計を読む。"""
    text = urllib.request.urlopen("http://localhost:8046/metrics").read().decode()
    names = ("prompt_tokens", "generation_tokens", "prefix_cache_queries", "prefix_cache_hits", "num_preemptions")
    return {n: float(re.search(rf"^vllm:{n}_total{{.*?}} (\S+)$", text, re.M)[1]) for n in names}


def watts():
    """いまの GPU の電力。"""
    out = subprocess.run([SMI, "--query-gpu=power.draw", "--format=csv,noheader,nounits"], capture_output=True, text=True)
    return float(out.stdout)


def save(path, result):
    """途中で端末が止まっても壊れたファイルが残らないように、ディスクまで書いてから名前を変える。"""
    part = path.with_suffix(".part")
    with part.open("w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False)
        f.flush()
        os.fsync(f.fileno())
    part.rename(path)
    folder = os.open(path.parent, os.O_RDONLY)
    os.fsync(folder)
    os.close(folder)


def ask(conn, row, max_tokens, few=False):
    """一件を頼み、文字の断片が届いた時刻を記録する。"""
    body = {"model": "writer", "messages": [{"role": "user", "content": prompt(row, few)}], "max_tokens": max_tokens,
            "stream": True, "stream_options": {"include_usage": True}, **SAMPLING}
    start, times, text = time.perf_counter(), [], ""
    conn.request("POST", "/v1/chat/completions", json.dumps(body), {"Content-Type": "application/json"})
    response = conn.getresponse()
    for line in response:
        if not line.startswith(b"data: {"):
            continue
        chunk = json.loads(line[6:])
        if "error" in chunk:
            raise RuntimeError(chunk["error"])
        if chunk.get("usage"):
            tokens = chunk["usage"]
        for choice in chunk["choices"]:
            if choice["delta"].get("content"):
                times.append(time.perf_counter())
                text += choice["delta"]["content"]
            finish = choice["finish_reason"] or None
    n = tokens["completion_tokens"]
    return {"at": start, "ttft": times[0] - start, "tpot": (times[-1] - times[0]) / max(n - 1, 1), "total": times[-1] - start,
            "gaps": [b - a for a, b in zip(times, times[1:])], "input": tokens["prompt_tokens"], "output": n,
            "finish": finish, "title": row["title"], "category": row["category"], "text": text}


def run(users, max_tokens, seconds):
    rows = listings(6000)
    random.Random(users).shuffle(rows)         # どの設定でも、同じ人数なら同じ出品を頼む
    queue, done, errors, stop = iter(rows), [], [], threading.Event()

    def user():
        conn = http.client.HTTPConnection("localhost", 8046, timeout=300)
        try:
            while not stop.is_set():
                done.append(ask(conn, next(queue), max_tokens))
        except Exception as e:
            errors.append(repr(e))

    threads = [threading.Thread(target=user) for _ in range(users)]
    for t in threads:
        t.start()
    time.sleep(WARM)
    begin, before = time.perf_counter(), counters()
    power = []
    for _ in range(3):                         # 測る間に 3 回、電力を見る
        time.sleep(seconds / 6)
        power.append(watts())
        time.sleep(max(0, begin + seconds * len(power) / 3 - time.perf_counter()))
    after, end = counters(), time.perf_counter()
    stop.set()
    for t in threads:
        t.join()
    if errors:
        raise SystemExit(f"失敗 {len(errors)} 件：{errors[0]}")
    return {"users": users, "max_tokens": max_tokens, "seconds": end - begin, "watts": sum(power) / 3,
            "server": {k: after[k] - before[k] for k in after}, "requests": [r for r in done if begin <= r["at"] < end]}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("name")
    p.add_argument("users", type=int, nargs="+")
    p.add_argument("--max-tokens", type=int, default=256)
    p.add_argument("--seconds", type=int, default=30)
    p.add_argument("--again", action="store_true")
    a = p.parse_args()
    out = ROOT / ".lab/ch46"
    out.mkdir(parents=True, exist_ok=True)
    for users in a.users:
        path = out / f"{a.name}-{users}.json"
        if path.exists() and not a.again:
            print(f"{path.stem}：結果があるので飛ばす", flush=True)
            continue
        print(f"{path.stem}：測っている", flush=True)
        result = run(users, a.max_tokens, a.seconds)
        save(path, result)
        print(f"{path.stem}：{len(result['requests'])} 件", flush=True)
        time.sleep(REST)
