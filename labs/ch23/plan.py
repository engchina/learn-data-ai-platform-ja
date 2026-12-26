"""第23章：KafkaRebalance の計画から、読むべき所だけを表示する"""
import json
import sys

result = json.load(sys.stdin)["status"]["optimizationResult"]
for name, key in (("動かす複製", "numReplicaMovements"), ("動かすリーダー", "numLeaderMovements"), ("動かす量（MB）", "dataToMoveMB"),
                  ("計画の前の釣り合い（100 が最良）", "onDemandBalancednessScoreBefore"), ("計画の後の釣り合い", "onDemandBalancednessScoreAfter")):
    print(f"{name}：{result[key]}")
