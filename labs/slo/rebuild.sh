#!/usr/bin/env bash
# 第50章：読めない注文も読める形に直し、トピックの先頭から足し直す
cd "$(dirname "$0")/../.." || exit 1
kubectl --context kind-shiosai-a -n streaming delete flinkdeployment gmv-live --timeout=2m
labs/telemetry/flink/apply.sh at-least-once text | tail -1
