#!/usr/bin/env python3
"""第10章：フレームグラフの元の記録を、処理の種類ごとに足し合わせる

    labs/ch10/flame.py <段階> [<段階> ...]
"""
import sys

# 上から順に調べ、最初に当てはまった種類に数える
KINDS = [("JIT（動かしながらの機械語への翻訳）", ("C2Compiler", "Compiler::compile", "CompileBroker")),
         ("GC", ("G1", "GCTask", "WorkerThread")),
         ("JSON を読む", ("JacksonParser", "TextInputJsonDataSource")),
         ("Parquet を読む", ("VectorizedParquetRecordReader", "ParquetFileReader")),
         ("並べ替えとスピル", ("UnsafeExternalSorter", "UnsafeExternalRowSorter", "UnsafeInMemorySorter")),
         ("シャッフルの書き込み", ("ShuffleWriteProcessor",)),
         ("Parquet を書く", ("ParquetOutputWriter",))]
stages = sys.argv[1:]
shares = {}
for stage in stages:
    count = dict.fromkeys([k for k, _ in KINDS] + ["そのほか"], 0)
    for line in open(f".lab/ch10/flame-{stage}.collapsed", encoding="utf-8"):
        stack, n = line.rsplit(" ", 1)
        kind = next((k for k, words in KINDS if any(w in stack for w in words)), "そのほか")
        count[kind] += int(n)
    shares[stage] = {k: v / sum(count.values()) for k, v in count.items()}
print("  ".join(f"段階 {s}" for s in stages) + "   処理")
for kind in shares[stages[0]]:
    print("  ".join(f"{shares[s][kind]:>6.1%}" for s in stages) + f"   {kind}")
