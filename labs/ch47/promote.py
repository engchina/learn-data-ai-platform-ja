"""第47章：使う版の別名を付け替える。前の版には previous を付けて、戻せるようにする。MLflow の Pod の中で動かす"""
import sys

import mlflow

client, name, new = mlflow.MlflowClient("http://localhost:5000"), "sold-next-7d", sys.argv[1]
aliases = client.get_registered_model(name).aliases
if aliases["champion"] != new:
    client.set_registered_model_alias(name, "previous", aliases["champion"])
    client.set_registered_model_alias(name, "champion", new)
    client.delete_registered_model_alias(name, "challenger")
