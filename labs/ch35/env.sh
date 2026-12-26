# 第35章と第36章の置き場所と道具。使い方：. labs/ch35/env.sh
export SHIOSAI_SRC=${SHIOSAI_SRC:-$HOME/shiosai-src}  # リポジトリの外に置く
export AIRFLOW_SRC=$SHIOSAI_SRC/airflow  # Airflow のソース
export AIRFLOW_HOME=$SHIOSAI_SRC/home  # テストの DB とログ
export UV_PYTHON=3.12
export PATH=$SHIOSAI_SRC/tools/bin:$PATH  # 新しい uv と prek
export SHIOSAI_PG=postgresql+psycopg2://airflow@localhost:55435/airflow
