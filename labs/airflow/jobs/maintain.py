"""Iceberg の表を片付ける。順番と理由は、第14章のとおり

    maintain.py <表> [残す版の数]
"""
import sys
from datetime import datetime

from lake import result, session

table, keep = sys.argv[1], int((sys.argv[2:] or [5])[0])
spark = session()


def count(view):
    return spark.table(f"shiosai.{table}.{view}").count()


def call(procedure, extra=""):
    spark.sql(f"CALL shiosai.system.{procedure}(table => '{table}'{extra})").collect()


before = {"files": count("files"), "snapshots": count("snapshots"), "manifests": count("manifests")}
call("rewrite_data_files")
call("rewrite_position_delete_files")
call("rewrite_manifests")
call("expire_snapshots", ", older_than => TIMESTAMP "
     f"'{datetime.now():%Y-%m-%d %H:%M:%S}', retain_last => {keep}")
# 3 日より新しいファイルは、迷子に見えても消さない（書きかけかもしれない）
call("remove_orphan_files", ", prefix_listing => true")
result(table=table, before=before, after={"files": count("files"), "snapshots": count("snapshots"), "manifests": count("manifests")})
