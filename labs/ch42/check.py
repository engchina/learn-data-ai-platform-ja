"""学習データの全部の行を、その時点までの注文だけを入れた DB で計算し直して比べる"""
import json

import features as f

bad = 0


def ok(title, got, want):
    global bad
    bad += got != want
    print(f"{'OK' if got == want else 'NG'}  {title}：{got}" + ("" if got == want else f"（本来は {want}）"))


con, file = f.history(), f"'{f.OUT}/training.parquet'"
answers = json.loads((f.DATA / "answers.json").read_text(encoding="utf-8"))
note = json.loads((f.OUT / "training.json").read_text(encoding="utf-8"))
ok("読んだ注文の件数", con.execute("SELECT count(*) FROM orders").fetchone()[0], answers["rows"]["orders"])
ok("特徴量の定義の版", note["definition"], f.VERSION)
rows, pairs = con.execute(f"SELECT count(*), count(DISTINCT (listing_id, as_of)) FROM {file}").fetchone()
ok("出品と時点の組の重複", rows - pairs, 0)
names, different, checked = ", ".join(("listing_id", *f.FEATURES)), 0, 0
for (day,) in con.execute(f"SELECT DISTINCT as_of FROM {file} ORDER BY 1").fetchall():
    then = f.history(until=day)
    then.execute(f"CREATE TABLE points AS SELECT listing_id, as_of FROM {file} WHERE as_of = '{day}'")
    f.batch(then).create("again")
    different += then.execute(f"""SELECT count(*) FROM (
        SELECT {names} FROM {file} WHERE as_of = '{day}' EXCEPT SELECT {names} FROM again)""").fetchone()[0]
    checked += then.execute("SELECT count(*) FROM again").fetchone()[0]
ok("計算し直した行", checked, rows)
ok("その時点までの注文だけで計算し直して、違った行", different, 0)
raise SystemExit(1 if bad else 0)
