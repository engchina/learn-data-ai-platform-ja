# 第22章：古いセグメントを S3 へ移す部品を入れた、Kafka のイメージ
FROM quay.io/strimzi/kafka:1.4.0-kafka-4.4.0
ARG V=1.2.1
ARG FROM=https://github.com/Aiven-Open/tiered-storage-for-apache-kafka/releases/download
USER root
RUN mkdir -p /opt/kafka/plugins/tiered && cd /opt/kafka/plugins/tiered && \
    for part in core s3; do \
      mkdir $part && curl -fsSL $FROM/v$V/$part-$V.tgz | tar xz -C $part --strip-components=1; \
    done
USER 1001
