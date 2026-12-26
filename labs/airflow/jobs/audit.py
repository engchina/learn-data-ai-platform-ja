"""書き込み、検査し、合格したら公開する（第40章）

検査が済むまでは、表の枝（ブランチ）に書く。読む人が見るのは枝 main なので、不合格のデータは見えない。
"""


class Gate:
    """枝 audit_<名前> に書き、合格したら main に移す。名前は、同時に動くジョブの間で重ねない"""

    def __init__(self, spark, name):
        self.spark, self.branch = spark, f"audit_{name}"

    def open(self, *tables):
        """枝を、いまの main から作り直す。このあとの書き込みは、枝に入る"""
        for table in tables:
            self.spark.sql(f"""ALTER TABLE {table}
                SET TBLPROPERTIES ('write.wap.enabled' = 'true')""")
            self.spark.sql(f"""ALTER TABLE {table}
                CREATE OR REPLACE BRANCH {self.branch}""")
        self.spark.conf.set("spark.wap.branch", self.branch)

    def failures(self, rows, checks, unique=None):
        """検査ごとの、満たさない行の数。{名前: 行数}"""
        # 条件の答えが NULL の行も、満たさないとみなす
        counts = [f"count_if(NOT coalesce({text}, false)) AS `{name}`"
                  for name, text in checks.items()]
        if unique:
            counts.append(f"count({unique}) - count(DISTINCT {unique})"
                          f" AS `{unique} が重ならない`")
        return rows.selectExpr(*counts).first().asDict()

    def publish(self, *tables):
        """main を、枝の先頭まで進める。データは、書き直さない"""
        self.spark.conf.unset("spark.wap.branch")
        for table in tables:
            catalog, name = table.split(".", 1)
            self.spark.sql(f"""CALL {catalog}.system.fast_forward(
                '{name}', 'main', '{self.branch}')""")
            self.spark.sql(f"ALTER TABLE {table} DROP BRANCH {self.branch}")
