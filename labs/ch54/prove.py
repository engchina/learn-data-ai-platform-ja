#!/usr/bin/env python3
"""第54章：売上を送る道具を本当に動かし、八つの場面で、期待どおりかを見る

    python3 labs/ch54/prove.py <sales.py のあるディレクトリー>

元のディレクトリーは変えない。写しを作り、send.sh を記録用のものに替えて動かす。
"""
import csv
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data/out"
DAY, TOKEN = "2026-10-14", "himitsu-no-token"
# 送る代わりに、ほかの利用者が ps で見る「コマンドの引数」を記録する
SPY = '#!/usr/bin/env bash\nps -ww -o args= -p $$ > "$(dirname "$0")/seen.txt"\nexit "${SPY_EXIT:-0}"\n'
ng = 0


def show(ok, title, seen):
    global ng
    ng += not ok
    print(f"{'OK' if ok else 'NG'}  {title}\n      {seen}")


def run(d, orders=None, scale="small", db="sales.db", **env):
    orders = orders or DATA / scale / f"orders/{DAY}.csv"
    cmd = [sys.executable, "sales.py", orders, "--db", db, "--sellers", DATA / scale / "sellers.csv", "--out", "report.csv"]
    return subprocess.run(list(map(str, cmd)), cwd=d, capture_output=True, text=True,
                          env={**os.environ, "SEND_TOKEN": TOKEN, **env}, umask=0o022)


def query(d, sql, db="sales.db"):
    con = sqlite3.connect(d / db)
    try:
        return con.execute(sql).fetchall()
    finally:
        con.close()


def amount(d, db="sales.db"):
    return query(d, "SELECT coalesce(sum(amount), 0) FROM daily_sales", db)[0][0]


def main():
    src = Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as t:
        d = Path(t) / "copy"
        shutil.copytree(src, d, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.db", "outbox"))
        (d / "send.sh").write_text(SPY)
        (d / "send.sh").chmod(0o755)
        with open(DATA / f"small/orders/{DAY}.csv", encoding="utf-8") as f:
            want = sum(int(r["total_amount"]) for r in csv.DictReader(f) if r["status"] == "paid")

        first = run(d)
        if first.returncode:
            sys.exit(f"動きません：{first.stderr.strip().splitlines()[-1]}")
        got = dict(query(d, "SELECT day, sum(amount) FROM daily_sales GROUP BY day"))
        show(got == {DAY: want}, "日ごとに分けた金額", "、".join(f"{k[5:]} に {v:,}" for k, v in sorted(got.items())) + f"（本来は 10-14 に {want:,}）")

        seen = (d / "seen.txt").read_text()
        show(TOKEN not in seen, "ほかの利用者が ps で見る引数", "トークンが見える" if TOKEN in seen else "トークンは見えない")
        mode = (d / "report.csv").stat().st_mode & 0o777
        show(not mode & 0o022, "送る CSV の権限", f"{mode:o}" + ("（だれでも書き換えられる）" if mode & 2 else ""))

        # 最後に入る店の行で、わざと失敗させる。引き金を外して、もう一度動かす
        run(d, db="again.db")
        last = query(d, "SELECT seller_id FROM daily_sales ORDER BY rowid DESC LIMIT 1", "again.db")[0][0]
        con = sqlite3.connect(d / "again.db")
        con.executescript(f"""DELETE FROM daily_sales; CREATE TRIGGER stop BEFORE INSERT ON daily_sales
            WHEN NEW.seller_id = {last} BEGIN SELECT RAISE(ABORT, 'stop'); END;""")
        stopped = run(d, db="again.db").returncode
        half = amount(d, "again.db")
        con.executescript("DROP TRIGGER stop")
        con.close()
        run(d, db="again.db")
        total = amount(d, "again.db")
        show(stopped != 0 and total == want, "途中で止めて、やり直す", f"止まった時点 {half:,} → やり直した後 {total:,}（本来は {want:,}）")

        bad = run(d, DATA / f"small/broken/orders-{DAY}.csv", db="bad.db")
        silent = bad.returncode == 0 and not bad.stderr.strip()
        show(not silent, "店の番号が空の行が 2 行", f"終了コード {bad.returncode}、" + ("何も知らせない" if silent else "知らせる"))
        fail = run(d, db="fail.db", SPY_EXIT="1")
        show(fail.returncode != 0, "送るのに失敗", f"終了コード {fail.returncode}、最後の表示「{(fail.stdout.strip().splitlines() or [''])[-1]}」")

        began = time.time()
        run(d, scale="medium", db="medium.db")
        took = time.time() - began
        show(took < 3, "注文が 50 倍の 1 日分", f"{took:.1f} 秒")

        code = (d / "sales.py").read_text(encoding="utf-8")
        (d / "sales.py").write_text(code.replace('"paid"', '"cancelled"').replace("'paid'", "'cancelled'"), encoding="utf-8")
        changed = (d / "sales.py").read_text(encoding="utf-8") != code
        tests = subprocess.run([sys.executable, "-m", "unittest"], cwd=d, capture_output=True, text=True).returncode
        show(changed and tests != 0, "取消しを数えるようにわざと壊したときの、テスト", "落ちる" if tests else "通ってしまう")
    sys.exit(1 if ng else 0)


if __name__ == "__main__":
    main()
