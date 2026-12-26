"""HDFS のファイルの一覧を読み、手入れが要る場所を報告する。仕様は SPEC-hdfs-care.md。"""

import argparse
import json
import re
import sys
from collections import Counter
from datetime import datetime, timedelta

COLUMNS = ("Path", "Replication", "AccessTime", "ModificationTime", "FileSize",
           "Permission", "UserName", "ErasureCodingPolicy")
TIME_FORMAT = "%Y-%m-%d %H:%M"
MB = 1024 * 1024
SMALL_LIMIT = 16 * MB
MERGED_SIZE = 128 * MB
SMALL_COUNT = 1000
EC_SHAPE = re.compile(r"-([1-9]\d*)-(\d+)-([1-9]\d*)k", re.ASCII)


class BadList(Exception):
    """一覧が読めないときの理由。"""


class Place:
    """場所ごとの集計。ファイルごとの情報は持たない。"""

    def __init__(self):
        self.owners = Counter()  # UserName -> ファイルの数
        self.disk_bytes = 0  # 実際の使用量
        self.small_files = 0
        self.small_bytes = 0
        self.last_used = datetime.min

    def owner(self):
        return min(self.owners, key=lambda name: (-self.owners[name], name))


def ec_disk_bytes(size, data, parity, cell):
    """イレイジャー・コーディングの実際の使用量。パリティは段ごとに、セル単位で作られる。"""
    q, r = divmod(size, data * cell)
    return size + parity * (q * cell + min(r, cell))


def place_of(path):
    return "/" + "/".join(path.split("/")[1:-1][:3])


def ancestors(place):
    while place != "/":
        place = place.rsplit("/", 1)[0] or "/"
        yield place


def read_records(file, width):
    """(始まりの行番号, 項目) を返す。名前のタブと改行で崩れた行は、元の width 個の項目に戻す。"""
    parts, tabs, start = [], 0, 0
    for number, line in enumerate(file, start=2):
        line = line.rstrip("\n")
        if not parts:
            if not line.rstrip("\r"):
                continue
            start = number
        parts.append(line)
        tabs += line.count("\t")
        if tabs < width - 1:
            continue  # 項目が足りないので、次の行とつなげる
        fields = "\n".join(parts).rstrip("\r").split("\t")
        extra = len(fields) - width
        yield start, ["\t".join(fields[:extra + 1]), *fields[extra + 1:]]
        parts, tabs = [], 0
    if parts:
        raise BadList(f"一覧が途中で切れています: {start} 行目からの項目が足りません")


def read_places(path):
    """一覧を 1 行ずつ読み、場所 -> Place を返す。"""
    places = {}
    with open(path, encoding="utf-8", newline="\n") as file:
        header = file.readline().rstrip("\r\n").split("\t")
        missing = [name for name in COLUMNS if name not in header]
        if missing:
            raise BadList(f"項目が足りません: {', '.join(missing)}")
        if header[0] != "Path":
            raise BadList("Path が 1 列目にありません")
        indexes = [header.index(name) for name in COLUMNS]
        for number, fields in read_records(file, len(header)):
            try:
                name, replication, accessed, modified, size, permission, owner, policy = (
                    fields[i] for i in indexes)
                if permission.startswith("d"):
                    continue
                size = int(size)
                ec = EC_SHAPE.search(policy)
                if ec:
                    used_disk = ec_disk_bytes(size, int(ec[1]), int(ec[2]), int(ec[3]) * 1024)
                else:
                    used_disk = size * int(replication)
                used = max(datetime.strptime(accessed, TIME_FORMAT),
                           datetime.strptime(modified, TIME_FORMAT))
            except ValueError as error:
                raise BadList(f"{number} 行目が読めません: {error}") from error
            place = places.setdefault(place_of(name), Place())
            place.owners[owner] += 1
            place.disk_bytes += used_disk
            place.last_used = max(place.last_used, used)
            if 0 < size < SMALL_LIMIT:
                place.small_files += 1
                place.small_bytes += size
    return places


