# 第19章：Kafka へ送受信する Python の道具
FROM python:3.12-slim
RUN pip install --no-cache-dir "confluent-kafka[avro,schemaregistry]==2.16.2"
USER 1000
WORKDIR /app
