# 第2部：HDFS と YARN のノードの入れ物。公式のイメージに、次の三つを足す
#   - JDK 17（Spark 4.1 のタスクが使う。Hadoop 3.4 の常駐プロセスは、元からある JDK 11 のまま）
#   - tc と、データの置き場所 /data
#   - 版が変わっても同じ利用者の番号（1000）にし、上げた後もボリュームを読めるようにする
ARG HADOOP=3.4.3
FROM eclipse-temurin:17.0.21_9-jdk-jammy AS java17
FROM apache/hadoop:${HADOOP}
USER root
RUN u=$(id -nu 1000 2>/dev/null) && [ "$u" != hadoop ] && userdel "$u"; usermod -u 1000 hadoop && apt-get update \
 && apt-get install -y --no-install-recommends iproute2 && rm -rf /var/lib/apt/lists/* \
 && mkdir -p /data /var/log/hadoop && chown -R hadoop:users /data /var/log/hadoop /opt/hadoop/etc
COPY --from=java17 /opt/java/openjdk /opt/java/17
USER hadoop
ENTRYPOINT ["/usr/local/bin/dumb-init", "--"]
