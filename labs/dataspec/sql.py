"""仕様から、Spark の SQL を作る"""
from sqlglot import exp

from .model import owner_of, predicate

CATALOG = "shiosai"


def where(spec, tables):
    """条件の列に、どの表のものかを付ける"""
    for text in spec.where:
        condition = predicate(text)
        for c in condition.find_all(exp.Column):
            c.set("table", exp.to_identifier(owner_of(spec, c.name, tables)))
        yield condition.sql("spark")


def select(spec, tables, period=None):
    """集計の SQL。:first と :last には、動かすときに期間を渡す（区分のない表は、期間で絞らない）"""
    def write(how, of):
        if how == "count":
            return "count(*)"
        column = f"{owner_of(spec, of, tables)}.{of}"
        return {"key": column, "month": f"CAST(date_trunc('month', {column}) AS date)", "sum": f"sum({column})"}[how]

    made = {name: write(*c.how) for name, c in spec.columns.items()}
    keys = [made[n] for n, c in spec.columns.items() if c.how[0] in ("key", "month")]
    base = tables[spec.source]
    conditions = [f"{spec.source}.{base.time} BETWEEN :first AND :last"] if period or spec.partition else []
    conditions += where(spec, tables)
    lines = ["SELECT " + ",\n       ".join(f"{sql} AS {name}" for name, sql in made.items()),
             f"FROM {CATALOG}.{base.table} AS {spec.source}"]
    lines += [f"JOIN {CATALOG}.{tables[t].table} AS {t}\n  ON {spec.source}.{c} = {t}.{c}" for t, c in spec.join.items()]
    if conditions:
        lines.append("WHERE " + "\n  AND ".join(conditions))
    if keys:
        lines.append("GROUP BY " + ", ".join(keys))
    return "\n".join(lines)


def create(spec, tables):
    """表を作る SQL"""
    made = tables[spec.name]
    columns = ", ".join(f"{n} {t}" for n, t in made.columns.items())
    by = f"\nPARTITIONED BY ({spec.partition})" if spec.partition else ""
    return f"CREATE TABLE IF NOT EXISTS {CATALOG}.{made.table}\n  ({columns})\nUSING iceberg{by}"
