"""第44章：使えない学習データを、わざと二つ作る

    doubled  同じ行が二回入った表。集計をやり直したときに、よく起きる
    leaky    直前 28 日の販売数の列に、期間の全部で数えた数を入れた表。答えが混ざる（第42章）
"""
from pathlib import Path

import duckdb

here = Path.home() / "shiosai-ml/features"
duckdb.sql(f"""COPY (
    SELECT * FROM '{here}/training.parquet' UNION ALL
    (SELECT * FROM '{here}/training.parquet' ORDER BY as_of DESC, listing_id LIMIT 500)
) TO '{here}/doubled.parquet' (FORMAT parquet)""")
duckdb.sql(f"""COPY (
    SELECT * EXCLUDE (listing_sold, listing_sold_then, seller_sold, seller_sold_then)
      REPLACE (listing_sold AS listing_sold_28d) FROM '{here}/naive.parquet'
) TO '{here}/leaky.parquet' (FORMAT parquet)""")
print("doubled.parquet と leaky.parquet を作りました")
