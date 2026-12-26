"""Polaris に、mart の表を読むだけの役割 mart-reader と、利用者 metrics を作る。何度動かしても同じ結果になる

    python3 labs/metrics/grant.py
    python3 labs/metrics/grant.py --remove     消す

利用者の認証情報は、名前空間 lakehouse の Secret の polaris-metrics に保存する。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "lakehouse"))
import reader  # noqa: E402

# 名前空間の中の、表の一覧と中身を読むことだけを許す
# 役割と利用者を作る手順は、labs/lakehouse/reader.py にある
RIGHTS = ("NAMESPACE_READ_PROPERTIES", "TABLE_LIST", "TABLE_READ_PROPERTIES", "TABLE_READ_DATA")

if sys.argv[1:] == ["--remove"]:
    sys.exit(reader.remove("metrics", "mart-reader"))
new = reader.grant("metrics", "mart-reader", ["mart"], RIGHTS)
print("利用者 metrics は、mart の表を読めます。" + ("認証情報を Secret の polaris-metrics に保存しました" if new else "（もうありました）"))
