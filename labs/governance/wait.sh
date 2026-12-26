#!/usr/bin/env bash
# Trino が問い合わせを受けられるまで待つ。起動の途中は、答えるが、まだ断る
k() { kubectl --context kind-shiosai-a -n lakehouse "$@"; }
k rollout status deploy/trino --timeout=5m | tail -1
until k exec deploy/trino -- curl -s --cacert /etc/trino-ca/ca.crt https://localhost:8443/v1/info 2>/dev/null | grep -q '"starting":false'; do sleep 2; done
echo "Trino を使えます"
