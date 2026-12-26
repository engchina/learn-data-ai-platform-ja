"""第44章：登録したモデルと、学習ジョブが残した実行の記録を消す"""
import mlflow

client = mlflow.MlflowClient("http://localhost:5000")
for m in client.search_registered_models("name = 'sold-next-7d'"):
    client.delete_registered_model(m.name)
if where := client.get_experiment_by_name("sold-next-7d"):
    for run in client.search_runs([where.experiment_id], max_results=1000):
        if "key" in run.data.tags:
            client.delete_run(run.info.run_id)
