#!/usr/bin/env python3
"""第10章：エグゼキューターの GC の記録（-Xlog:gc）を YARN のログから集めて数える

    labs/ch10/gc.py <アプリケーション ID>
"""
import re
import subprocess
import sys

log = subprocess.run(["docker", "exec", "shiosai-client", "yarn", "logs", "-applicationId", sys.argv[1], "-log_files", "stdout"],
                     capture_output=True, text=True).stdout
for part in log.split("Container: ")[1:]:
    pauses = [(m[1], int(m[2]), int(m[3]), int(m[4]), float(m[5])) for m in
              re.finditer(r"Pause (\w+(?: \((?:Normal|Mixed|Concurrent Start|Prepare Mixed)\))?).*? (\d+)M->(\d+)M\((\d+)M\) ([\d.]+)ms", part)]
    if not pauses:
        continue
    longest = max(pauses, key=lambda p: p[4])
    print(f"{part.split()[0][-6:]}  止まった回数 {len(pauses):>3}  合計 {sum(p[4] for p in pauses) / 1000:.2f} 秒  "
          f"最長 {longest[4]:.0f} ミリ秒  ヒープ 最大 {max(p[1] for p in pauses):>4}MB")
