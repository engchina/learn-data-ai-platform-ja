# 指標を配る API。定義（labs/dataspec）も一緒に入れるので、定義を変えたら、イメージを作り直す
FROM python:3.12-slim
RUN pip install --no-cache-dir fastapi==0.168.5 uvicorn==0.58.0 "pyiceberg[pyarrow]==0.12.0" duckdb==2.0.1 \
  pydantic==2.14.4 pyyaml==6.0.5 sqlglot==30.41.0
WORKDIR /app
COPY dataspec dataspec
COPY metrics/app.py .
USER 1000
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
