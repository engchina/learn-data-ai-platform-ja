# 第30章：Fluss の係が、レイクの表を S3 の宛先で作れるように、部品を足す
FROM apache/fluss:1.0.0
ARG maven=https://repo1.maven.org/maven2
ADD --chown=fluss:fluss ${maven}/org/apache/iceberg/iceberg-aws/1.10.1/iceberg-aws-1.10.1.jar /opt/fluss/plugins/iceberg/
ADD --chown=fluss:fluss ${maven}/org/apache/iceberg/iceberg-aws-bundle/1.10.1/iceberg-aws-bundle-1.10.1.jar /opt/fluss/plugins/iceberg/
ADD --chown=fluss:fluss ${maven}/dev/failsafe/failsafe/3.3.2/failsafe-3.3.2.jar /opt/fluss/plugins/iceberg/
