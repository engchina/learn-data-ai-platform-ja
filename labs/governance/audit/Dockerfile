# 監査の記録を受け取って残すサーバー
FROM python:3.12-slim
RUN pip install --no-cache-dir duckdb==2.0.1
COPY server.py report.py /app/
USER 1000
CMD ["python", "-u", "/app/server.py"]
