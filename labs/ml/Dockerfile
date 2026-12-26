# 第8部で使うイメージ。学習（Ray、Kubeflow）、MLflow のサーバー、評価、配信を、同じ版の部品で動かす
FROM python:3.12-slim
# KubeRay は、Pod の様子を見るのに wget を使う
RUN apt-get update && \
  apt-get install -y --no-install-recommends wget && \
  rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir torch==2.16.0+cpu \
  --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir "ray[default,train]==2.61.0" \
  mlflow==3.19.0 duckdb==2.0.1 numpy==2.5.5 scikit-learn==1.10.0 \
  psycopg2-binary==2.9.13 boto3==1.45.8
RUN useradd --uid 1000 --create-home ml
# プログラムは入れない。ConfigMap の ml-code を、/app に置く
ENV PYTHONPATH=/app PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
ENV OMP_NUM_THREADS=1 GIT_PYTHON_REFRESH=quiet
ENV RAY_COLOR_PREFIX=0 TZ=Asia/Tokyo
USER ml
