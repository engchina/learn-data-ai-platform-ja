import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest

import sales

ORDERS = """order_id,seller_id,total_amount,status,ordered_at
1,7,1000,paid,2026-10-14 00:30:00.000
2,7,2000,paid,2026-10-14 12:00:00.000
3,7,4000,cancelled,2026-10-14 13:00:00.000
"""


class ReadTest(unittest.TestCase):
    def test_read(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "orders.csv")
            with open(path, "w", encoding="utf-8") as f:
                f.write(ORDERS)
            got = sales.read(path)
        self.assertEqual(got, {("2026-10-14", 7): (2, 3000)})

SELLERS = """seller_id,name,kind,prefecture,registered_on,sold_count
7,"みなと商店, 本店",shop,神奈川県,2024-01-01,10
8,はまべ堂,shop,千葉県,2024-02-01,5
"""

MORE_ORDERS = """4,8,5000,paid,2026-10-14 14:00:00.000
5,9,100,paid,2026-10-14 15:00:00.000
"""

HERE = os.path.dirname(os.path.abspath(__file__))


class CommandTest(unittest.TestCase):
    """コマンド全体。outbox/ が汚れないように、一時の場所に写して動かす"""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = tmp.name
        for name in ("sales.py", "send.sh"):
            shutil.copy(os.path.join(HERE, name), self.d)
        for name, text in (("orders.csv", ORDERS + MORE_ORDERS),
                           ("sellers.csv", SELLERS)):
            with open(os.path.join(self.d, name), "w", encoding="utf-8") as f:
                f.write(text)

    def run_sales(self, token):
        env = {k: v for k, v in os.environ.items() if k != "SEND_TOKEN"}
        if token:
            env["SEND_TOKEN"] = token
        return subprocess.run(
            [sys.executable, "sales.py", "orders.csv", "--db", "s.db",
             "--sellers", "sellers.csv", "--out", "report.csv"],
            cwd=self.d, env=env, capture_output=True, text=True,
            encoding="utf-8")

    def test_send(self):
        # 二回動かしても、表の行は増えない
        for _ in range(2):
            got = self.run_sales("dummy-token")
            self.assertEqual(got.returncode, 0, got.stderr)
        with open(os.path.join(self.d, "outbox", "report.csv"),
                  encoding="utf-8") as f:
            self.assertEqual(f.read().splitlines(), [
                "day,seller_id,name,orders,amount",
                "2026-10-14,8,はまべ堂,1,5000",
                '2026-10-14,7,"みなと商店, 本店",2,3000',
                "2026-10-14,9,,1,100",
            ])
        self.assertIn("[9]", got.stderr)
        self.assertNotIn("dummy-token", got.stdout + got.stderr)
        db = sqlite3.connect(os.path.join(self.d, "s.db"))
        self.addCleanup(db.close)
        self.assertEqual(
            db.execute("SELECT COUNT(*) FROM daily_sales").fetchone()[0], 3)

    def test_no_token(self):
        got = self.run_sales(None)
        self.assertNotEqual(got.returncode, 0)
        self.assertIn("SEND_TOKEN", got.stderr)
        for name in ("s.db", "report.csv", "outbox"):
            self.assertFalse(os.path.exists(os.path.join(self.d, name)), name)

    def test_send_failure(self):
        with open(os.path.join(self.d, "send.sh"), "w") as f:
            f.write("#!/usr/bin/env bash\nexit 1\n")
        got = self.run_sales("dummy-token")
        self.assertNotEqual(got.returncode, 0)
        self.assertIn("送れませんでした", got.stderr)


if __name__ == "__main__":
    unittest.main()
