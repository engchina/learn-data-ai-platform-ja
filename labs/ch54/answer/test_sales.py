import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import sales

ORDERS = """order_id,seller_id,total_amount,status,ordered_at
1,7,1000,paid,2026-10-14 00:30:00.000
2,7,2000,paid,2026-10-14 12:00:00.000
3,7,4000,cancelled,2026-10-14 13:00:00.000
"""


class SalesTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        shutil.copy(sales.__file__, self.d / "sales.py")
        self.put("orders.csv", ORDERS)
        self.put("sellers.csv", "seller_id,name\n7,みなと商店\n")
        self.put("send.sh", "#!/usr/bin/env bash\nexit 0\n")

    def put(self, name, text):
        (self.d / name).write_text(text, encoding="utf-8")
        (self.d / name).chmod(0o755)

    def run_sales(self):
        return subprocess.run(
            [sys.executable, "sales.py", "orders.csv", "--db", "sales.db",
             "--sellers", "sellers.csv", "--out", "report.csv"],
            cwd=self.d, capture_output=True).returncode

    def test_read(self):
        self.assertEqual(sales.read(self.d / "orders.csv"),
                         ({("2026-10-14", 7): (2, 3000)}, []))

    def test_broken_line(self):
        self.put("orders.csv", ORDERS + "4,,500,paid,2026-10-14 14:00:00.000\n")
        self.assertEqual(sales.read(self.d / "orders.csv")[1], [5])
        self.assertNotEqual(self.run_sales(), 0)

    def test_run_twice(self):
        """二回動かしても、件数と金額が変わらない"""
        self.assertEqual([self.run_sales(), self.run_sales()], [0, 0])
        db = sqlite3.connect(self.d / "sales.db")
        self.addCleanup(db.close)
        self.assertEqual(db.execute("SELECT * FROM daily_sales").fetchall(),
                         [("2026-10-14", 7, 2, 3000)])

    def test_send_failure(self):
        self.put("send.sh", "#!/usr/bin/env bash\nexit 1\n")
        self.assertNotEqual(self.run_sales(), 0)


if __name__ == "__main__":
    unittest.main()
