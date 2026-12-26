"""SPEC-hdfs-care.md の「検証条件」のテスト。道具はコマンドとして動かす。"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "hdfs_care.py"
COLUMNS = ("Path Replication ModificationTime AccessTime PreferredBlockSize BlocksCount FileSize "
           "NSQUOTA DSQUOTA Permission UserName GroupName ErasureCodingPolicy").split()
SHUFFLED = COLUMNS[:1] + COLUMNS[:0:-1]                                    # Path だけは 1 列目のまま
NOW = "2026-12-25 20:00"
MB = 1024 * 1024


def file(path, size=20 * MB, used=NOW, modified=None, owner="batch", replication=3, ec="-"):
    return {"Path": path, "Replication": replication, "ModificationTime": modified or used, "AccessTime": used,
            "PreferredBlockSize": 128 * MB, "BlocksCount": 1, "FileSize": size, "NSQUOTA": 0, "DSQUOTA": 0,
            "Permission": "-rw-r--r--", "UserName": owner, "GroupName": "supergroup", "ErasureCodingPolicy": ec}


def directory(path):
    return {**file(path, size=0, used="1970-01-01 09:00", replication=0), "Permission": "drwxr-xr-x"}


class HdfsCareTest(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), f"{SCRIPT} がありません")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.list = Path(tmp.name) / "image.tsv"

    def run_tool(self, rows, *options, columns=COLUMNS):
        lines = ["\t".join(columns)] + ["\t".join(str(r[c]) for c in columns) for r in rows]
        self.list.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return self.run_file(self.list, *options)

    def run_file(self, path, *options):
        return subprocess.run([sys.executable, str(SCRIPT), str(path), "--now", NOW, *options],
                              capture_output=True, text=True, encoding="utf-8", timeout=60)

    def report(self, rows, **more):
        result = self.run_tool(rows, "--json", **more)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def many(self, folder, count, size=1000):
        return [file(f"{folder}/f{i}", size=size) for i in range(count)]

    def test_place_is_top_three_levels(self):
        old = "2026-01-01 09:00"
        rows = [directory("/a"), file("/x", used=old), file("/a/x", used=old), file("/a/b/x", used=old),
                file("/p/q/r/x", used=old), file("/p/q/r/s/t/x", used=old)]
        report = self.report(rows)
        self.assertEqual({u["place"]: u["files"] for u in report["unused"]}, {"/": 1, "/a": 1, "/a/b": 1, "/p/q/r": 2})
        self.assertEqual(report["files"], 5)

    def test_empty_and_16mb_files_are_not_small(self):
        rows = self.many("/a/b/c", 999) + self.many("/a/b/c/empty", 5, size=0) + self.many("/a/b/c/big", 5, size=16 * MB)
        self.assertEqual(self.report(rows)["small"], [])
        rows.append(file("/a/b/c/last", size=16 * MB - 1))
        self.assertEqual(self.report(rows)["small"][0]["files"], 1000)

    def test_small_places_from_1000_in_order(self):
        rows = self.many("/a/b/c", 999) + self.many("/a/b/d", 1000) + self.many("/a/b/e", 1001)
        self.assertEqual([s["place"] for s in self.report(rows)["small"]], ["/a/b/e", "/a/b/d"])

    def test_merged_count_is_rounded_up(self):
        exact = self.many("/a/b/c", 1024, size=128 * 1024)                    # ちょうど 128MB
        over = self.many("/a/b/d", 1024, size=128 * 1024) + [file("/a/b/d/x", size=1)]
        small = {s["place"]: s for s in self.report(exact + over)["small"]}
        self.assertEqual((small["/a/b/c"]["merged"], small["/a/b/c"]["bytes"]), (1, 128 * MB))
        self.assertEqual((small["/a/b/d"]["merged"], small["/a/b/d"]["bytes"]), (2, 128 * MB + 1))

    def test_disk_bytes(self):
        rows = [file("/a/x", size=100, replication=2), file("/a/z", size=600, replication=1, ec="RS-6-3-1024k")]
        self.assertEqual(self.report(rows)["disk_bytes"], 200 + (600 + 3 * 600))

    def test_disk_bytes_match_hdfs(self):
        # 右の値は、XOR-2-1-1024k の場所に置いたファイルを hdfs dfs -du で調べたもの
        for size, disk in ((1024, 2048), (1000000, 2000000), (1500000, 2548576), (2097152, 3145728),
                           (3000000, 4951424), (281830028, 423150872)):
            with self.subTest(size=size):
                self.assertEqual(self.report([file("/a/x", size=size, ec="XOR-2-1-1024k")])["disk_bytes"], disk)

    def test_unused_boundary(self):
        rows = [file("/a/b/exact", used="2026-09-26 20:00"), file("/a/c/newer", used="2026-09-26 20:01"),
                file("/a/d/written", used="2026-01-01 09:00", modified="2026-12-01 09:00")]
        unused = self.report(rows)["unused"]
        self.assertEqual([(u["place"], u["last_used"]) for u in unused], [("/a/b", "2026-09-26 20:00")])

    def test_unused_order_and_owner(self):
        old = "2026-01-01 09:00"
        rows = [file("/a/b/1", size=10, used=old), file("/a/c/1", size=20, used=old, owner="zoe"),
                file("/a/c/2", size=20, used=old, owner="ann")]
        self.assertEqual([(u["place"], u["owner"], u["disk_bytes"]) for u in self.report(rows)["unused"]],
                         [("/a/c", "ann", 120), ("/a/b", "batch", 30)])

    def test_used_place_below_hides_the_upper_place(self):
        old = "2026-01-01 09:00"
        rows = [file("/a/b/x", used=old), file("/a/b/c/x"), file("/a/bb/x", used=old), file("/a/bb-new/x")]
        self.assertEqual([u["place"] for u in self.report(rows)["unused"]], ["/a/bb"])

    def test_columns_are_found_by_name(self):
        rows = [file("/a/b/x", used="2026-01-01 09:00")]
        self.assertEqual(self.report(rows, columns=SHUFFLED), self.report(rows))

    def test_bad_input(self):
        missing = [c for c in COLUMNS if c != "AccessTime"]
        for result in (self.run_file(self.list.parent / "none.tsv"), self.run_tool([file("/a/x")], columns=missing),
                       self.run_tool([file("/a/x")], columns=COLUMNS[1:] + COLUMNS[:1])):
            self.assertEqual((result.returncode, result.stdout), (2, ""))
            self.assertTrue(result.stderr.strip())
            self.assertNotIn("Traceback", result.stderr)

    def test_text_report(self):
        rows = self.many("/a/b/c", 1000) + [file("/old/data/x", used="2026-01-01 09:00", owner="ann")]
        result = self.run_tool(rows)
        self.assertEqual(result.returncode, 0, result.stderr)
        for word in ("/a/b/c", "batch", "/old/data", "ann"):
            self.assertIn(word, result.stdout)
        self.assertNotRegex(result.stdout, r"-rm|-skipTrash|hdfs dfs")

    def test_tab_and_newline_in_names(self):
        old = "2026-01-01 09:00"
        rows = [file("/a/b/c/tab\tname", used=old), file("/a/b/c/new\nline", used=old), file("/a/b/c/two\n\nlines\t", used=old),
                file("/x\ty/z/plain", used=old)]
        report = self.report(rows)
        self.assertEqual({u["place"]: u["files"] for u in report["unused"]}, {"/a/b/c": 3, "/x\ty/z": 1})
        self.assertIn("/x?y/z", self.run_tool(rows).stdout)
        self.assertEqual(self.report(rows, columns=SHUFFLED), report)

    def test_cut_off_list(self):
        self.run_tool([file("/a/b/x"), file("/a/b/y")])
        self.list.write_text(self.list.read_text(encoding="utf-8")[:-60], encoding="utf-8")
        result = self.run_file(self.list, "--json")
        self.assertEqual((result.returncode, result.stdout), (2, ""))
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
