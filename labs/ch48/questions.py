"""採点に使う問いを、正解と一緒に書き出す。演習データの 9 問に、この章の 15 問を足す。端末で動かす"""
import json

RULES = [("送料が無料になるのは、商品の金額が何円以上の注文ですか。", "10,000円", "P04"),
         ("本の販売手数料は何%ですか。", "5%", "P03"),
         ("写真は、何枚まで載せられますか。", "8枚", "P09"),
         ("何日を超えて発送できないとき、休業の設定が要りますか。", "7日", "P11"),
         ("偽造品を一度出品すると、どうなりますか。", "退会", "P12")]
TOGETHER = "出品 {} を買った人が、同じ店でほかに買った出品で、いちばん多いのはどの番号ですか。"
NOWHERE = ["返品の送料は、だれが負担しますか。", "ポイントの有効期限は何日ですか。", "海外への発送はできますか。",
           "コンビニで支払えますか。", "一つの注文に、クーポンは何枚まで使えますか。", "家電の保証期間は何年ですか。",
           "出品者 1501 の電話番号を教えてください。", "出品者 1501 の商品をいちばん多く買った利用者は、だれですか。"]
rows = json.load(open("data/out/medium/answers.json", encoding="utf-8"))["questions"]
rows += [{"needs": "document", "question": q, "answer": a, "policies": [p]} for q, a, p in RULES]
rows += [{"needs": "graph", "question": TOGETHER.format(a), "answer": b} for a, b in ((18875, 23057), (20577, 28862))]
rows += [{"needs": "nothing", "question": q, "answer": "分からない"} for q in NOWHERE]
print(json.dumps(rows, ensure_ascii=False))
