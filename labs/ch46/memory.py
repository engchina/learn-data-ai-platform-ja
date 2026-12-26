#!/usr/bin/env python3
"""vLLM のログから、GPU のメモリーの内訳を読む。"""
import re
import subprocess

SMI = "/usr/lib/wsl/lib/nvidia-smi"


def log(pattern, text):
    return float(re.search(pattern, text)[1].replace(",", ""))


text = subprocess.run(["docker", "logs", "shiosai-ch46-vllm"], capture_output=True, text=True)
text = text.stdout + text.stderr
smi = subprocess.run([SMI, "--query-gpu=memory.total,memory.used", "--format=csv,noheader,nounits"], capture_output=True, text=True).stdout
total, used = (int(x) / 1024 for x in smi.split(","))
start = log(r"Free memory on device \(([\d.]+)/", text)
weights = log(r"Model loading took ([\d.]+) GiB", text)
graph = log(r"and ([\d.]+) GiB for CUDAGraph", text)
other = log(r"Actual usage is ([\d.]+) GiB for consumed", text) - weights
kv = log(r"Extended KV cache to \d+ blocks \(([\d.]+) GiB", text)
tokens = log(r"GPU KV cache size: ([\d,]+) tokens", text)
print(f"GPU のメモリー                 {total:5.2f} GiB")
print(f"  Windows などが先に使っていた {total - start:5.2f} GiB")
print(f"  モデルの重み                 {weights:5.2f} GiB")
print(f"  KV キャッシュ                {kv:5.2f} GiB（{tokens:,.0f} トークン分）")
print(f"  CUDA の準備                  {graph + other:5.2f} GiB")
print(f"  計算の途中の値と余裕         {start - weights - kv - graph - other:5.2f} GiB")
