"""文書に、要る項目がそろっているかと、1 ページの説明に、専門の言葉が混じっていないかを見る（第53章）"""
import re
import sys
from pathlib import Path

here, ng = Path(__file__).parent, 0


def ok(good, words):
    global ng
    ng += not good
    print(("OK  " if good else "NG  ") + words)


adr = (here / "adr-0007.md").read_text()
for need in ("状況", "決定", "選ばなかった案", "結果", "見直す条件"):
    ok(f"\n## {need}\n" in adr, f"ADR に「{need}」がある")
ok("悪くなること" in adr, "ADR に、悪くなることが書いてある")
design = (here / "design.md").read_text()
for need in ("満たす条件", "やらないこと", "分かっていないこと"):
    ok(need in design, f"設計文書に「{need}」がある")
page = (here / "onepage.md").read_text()
found = re.findall(r"Kafka|MirrorMaker|RPO|RTO|p99|非同期|同期|複製|トピック|クラスター|レイテンシー|ブローカー|拠点|[A-Z]{3,}", page)
ok(not found, "1 ページの説明に、専門の言葉がない" + (f"：{'、'.join(dict.fromkeys(found))}" if found else ""))
ok(len(re.sub(r"\s", "", page)) <= 600, f"1 ページの説明は 600 字以内（{len(re.sub(chr(92) + 's', '', page))} 字）")
ok("お願いしたいこと" in page.split("\n")[2], "はじめの 1 行が、お願い")
sys.exit(ng > 0)
