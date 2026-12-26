"""第18章：止めてはいけない読み手。2 秒ごとに、印を見て表を選び、直近 7 日の売上を読む"""
import re
import sys
import time
from datetime import datetime

from pyspark.sql.functions import col, sum as total

from lake import new, old, pointer, session

spark = session()
spark.conf.set("spark.sql.shuffle.partitions", 4)
source = None
end = time.time() + float(sys.argv[1])
while time.time() < end:
    began = time.time()
    source = pointer(spark, source)            # 印を見て、表を選ぶ
    try:
        table = old(spark) if source == "old" else new(spark)
        days = [r[0] for r in table.select("day").distinct()
                .orderBy(col("day").desc()).limit(7).collect()]
        amount = (table.where(col("day").isin(days))
                  .agg(total("total_amount")).first()[0])
        result = f"成功 {days[0]} まで {amount:,} 円"
    except Exception as e:
        reasons = re.findall(r"\w+(?:Exception|Error)\b", str(e))
        result = f"失敗 {reasons[-1] if reasons else type(e).__name__}"
    print(f"{datetime.now():%H:%M:%S} {source}"
          f" {time.time() - began:.2f} 秒 {result}", flush=True)
    time.sleep(max(0, 2 - (time.time() - began)))
