# 注文の受付と、流通総額の表示（第49章）
FROM python:3.12-slim
RUN pip install --no-cache-dir fastapi==0.168.5 uvicorn==0.58.0 \
  confluent-kafka==2.16.2 opentelemetry-distro==0.67b2 \
  opentelemetry-exporter-otlp-proto-http==1.46.2 \
  opentelemetry-instrumentation-fastapi==0.67b2 \
  opentelemetry-instrumentation-logging==0.67b2
WORKDIR /app
COPY app .
USER 1000
# opentelemetry-instrument が、受け付けた要求のトレース、ログの送信を足す
CMD ["opentelemetry-instrument", "uvicorn", "shop:app", "--host", "0.0.0.0", "--port", "8000"]
