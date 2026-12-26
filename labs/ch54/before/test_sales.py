import os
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


if __name__ == "__main__":
    unittest.main()
