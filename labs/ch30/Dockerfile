# 第30章：三つの方式に書いて読む Flink（three）と、Fluss からレイクへ移す Flink（tiering）
# 移す側の部品は Iceberg 1.10.1 を含み、three の 1.12.0 とぶつかる。だからイメージを分ける
FROM shiosai-flink:2.2.2 AS tiering
ARG maven=https://repo1.maven.org/maven2
ADD --chown=flink:flink ${maven}/org/apache/fluss/fluss-flink-2.2/1.0.0/fluss-flink-2.2-1.0.0.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/org/apache/fluss/fluss-fs-s3/1.0.0/fluss-fs-s3-1.0.0.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/org/apache/fluss/fluss-lake-iceberg/1.0.0/fluss-lake-iceberg-1.0.0.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/org/apache/iceberg/iceberg-aws/1.10.1/iceberg-aws-1.10.1.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/org/apache/iceberg/iceberg-aws-bundle/1.10.1/iceberg-aws-bundle-1.10.1.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/dev/failsafe/failsafe/3.3.2/failsafe-3.3.2.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/org/apache/hadoop/hadoop-client-api/3.4.3/hadoop-client-api-3.4.3.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/org/apache/hadoop/hadoop-client-runtime/3.4.3/hadoop-client-runtime-3.4.3.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/org/apache/fluss/fluss-flink-tiering/1.0.0/fluss-flink-tiering-1.0.0.jar /opt/flink/opt/

FROM shiosai-flink-lake:2.2.2 AS three
ARG maven=https://repo1.maven.org/maven2
ADD --chown=flink:flink ${maven}/org/apache/paimon/paimon-flink-2.2/2.1.1/paimon-flink-2.2-2.1.1.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/org/apache/paimon/paimon-s3/2.1.1/paimon-s3-2.1.1.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/org/apache/fluss/fluss-flink-2.2/1.0.0/fluss-flink-2.2-1.0.0.jar /opt/flink/lib/
ADD --chown=flink:flink ${maven}/org/apache/fluss/fluss-fs-s3/1.0.0/fluss-fs-s3-1.0.0.jar /opt/flink/lib/
# 中に Iceberg 1.10.1 がある。名前の順に読まれるので、最後に回し、1.12.0 を先に使わせる
ADD --chown=flink:flink ${maven}/org/apache/fluss/fluss-lake-iceberg/1.0.0/fluss-lake-iceberg-1.0.0.jar /opt/flink/lib/zz-fluss-lake-iceberg-1.0.0.jar
