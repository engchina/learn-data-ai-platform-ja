"""AI の答えだけを取り出す（第50章）。ほかの行が混じることがあるので、答えのある JSON の行だけを読む"""
import json
import sys

for line in open(sys.argv[1]):
    try:
        found = json.loads(line)
    except ValueError:
        continue
    if "result" in found:
        print(found["result"])
        print(f"（やり取り {found['num_turns']} 回）")
