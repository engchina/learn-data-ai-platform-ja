# 第25章：Flink に、本書で使う部品を足す
FROM flink:2.2.2-scala_2.12-java17
ARG maven=https://repo1.maven.org/maven2/org/apache
# Kafka を読み書きする。登録所のスキーマで、Avro を読む（第28章）
ADD --chown=flink:flink ${maven}/flink/flink-sql-connector-kafka/5.1.0-2.2/flink-sql-connector-kafka-5.1.0-2.2.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/flink/flink-sql-avro-confluent-registry/2.2.2/flink-sql-avro-confluent-registry-2.2.2.jar /opt/flink/lib/
# チェックポイントを、S3 互換のストレージ（RustFS）に置く
RUN mkdir /opt/flink/plugins/s3 && cp /opt/flink/opt/flink-s3-fs-hadoop-2.2.2.jar /opt/flink/plugins/s3/ \
 && chown -R flink:flink /opt/flink/plugins/s3
