"""障害の大きさごとに、それぞれの規則が、何分後に知らせるかを計算する（第50章）。1 分ごとに、割合だけを追う"""
GOAL, DAY = 0.01, 1440
CASES = [("2 分だけ、全部だめ", 1.0, 2), ("ずっと、全部だめ", 1.0, 10 * DAY), ("ずっと、半分がだめ", 0.5, 10 * DAY),
         ("ずっと、8% がだめ", 0.08, 10 * DAY), ("ずっと、2% がだめ", 0.02, 10 * DAY), ("ずっと、0.5% がだめ", 0.005, 10 * DAY)]


def first(bad, length, rules):
    """初めて知らせる分。ふだんの誤りは 0 とする。rules は [(長い窓, 短い窓, 割合), …]"""
    def ratio(t, w):
        return bad * max(0, min(t, length) - max(0, t - w)) / w
    for t in range(1, 5 * DAY):
        for long, short, level in rules:
            if ratio(t, long) > level and ratio(t, short) > level:
                return t
    return None


def text(minutes):
    if minutes is None:
        return "知らせない"
    return f"{minutes} 分" if minutes < 120 else f"{minutes / 60:.0f} 時間" if minutes < 2880 else f"{minutes / DAY:.1f} 日"


def pad(s, n):
    return s + " " * (n - sum(2 if ord(c) > 255 else 1 for c in s))


fast = [(60, 5, 14.4 * GOAL), (360, 30, 6 * GOAL)]
slow = [(3 * DAY, 360, 1 * GOAL)]
print(pad("障害", 22), pad("5 分の割合", 12), pad("1 日の割合", 12), pad("呼び出し", 12), pad("ふだんの仕事で", 16), "使った許容量", sep="")
for name, bad, length in CASES:
    page, ticket = first(bad, length, fast), first(bad, length, slow)
    told = min((t for t in (page, ticket) if t), default=None)
    used = f"{bad * min(told, length) / (30 * DAY * GOAL):.1%}" if told else "-"
    print(pad(name, 22), pad(text(first(bad, length, [(5, 5, GOAL)])), 12), pad(text(first(bad, length, [(DAY, DAY, GOAL)])), 12),
          pad(text(page), 12), pad(text(ticket), 16), used, sep="")
