#!/usr/bin/env bash
# 第7章：NameNode と、それを見張る ZKFC を、同じノードで動かす
rm -f /tmp/hadoop-*-zkfc.pid
hdfs --daemon start zkfc
exec hdfs namenode "$@"
