"""演習データから、グラフの点と辺の CSV を作る：graph.py <置き場所>。端末で動かす"""
import csv
import glob
import sys

DATA, OUT = "data/out/medium", sys.argv[1]


def read(name):
    return list(csv.DictReader(open(f"{DATA}/{name}", encoding="utf-8")))


def write(name, header, rows):
    with open(f"{OUT}/{name}.csv", "w", encoding="utf-8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(header)
        out.writerows(rows)


def edges(name, start, end, rows, more=()):
    write(name, ["start_id", "start_vertex_type", "end_id", "end_vertex_type", *more],
          ([a, start, b, end, *rest] for a, b, *rest in rows))


sellers, users, listings = read("sellers.csv"), read("users.csv"), read("listings.csv")
places = {p: i for i, p in enumerate(sorted({x["prefecture"] for x in sellers + users}), 1)}
kinds = {c: i for i, c in enumerate(sorted({x["category"] for x in listings}), 1)}
write("Prefecture", ["id", "name"], [(i, p) for p, i in places.items()])
write("Category", ["id", "name"], [(i, c) for c, i in kinds.items()])
write("Seller", ["id"], [(s["seller_id"],) for s in sellers])
write("Buyer", ["id"], [(u["user_id"],) for u in users])        # 氏名や連絡先は、入れない
write("Listing", ["id"], [(x["listing_id"],) for x in listings])
edges("IN", "Seller", "Prefecture", [(s["seller_id"], places[s["prefecture"]]) for s in sellers])
edges("LIVES_IN", "Buyer", "Prefecture", [(u["user_id"], places[u["prefecture"]]) for u in users])
edges("LISTED", "Seller", "Listing", [(x["seller_id"], x["listing_id"]) for x in listings])
edges("OF", "Listing", "Category", [(x["listing_id"], kinds[x["category"]]) for x in listings])
edges("BOUGHT", "Buyer", "Listing",
      [(o["user_id"], o["listing_id"], o["item_amount"], int(o["status"] != "cancelled"))
       for f in sorted(glob.glob(f"{DATA}/orders/*.csv")) for o in csv.DictReader(open(f, encoding="utf-8"))],
      ["amount", "paid"])
