# Airflow 3.4.1。小さい公式のイメージに、本書で使う部品だけを足す
FROM apache/airflow:slim-3.4.1-python3.12 AS base
ARG URL=https://raw.githubusercontent.com/apache/airflow
RUN pip install --no-cache-dir \
  "apache-airflow[amazon,cncf-kubernetes,fab,postgres,statsd]==3.4.1" \
  --constraint $URL/constraints-3.4.1/constraints-3.12.txt

# 単体テスト用（第33章）。クラスターには載せない
FROM base AS test
RUN pip install --no-cache-dir pytest==9.1.1 pytest-asyncio==1.4.0

# 自作のオペレーターとトリガー（第33章）は、DAG と分けてイメージに入れる
FROM base
COPY plugins/ /opt/airflow/plugins/
