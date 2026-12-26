#!/usr/bin/env python3
"""第13章：表のいまの版から、メタデータの JSON をたどって表示する。引数：表の場所（省くと orders）"""
import json
import subprocess
import sys

place = "/shiosai/lake/market/" + (sys.argv[1] if len(sys.argv) > 1 else "orders") + "/metadata"


def cat(name):
    return subprocess.run(["docker", "exec", "shiosai-client", "hdfs", "dfs", "-cat", f"{place}/{name}"],
                          capture_output=True, text=True, check=True).stdout


version = cat("version-hint.text").strip()
table = json.loads(cat(f"v{version}.metadata.json"))
print(f"version-hint.text       {version}")
print(f"v{version}.metadata.json")
fields = table["schemas"][-1]["fields"]
print(f"  列                    {len(fields)} 列。1 番 {fields[0]['name']}（{fields[0]['type']}）… {fields[-1]['id']} 番 {fields[-1]['name']}")
print("  分け方                " + "、".join(f"{f['transform']}({next(c['name'] for c in fields if c['id'] == f['source-id'])})"
                                            for f in table["partition-specs"][-1]["fields"]))
for snapshot in table["snapshots"]:
    now = "← いまの版" if snapshot["snapshot-id"] == table["current-snapshot-id"] else ""
    print(f"  スナップショット      {snapshot['snapshot-id']} {snapshot['summary']['operation']} {now}")
    print(f"    manifest-list       {snapshot['manifest-list'].split('/')[-1][:44]}…")
