"""MLflow に残った実行を、表にして見せる

    labs/ml/runs.sh [名前…]        名前を付けなければ、すべて。同じ名前なら、新しいもの
"""
import sys

import mlflow

mlflow.set_tracking_uri("http://localhost:5000")
names, shown = sys.argv[1:], set()
print("名前       ワーカー  幅×層  学習率  回数  一巡り秒  全体秒  損失    AUC")
for r in mlflow.search_runs(experiment_names=["sold-next-7d"], order_by=["start_time DESC"], output_format="list"):
    name, p, m = r.info.run_name, r.data.params, r.data.metrics
    if name in shown or (names and name not in names) or "test_auc" not in m or "total_seconds" not in m:
        continue
    shown.add(name)
    shape = f"{p['width']}×{p['depth']}" if p["depth"] != "0" else "なし"
    print(f"{name:<9}  {p['workers']:>8}  {shape:>{4 if p['depth'] == '0' else 6}}  {p['lr']:>6}  {p['epochs']:>4}  {m['seconds']:>8.1f}  {m['total_seconds']:>6.0f}"
          f"  {m['test_loss']:.4f}  {m['test_auc']:.4f}")
