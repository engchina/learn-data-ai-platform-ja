# 第31章：自作のオペレーター
FROM eclipse-temurin:17-jre
COPY target/lib /app/lib
COPY target/pipeline-operator.jar /app/
USER 1000
ENTRYPOINT ["java", "-Xmx256m", "-cp", "/app/pipeline-operator.jar:/app/lib/*", "shiosai.operator.Main"]
