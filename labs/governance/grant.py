"""Polaris に、Trino が使う、読むだけの利用者 trino と、役割 trino-reader を作る。何度動かしても同じ結果になる

    python3 labs/governance/grant.py
    python3 labs/governance/grant.py --remove     消す
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "lakehouse"))
import reader  # noqa: E402

SPACES = ("market", "internal", "mart")
RIGHTS = ("NAMESPACE_READ_PROPERTIES", "TABLE_LIST", "TABLE_READ_PROPERTIES", "TABLE_READ_DATA")

if sys.argv[1:] == ["--remove"]:
    sys.exit(reader.remove("trino", "trino-reader"))
new = reader.grant("trino", "trino-reader", SPACES, RIGHTS, ["NAMESPACE_LIST"])
print(f"利用者 trino は、{'・'.join(SPACES)} の表を読めます。" + ("認証情報を Secret の polaris-trino に保存しました" if new else "（もうありました）"))
