#!/usr/bin/env bash
# 第45章：MLflow に残したモデルを、この端末へ写す。fetch.sh <実行の名前>…
cd "$(dirname "$0")/../.." || exit 1
D=~/shiosai-ml/serving; mkdir -p $D
for name in "$@"; do
  kubectl --context kind-shiosai-a -n ml exec -i deploy/mlflow -- python - "$name" > "$D/$name.pt2" 2>/dev/null <<'P'
import sys
from pathlib import Path

import mlflow

mlflow.set_tracking_uri("http://localhost:5000")
run = mlflow.search_runs(experiment_names=["sold-next-7d"], filter_string=f"attributes.run_name = '{sys.argv[1]}'",
                         order_by=["start_time DESC"], output_format="list")[0]
folder = mlflow.artifacts.download_artifacts(f"models:/{run.outputs.model_outputs[0].model_id}", dst_path="/tmp/fetch")
sys.stdout.buffer.write(next(Path(folder).rglob("*.pt2")).read_bytes())
P
  printf '%-6s %9d バイト\n' "$name" "$(stat -c %s "$D/$name.pt2")"
done
