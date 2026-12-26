"""第20章：スキーマを変える案を、三つの互換性の決まりで検査する（登録はしない）

    compat.py < いまのスキーマ
"""
import copy
import json
import sys

from confluent_kafka.schema_registry import ConfigCompatibilityLevel, Schema, SchemaRegistryClient, ServerConfig

registry = SchemaRegistryClient({"url": "http://registry:8081"})
now = json.load(sys.stdin)
subject = "trial-compat"


def change(edit):
    new = copy.deepcopy(now)
    edit({f["name"]: f for f in new["fields"]}, new["fields"])
    return new


plans = {
    "既定値のある列を足す": change(lambda f, all: all.append({"name": "coupon", "type": ["null", "string"], "default": None})),
    "既定値のない列を足す": change(lambda f, all: all.append({"name": "coupon", "type": "string"})),
    "列を消す（tax）": change(lambda f, all: all.remove(f["tax"])),
    "名前を変える（tax を vat に）": change(lambda f, all: f["tax"].update(name="vat")),
    "型を変える（合計を文字に）": change(lambda f, all: f["total_amount"].update(type="string")),
}
levels = ["BACKWARD", "FORWARD", "FULL"]
registry.register_schema(subject, Schema(json.dumps(now), "AVRO"))
print(f"{'変える案':<28}" + "  ".join(f"{level:<8}" for level in levels))
for label, plan in plans.items():
    marks = []
    for level in levels:
        registry.set_config(subject, ServerConfig(compatibility=ConfigCompatibilityLevel(level)))
        marks.append("通る" if registry.test_compatibility(subject, Schema(json.dumps(plan), "AVRO")) else "断る")
    width = sum(1 if c.isascii() else 2 for c in label)
    print(label + " " * (32 - width) + "  ".join(f"{m}    " for m in marks))
registry.delete_subject(subject, permanent=False)
registry.delete_subject(subject, permanent=True)
