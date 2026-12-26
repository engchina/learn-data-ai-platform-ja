"""SPEC.md の「検証条件」のテスト。道具はコマンドとして動かす。"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "logcheck.py"
BASE_TIME = "2026-09-01 00:00:00.000"


def line(event_id, arrived_at, event_time=BASE_TIME):
    return json.dumps(
        {"event_id": event_id, "event_time": event_time, "arrived_at": arrived_at}
    )


class LogcheckTest(unittest.TestCase):
    def setUp(self):
        # 道具がないと python3 自身が終了コード 2 を返し、条件 6 が通ってしまう
        self.assertTrue(SCRIPT.is_file(), f"{SCRIPT} がありません")
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, name, *lines):
        (self.dir / name).write_text(
            "".join(text + "\n" for text in lines), encoding="utf-8"
        )

    def run_tool(self, directory):
        return subprocess.run(
            [sys.executable, str(SCRIPT), str(directory)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )

    def assert_result(self, returncode, **expected):
        result = self.run_tool(self.dir)
        self.assertEqual(result.returncode, returncode, result.stderr)
        # 標準出力の全体が、一つの JSON であること
        self.assertEqual(json.loads(result.stdout), expected)

    def test_normal_log_reports_six_values(self):
        self.write(
            "2026-09-01.jsonl",
            line("a", "2026-09-01 00:00:00.100"),
            line("b", "2026-09-01 00:01:30.500"),
            line("a", "2026-09-01 00:00:00.100"),
        )
        self.write("2026-09-02.jsonl", line("c", "2026-09-01 00:00:02.000"))
        self.assert_result(
            0,
            lines=4,
            broken=0,
            events=3,
            duplicates=1,
            late=1,
            max_delay_ms=90500,
        )

    def test_duplicate_across_files_uses_first_read_line(self):
        # 名前の順に読むことを確かめるため、後の名前のファイルを先に作る
        self.write(
            "2026-09-02.jsonl",
            line("fast_first", "2026-09-01 00:05:00.000"),
            line("late_first", "2026-09-01 00:00:00.010"),
        )
        self.write(
            "2026-09-01.jsonl",
            line("fast_first", "2026-09-01 00:00:01.000"),
            line("late_first", "2026-09-01 00:02:00.000"),
        )
        self.assert_result(
            0,
            lines=4,
            broken=0,
            events=2,
            duplicates=2,
            late=1,
            max_delay_ms=120000,
        )

    def test_late_threshold_is_60000_ms(self):
        self.write(
            "a.jsonl",
            line("under", "2026-09-01 00:00:59.999"),
            line("exact", "2026-09-01 00:01:00.000"),
        )
        self.assert_result(
            0,
            lines=2,
            broken=0,
            events=2,
            duplicates=0,
            late=1,
            max_delay_ms=60000,
        )

    def test_broken_lines_are_counted_and_reading_continues(self):
        arrived = "2026-09-01 00:00:01.000"
        self.write(
            "2026-09-01.jsonl",
            "{not json",
            json.dumps({"event_time": BASE_TIME, "arrived_at": arrived}),
            json.dumps({"event_id": "no_time", "arrived_at": arrived}),
            json.dumps({"event_id": "no_arrival", "event_time": BASE_TIME}),
            line("a", arrived),
        )
        self.write("2026-09-02.jsonl", line("b", "2026-09-01 00:01:10.000"))
        self.assert_result(
            1,
            lines=6,
            broken=4,
            events=2,
            duplicates=0,
            late=1,
            max_delay_ms=70000,
        )

    def test_empty_lines_are_not_counted(self):
        self.write(
            "a.jsonl",
            "",
            line("a", "2026-09-01 00:00:01.000"),
            "",
            "",
            line("b", "2026-09-01 00:00:02.000"),
            "",
        )
        self.assert_result(
            0,
            lines=2,
            broken=0,
            events=2,
            duplicates=0,
            late=0,
            max_delay_ms=2000,
        )

    def test_missing_directory_exits_2_without_stdout(self):
        result = self.run_tool(self.dir / "missing")
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")

    def test_whitespace_only_lines_are_not_counted(self):
        self.write(
            "a.jsonl",
            " ",
            line("a", "2026-09-01 00:00:01.000"),
            "\t",
            "  \t  ",
        )
        self.assert_result(
            0,
            lines=1,
            broken=0,
            events=1,
            duplicates=0,
            late=0,
            max_delay_ms=1000,
        )

    def test_non_objects_nulls_and_bad_times_are_broken(self):
        arrived = "2026-09-01 00:00:01.000"
        bad_times = (
            "2026-09-01T00:00:01.000",
            "2026-09-01 00:00:01",
            "2026/09/01 00:00:01.000",
            "2026-09-01 00:00:01.000+09:00",
            "",
            1788188401000,
        )
        cases = {
            # 配列と文字列は、項目の名前を含んでいてもオブジェクトではない
            "array": '["event_id", "event_time", "arrived_at"]',
            "string": '"event_id event_time arrived_at"',
            "number": "1",
            "boolean": "true",
            "null": "null",
            "null event_id": line(None, arrived),
            "null event_time": line("x", arrived, event_time=None),
            "null arrived_at": line("x", None),
        }
        for value in bad_times:
            cases[f"event_time={value!r}"] = line("x", arrived, event_time=value)
            cases[f"arrived_at={value!r}"] = line("x", value)

        # どの形で失敗したかが分かるように、一つずつ確かめる
        for name, text in cases.items():
            with self.subTest(name):
                self.write("a.jsonl", text, line("ok", arrived))
                self.assert_result(
                    1,
                    lines=2,
                    broken=1,
                    events=1,
                    duplicates=0,
                    late=0,
                    max_delay_ms=1000,
                )

    def test_arrival_before_event_gives_zero_max_delay(self):
        self.write("a.jsonl", line("a", "2026-08-31 23:59:59.000"))
        self.assert_result(
            0,
            lines=1,
            broken=0,
            events=1,
            duplicates=0,
            late=0,
            max_delay_ms=0,
        )


if __name__ == "__main__":
    unittest.main()
