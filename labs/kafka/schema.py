"""スキーマを登録する。いまの版と合わない変更なら、登録所が断る

    schema.py <サブジェクト> < スキーマ（.avsc）
"""
import sys

from confluent_kafka.schema_registry import ConfigCompatibilityLevel, Schema, SchemaRegistryClient, SchemaRegistryError, ServerConfig

registry, subject = SchemaRegistryClient({"url": "http://registry:8081"}), sys.argv[1]
if subject not in registry.get_subjects():
    registry.set_config(subject, ServerConfig(compatibility=ConfigCompatibilityLevel.FULL))
try:
    registry.register_schema(subject, Schema(sys.stdin.read(), "AVRO"))
except SchemaRegistryError as e:
    raise SystemExit(f"断られました（{e.http_status_code}）：{str(e.error_message)[:150]}")
now = registry.get_latest_version(subject)
print(f"{subject}：{now.version} 版（番号 {now.schema_id}）、互換性 {registry.get_compatibility(subject)}")