def build_report(places, now, unused_days):
    limit = now - timedelta(days=unused_days)
    small = [
        {"place": name, "owner": p.owner(), "files": p.small_files, "bytes": p.small_bytes,
         "merged": (p.small_bytes + MERGED_SIZE - 1) // MERGED_SIZE}
        for name, p in places.items() if p.small_files >= SMALL_COUNT
    ]
    above_used = {upper for name, p in places.items() if p.last_used > limit for upper in ancestors(name)}
    unused = [
        {"place": name, "owner": p.owner(), "files": sum(p.owners.values()), "disk_bytes": p.disk_bytes,
         "last_used": p.last_used.strftime(TIME_FORMAT)}
        for name, p in places.items() if p.last_used <= limit and name not in above_used
    ]
    return {
        "files": sum(sum(p.owners.values()) for p in places.values()),
        "disk_bytes": sum(p.disk_bytes for p in places.values()),
        "small": sorted(small, key=lambda s: (-s["files"], s["place"])),
        "unused": sorted(unused, key=lambda u: (-u["disk_bytes"], u["place"])),
    }


def size_text(count):
    for unit, scale in (("TB", 1024 ** 4), ("GB", 1024 ** 3), ("MB", MB), ("KB", 1024)):
        if count >= scale:
            return f"{count / scale:.1f} {unit}"
    return f"{count} バイト"


def shown(place):
    return place.replace("\t", "?").replace("\n", "?")


def cell(text):
    return text.replace("|", "\\|")


def render_text(report, unused_days):
    lines = [
        "# HDFS の手入れの報告",
        "",
        f"ファイルは全部で {report['files']:,} 個、実際の使用量は {size_text(report['disk_bytes'])} です。",
        "実際の使用量は、壊れたときに備えた写しや復元用のデータも含めた大きさです。",
        "",
        "## 小さいファイルが多い場所",
        "",
    ]
    if report["small"]:
        lines += [
            "HDFS は、ファイルの数だけ管理用のメモリーを使います。小さいファイルが多いと、"
            "全体を管理するサーバーが苦しくなり、読み込みの処理も遅くなります。",
            "",
            "| 場所 | 持ち主 | 小さいファイルの数 | 合計の大きさ | まとめた後の数 |",
            "| --- | --- | ---: | ---: | ---: |",
        ]
        lines += [f"| {cell(shown(s['place']))} | {cell(s['owner'])} | {s['files']:,} | {size_text(s['bytes'])} "
                  f"| {s['merged']:,} |" for s in report["small"]]
        lines.append("")
        lines += [f"- {shown(s['place'])}（持ち主: {s['owner']}）: 16MB 未満のファイルが {s['files']:,} 個あります。"
                  f"まとめると {s['merged']:,} 個ほどになります。ファイルを作っている処理で、"
                  "まとめて書き出せないかを確かめてください。" for s in report["small"]]
    else:
        lines.append("当てはまる場所はありません。")
    lines += ["", f"## {unused_days} 日以上使われていない場所", ""]
    if report["unused"]:
        lines += [
            "使われていないデータも、保存先の容量を使い続けます。",
            "",
            "| 場所 | 持ち主 | ファイルの数 | 実際の使用量 | 最後に使った日時 |",
            "| --- | --- | ---: | ---: | --- |",
        ]
        lines += [f"| {cell(shown(u['place']))} |{cell(u['owner'])} | {u['files']:,} | {size_text(u['disk_bytes'])} "
                  f"| {u['last_used']} |" for u in report["unused"]]
        lines.append("")
        lines += [f"- {shown(u['place'])}（持ち主: {u['owner']}）: {u['last_used']} より後に使った記録がありません。"
                  "今も必要かを確かめ、必要かどうかを基盤チームに伝えてください。"
                  for u in report["unused"]]
    else:
        lines.append("当てはまる場所はありません。")
    return "\n".join(lines)


def main(argv):
    parser = argparse.ArgumentParser(description="HDFS のファイルの一覧から、手入れが要る場所を報告します。")
    parser.add_argument("list", help="hdfs oiv -p Delimited -ec の出力")
    parser.add_argument("--now", required=True, type=lambda v: datetime.strptime(v, TIME_FORMAT),
                        help="一覧を取った日時（例: '2026-12-25 20:00'）")
    parser.add_argument("--unused-days", type=int, default=90)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        places = read_places(args.list)
    except (OSError, UnicodeDecodeError, BadList) as error:
        print(f"一覧が読めません: {error}", file=sys.stderr)
        return 2
    report = build_report(places, args.now, args.unused_days)
    if args.json:
        print(json.dumps(report, ensure_ascii=False))
    else:
        print(render_text(report, args.unused_days))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
