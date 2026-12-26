# 第28章：Flink に、Iceberg の表を読み書きする部品を足す
FROM shiosai-flink:2.2.2
ARG maven=https://repo1.maven.org/maven2/org/apache
ADD --chown=flink:flink ${maven}/iceberg/iceberg-flink-runtime-2.2/1.12.0/iceberg-flink-runtime-2.2-1.12.0.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/iceberg/iceberg-aws-bundle/1.12.0/iceberg-aws-bundle-1.12.0.jar /opt/flink/lib/
# Iceberg のカタログが、設定のクラスを使う
ADD --chown=flink:flink ${maven}/hadoop/hadoop-client-api/3.4.3/hadoop-client-api-3.4.3.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/hadoop/hadoop-client-runtime/3.4.3/hadoop-client-runtime-3.4.3.jar /opt/flink/lib/
