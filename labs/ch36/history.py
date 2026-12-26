"""上流の issue と PR を読む（書込みはしない）。GitHub の API は、ログインなしで 1 時間に 60 回まで。

    history.py 24788 38222 …     番号の題と状態
    history.py --search 語 …     リポジトリの中を探す
"""
import json
import sys
import unicodedata
import urllib.parse
import urllib.request

API = "https://api.github.com/"


def get(path):
    return json.load(urllib.request.urlopen(API + path, timeout=30))


def show(item):
    pr = item.get("pull_request")
    state = "取込み済み" if pr and pr.get("merged_at") else {"open": "開いている", "closed": "閉じた"}[item["state"]]
    width = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in state)
    title = item["title"] if len(item["title"]) <= 38 else item["title"][:37] + "…"
    print(f"{item['number']:>6} {'PR   ' if pr else 'issue'} {item['created_at'][:7]} {state}{' ' * (11 - width)}{title}")


if sys.argv[1] == "--search":
    query = urllib.parse.quote("repo:apache/airflow " + " ".join(sys.argv[2:]))
    found = get(f"search/issues?q={query}&per_page=5")
    print(f"「{' '.join(sys.argv[2:])}」：{found['total_count']} 件")
    for item in found["items"]:
        show(item)
else:
    for number in sys.argv[1:]:
        show(get(f"repos/apache/airflow/issues/{number}"))
