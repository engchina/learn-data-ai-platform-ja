"""作業の量を、幅で見積もる（第53章）。--after を付けると、質問に答えた後の分け方で計算する。一つずつの作業に三つの数字を付け、合計のばらつきを、くじを引いて調べる"""
import random
import sys

WORK = [     # 段、作業、うまくいけば、ふつう、難航したら（人日）
    (1, "拠点 B の Kafka を建て、認証と監視を A にそろえる", 5, 8, 15),
    (1, "拠点の間の回線と、名前の引き方を決める", 3, 6, 20),
    (1, "写す係を置き、遅れを見張る", 3, 5, 10),
    (1, "切替えと切戻しの手順を書き、判断する人を決める", 3, 5, 8),
    (2, "受け取る側を、二度来てもよい作りにする", 4, 10, 25),
    (2, "訓練を 2 回行い、手順を直す", 4, 6, 12),
]

if "--after" in sys.argv:
    WORK = WORK[:4] + [
        (1, "出荷と決済の受け取る側だけ、先に作り直す", 2, 4, 9),
        (1, "売出し並みの量を、本当の回線で流して測る", 1, 2, 4),
        (1, "切替えの訓練を 1 回行う", 2, 3, 6),
        (2, "残りの受け取る側を、二度来てもよい作りにする", 3, 6, 16),
        (2, "2 回目の訓練を行い、手順を直す", 2, 3, 6),
    ]


def draw(work):
    """20,000 回くじを引き、小さい順に並べる。作業どうしは、関係なくずれるとする"""
    rand = random.Random(53)
    return sorted(sum(rand.triangular(low, high, mode) for *_, low, mode, high in work) for _ in range(20_000))


for stage, name, low, mode, high in WORK:
    print(f"  {stage} 段目　{low:>2} ／ {mode:>2} ／ {high:>2}　{name}")
usual, tries = sum(w[3] for w in WORK), draw(WORK)
print(f"「ふつう」の合計　{usual} 人日。この日数で終わる確率　{sum(t <= usual for t in tries) / len(tries):.0%}\n")
for name, work in (("1 段目だけ", [w for w in WORK if w[0] == 1]), ("全部", WORK)):
    tries = draw(work)
    half, safe = tries[len(tries) // 2], tries[int(len(tries) * 0.85)]
    print(f"{name}：半分の確率で {half:.0f} 人日、85% の確率で {safe:.0f} 人日")
    print("  85% のとき：" + "、".join(f"週に {d} 人日なら {safe / d:.0f} 週" for d in (3, 4, 5)))
wide = sorted(WORK, key=lambda w: w[2] - w[4])[:2]
print("\n幅が広い作業（先に調べると、見積りが締まる）：" + "、".join(w[1] for w in wide))
