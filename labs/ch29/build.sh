#!/usr/bin/env bash
# 第29章：SellerTotal だけを差し替えて、次の版のイメージ shiosai-stream:<版> を作り、クラスターに入れる
#   build.sh <版>
set -e; cd "$(dirname "$0")/../.."
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
cp -r labs/flink/java/. "$work"; rm -rf "$work/target"
cp "labs/ch29/v$1/SellerTotal.java" "$work/src/main/java/shiosai/stream/"
mvn -q -B -f "$work/pom.xml" package 2>&1 | grep -E "ERROR|FAIL" && exit 1
docker build -q -t "shiosai-stream:$1" "$work" >/dev/null
kind load docker-image "shiosai-stream:$1" --name shiosai-a >/dev/null 2>&1
echo "shiosai-stream:$1 を作り、クラスターに入れました"
