# 第5章：ノードの実行環境。tc（iproute2）は、通信の遅延と損失を作るために入れる
FROM eclipse-temurin:17.0.21_9-jre-noble
RUN apt-get update && apt-get install -y --no-install-recommends iproute2 && rm -rf /var/lib/apt/lists/*
COPY target/shiosai-log.jar /app/shiosai-log.jar
CMD ["java", "-Dsun.net.httpserver.nodelay=true", "-cp", "/app/shiosai-log.jar", "shiosai.log.Node"]
