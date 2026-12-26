"""第44章：学習の前後の仕事。DAG から、一つずつ別の Pod で動かす

    python pipeline.py check    --data <名前>
    python pipeline.py evaluate --key <実行の名前> --data <名前>
    python pipeline.py judge    --key <実行の名前>      基準に届かなければ、終了コード 99
    python pipeline.py register --key <実行の名前>
"""
import argparse
import json
import sys

import duckdb
import mlflow
import pyarrow.parquet as pq
import torch

import features as f
import model as m
import store

MODEL = "sold-next-7d"                      # 登録する名前
RULES = [                    # new は新しいモデル、now はいまのモデルの点
    ("test の AUC が 0.720 以上",
     lambda new, now: new["test_auc"] >= 0.720),
    ("test の損失が 0.610 以下",
     lambda new, now: new["test_loss"] <= 0.610),
    ("test の AUC が 0.735 以下（良すぎない）",
     lambda new, now: new["test_auc"] <= 0.735),
    ("いまのモデルより、損失が悪くない",
     lambda new, now: not now or new["test_loss"] <= now["test_loss"]),
]
client = mlflow.MlflowClient()


def check(args):
    """学習データが、使える形か。だめなら、学習を始めない"""
    rows = pq.read_table(f"{store.FOLDER}/{args.data}.parquet", filesystem=store.files())
    with store.files().open_input_stream(f"{store.FOLDER}/training.json") as s:
        about = json.loads(s.read())
    con = duckdb.connect()
    con.register("t", rows)
    one = lambda sql: con.execute(sql).fetchone()[0]
    empty = " OR ".join(f"{c} IS NULL" for c in (*f.FEATURES, f.TARGET))
    found = {
        "特徴量の定義の版が違う": int(about["definition"] != f.VERSION),
        "出品と時点の重複": one("SELECT count(*) - count(DISTINCT (listing_id, as_of)) FROM t"),
        "空の値がある行": one(f"SELECT count(*) FROM t WHERE {empty}"),
        "学習より前の評価": one("""SELECT count(*) FROM t WHERE split = 'test'
            AND as_of <= (SELECT max(as_of) FROM t WHERE split <> 'test' AND split <> 'sale')"""),
        "売れた割合が 0.4〜0.8 の外の組": one(f"""SELECT count(*) FROM (
            SELECT avg({f.TARGET}) AS y FROM t GROUP BY split) WHERE y NOT BETWEEN 0.4 AND 0.8"""),
    }
    for name, count in found.items():
        print(f"{'NG' if count else 'OK'}  {name}：{count}")
    if any(found.values()):
        sys.exit("学習データを使えません")


def run_of(key):
    """名前から、いちばん新しい実行を探す"""
    where = client.get_experiment_by_name(MODEL).experiment_id
    found = client.search_runs([where], f"tags.key = '{key}'", order_by=["start_time DESC"], max_results=1)[0]
    return client.get_run(found.info.run_id)


def model_of(run):
    """その実行が残したモデルの番号"""
    return run.outputs.model_outputs[0].model_id


def evaluate(args):
    """登録されるファイルそのものを読み込んで、点を付ける"""
    run = run_of(args.key)
    scorer = mlflow.pytorch.load_model(f"models:/{model_of(run)}")
    for split in ("test", "sale"):
        x, y = store.load(split, args.data)
        with torch.no_grad():
            done = m.points(scorer(x), y)
        print(f"{split}：損失 {done['loss']:.4f}、AUC {done['auc']:.4f}（{len(y):,} 行）")
        for k, v in done.items():
            client.log_metric(run.info.run_id, f"{split}_{k}", v)


def champion():
    """いま使っている版。なければ None"""
    try:
        return client.get_model_version_by_alias(MODEL, "champion")
    except mlflow.exceptions.MlflowException:
        return None


def judge(args):
    """すべての基準を満たすか。結果を、実行の印にも残す"""
    run, now = run_of(args.key), champion()
    before = client.get_run(now.run_id).data.metrics if now else None
    failed = []
    for name, rule in RULES:
        good = rule(run.data.metrics, before)
        print(f"{'OK' if good else 'NG'}  {name}")
        failed += [] if good else [name]
    client.set_tag(run.info.run_id, "judge", "、".join(failed) or "合格")
    if failed:
        print("登録しません")
        sys.exit(99)


def register(args):
    """版を付けて登録する。はじめの版は、そのまま使う。次からは、比べる相手にする"""
    run, now = run_of(args.key), champion()
    if not client.search_registered_models(f"name = '{MODEL}'"):
        client.create_registered_model(MODEL)
    if done := client.search_model_versions(f"run_id = '{run.info.run_id}'"):
        print(f"もう登録してあります（版 {done[0].version}）")          # やり直しても、版を増やさない
        return
    made = client.create_model_version(
        MODEL, f"models:/{model_of(run)}", run.info.run_id, model_id=model_of(run),
        tags={k: run.data.tags[k] for k in ("key", "features", "code")})
    alias = "challenger" if now else "champion"
    client.set_registered_model_alias(MODEL, alias, made.version)
    print(f"{MODEL} の版 {made.version} を登録しました。別名は {alias}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("step", choices=["check", "evaluate", "judge", "register"])
    p.add_argument("--key", default="")
    p.add_argument("--data", default="training")
    args = p.parse_args()
    globals()[args.step](args)
