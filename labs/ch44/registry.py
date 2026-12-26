"""第44章：登録したモデルの版を、表にして見せる"""
import mlflow

client = mlflow.MlflowClient("http://localhost:5000")
name = "sold-next-7d"
names = {v: k for k, v in client.get_registered_model(name).aliases.items()}
print("版  別名        元の実行  test 損失  test AUC  特徴量の版")
for v in sorted(client.search_model_versions(f"name = '{name}'"), key=lambda v: int(v.version)):
    m = client.get_run(v.run_id).data.metrics
    print(f"{v.version:>2}  {names.get(v.version, '—'):<10}  {v.tags['key']:<8}  {m['test_loss']:>9.4f}  {m['test_auc']:>8.4f}  {v.tags['features']}")
