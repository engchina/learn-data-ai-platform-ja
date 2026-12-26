"""イベントのログを読み、行数・重複・遅れ・壊れた行を数える。仕様は SPEC.md。"""

import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

LATE_MS = 60_000
# strptime だけでは桁の足りない時刻も通るので、形は正規表現で確かめる
TIME_SHAPE = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3}", re.ASCII)


def parse_time(value):
    if not isinstance(value, str) or not TIME_SHAPE.fullmatch(value):
        raise ValueError(f"時刻の形が違います: {value!r}")
    return datetime.strptime(value, "%Y-%m-%d %H:%M:%S.%f")


def parse_record(text):
    """1 行から (event_id のキー, 届くまでのミリ秒) を返す。壊れた行は例外。"""
    record = json.loads(text)
    if not isinstance(record, dict) or record.get("event_id") is None:
        raise ValueError("オブジェクトでないか、event_id がありません")
    event_time = parse_time(record.get("event_time"))
    arrived_at = parse_time(record.get("arrived_at"))
    # JSON の表記をキーにして、1 と true と "1" を別の種類にする
    key = json.dumps(record["event_id"], sort_keys=True)
    return key, (arrived_at - event_time) // timedelta(milliseconds=1)


def check(paths):
    lines = broken = 0
    delays = {}  # event_id のキー -> 先に読んだ行の、届くまでのミリ秒
    for path in paths:
        with path.open("rb") as file:
            for raw in file:
                try:
                    text = raw.decode("utf-8")
                    if not text.strip():
                        continue
                    lines += 1
                    key, delay = parse_record(text)
                except UnicodeDecodeError:
                    lines += 1
                    broken += 1
                except (ValueError, RecursionError):
                    broken += 1
                else:
                    delays.setdefault(key, delay)
    return {
        "lines": lines,
        "broken": broken,
        "events": len(delays),
        "duplicates": lines - broken - len(delays),
        "late": sum(delay >= LATE_MS for delay in delays.values()),
        "max_delay_ms": max(0, max(delays.values(), default=0)),
    }


def main(argv):
    if len(argv) != 1:
        print("使い方: python3 logcheck.py <ディレクトリ>", file=sys.stderr)
        return 2
    directory = Path(argv[0])
    if not directory.is_dir():
        print(f"ディレクトリがありません: {directory}", file=sys.stderr)
        return 2
    paths = sorted(path for path in directory.glob("*.jsonl") if path.is_file())
    if not paths:
        print(f"*.jsonl がありません: {directory}", file=sys.stderr)
        return 2
    result = check(paths)
    print(json.dumps(result))
    return 1 if result["broken"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
