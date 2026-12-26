"""関係をたどる問い合わせの一覧。モデルには名前と値だけを選ばせ、問い合わせの文は書かせない"""
import json

SHOP = "MATCH (s:Seller)-[:LISTED]->(l:Listing)<-[b:BOUGHT]-(u:Buyer)"
RELATIONS = {
    "same_prefecture": {
        "for": "ある出品者と同じ都道府県にいる、ほかの出品者の数", "needs": ["seller_id"],
        "cypher": """MATCH (s:Seller)-[:IN]->(p:Prefecture)<-[:IN]-(o:Seller)
            WHERE s.__id__ = $seller_id AND o.__id__ <> $seller_id
            RETURN p.name, count(*)""",
        "say": "出品者 {seller_id} は{0}にいます。同じ都道府県にいる、ほかの出品者は {1:,} 人です。"},
    "buyer_prefecture": {
        "for": "ある出品者への注文が、いちばん多い利用者の都道府県", "needs": ["seller_id"],
        "cypher": SHOP + """-[:LIVES_IN]->(p:Prefecture)
            WHERE s.__id__ = $seller_id
            RETURN p.name, count(*) AS n ORDER BY n DESC, p.name LIMIT 1""",
        "say": "出品者 {seller_id} への注文がいちばん多いのは、{0}の利用者です（{1:,} 件）。"},
    "best_category": {
        "for": "ある出品者の出品で、注文がいちばん多いカテゴリー", "needs": ["seller_id"],
        "cypher": SHOP + """, (l)-[:OF]->(c:Category)
            WHERE s.__id__ = $seller_id
            RETURN c.name, count(*) AS n ORDER BY n DESC, c.name LIMIT 1""",
        "say": "出品者 {seller_id} の出品で、注文がいちばん多いカテゴリーは{0}です（{1:,} 件）。"},
    "bought_together": {
        "for": "ある出品を買った人が、同じ店でほかに買った出品",
        "needs": ["listing_id"],
        "cypher": """
            MATCH (a:Listing)<-[:BOUGHT]-(u:Buyer)-[:BOUGHT]->(c:Listing),
                  (a)<-[:LISTED]-(s:Seller)-[:LISTED]->(c)
            WHERE a.__id__ = $listing_id AND c.__id__ <> $listing_id
            RETURN c.__id__, count(DISTINCT u) AS n
            ORDER BY n DESC, c.__id__ LIMIT 20""",
        "say": "出品 {listing_id} を買った人が、同じ店でほかに買った出品で"
               "いちばん多いのは、出品 {0}（{title}）です（{1} 人）。"},
    "fee_total": {
        "for": "ある出品者の、あるカテゴリーの注文にかかる販売手数料の合計。percent は規約の手数料の割合",
        "needs": ["seller_id", "category", "percent"],
        "cypher": SHOP + """, (l)-[:OF]->(c:Category)
            WHERE s.__id__ = $seller_id AND c.name = $category AND b.paid = 1
            RETURN sum(b.amount), sum(b.amount) * $percent / 100""",
        "say": "出品者 {seller_id} の{category}の、取り消されていない注文の商品の金額は、合計 {0:,} 円です。"
               "その {percent}% は {1:,} 円です。"},
    "best_seller": {
        "for": "あるカテゴリーで、取り消されていない注文がいちばん多い出品者", "needs": ["category"],
        "cypher": SHOP + """, (l)-[:OF]->(c:Category)
            WHERE c.name = $category AND b.paid = 1
            RETURN s.__id__, count(*) AS n ORDER BY n DESC, s.__id__ LIMIT 1""",
        "say": "{category}で、取り消されていない注文がいちばん多いのは、出品者 {0} です（{1:,} 件）。"},
    "sellers_at_price": {
        "for": "ある金額以上の商品を出品している出品者の数。"
               "min_price は規約にある金額",
        "needs": ["min_price"],
        "sql": """
            SELECT count(DISTINCT seller_id), count(*) FROM listings
            WHERE NOT deleted AND price >= %(min_price)s""",
        "say": "{min_price:,} 円以上の商品を出品している出品者は "
               "{0:,} 人です（出品は {1:,} 件）。"},
}


def run(db, name, values):
    """関係を一つ調べ、根拠になる一文を返す。見つからなければ None"""
    r = RELATIONS[name]
    if "sql" in r:
        rows = db.execute(r["sql"], values).fetchall()
    else:
        columns = "(a agtype, b agtype)"
        rows = [tuple(json.loads(str(x)) for x in row) for row in db.execute(
            f"SELECT * FROM cypher('market', $$ {r['cypher']} $$, %s) AS {columns}",
            [json.dumps(values, ensure_ascii=False)]).fetchall()]
    if name == "bought_together":      # 消された出品は、すすめない
        titles = dict(db.execute("SELECT listing_id, title FROM listings WHERE NOT deleted AND listing_id = ANY(%s)",
                                 [[x[0] for x in rows]]).fetchall())
        rows = [x for x in rows if x[0] in titles]
        values = {**values, "title": titles[rows[0][0]] if rows else ""}
    if not rows or rows[0][0] is None:
        return None
    return r["say"].format(*rows[0], **values)
