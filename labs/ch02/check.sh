#!/usr/bin/env bash
# 第2章：shiosai-a のノードが 4 台とも Ready で、三つのゾーンに 1 台ずつあるかを確かめる
set -euo pipefail
ready=$(kubectl --context kind-shiosai-a get nodes --no-headers | awk '$2 == "Ready"' | wc -l)
zones=$(kubectl --context kind-shiosai-a get nodes -l topology.kubernetes.io/zone -o jsonpath='{range .items[*]}{.metadata.labels.topology\.kubernetes\.io/zone}{"\n"}{end}' | sort | xargs)
ok=0
if [ "$ready" = 4 ]; then echo "OK  Ready のノード：4 台"; else echo "NG  Ready のノード：$ready 台（正しくは 4 台）"; ok=1; fi
if [ "$zones" = "zone-1 zone-2 zone-3" ]; then echo "OK  ゾーン：$zones"; else echo "NG  ゾーン：$zones（正しくは zone-1 zone-2 zone-3）"; ok=1; fi
exit $ok
