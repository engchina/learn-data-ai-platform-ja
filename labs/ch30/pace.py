"""第30章：標準入力の行を、決めた速さで流す（pace.py <1 秒の行数>）"""
import sys
import time

rate = int(sys.argv[1])
start = time.time()
for n, line in enumerate(sys.stdin, 1):
    sys.stdout.write(line)
    if n % (rate // 10) == 0:
        sys.stdout.flush()
        time.sleep(max(0, start + n / rate - time.time()))
