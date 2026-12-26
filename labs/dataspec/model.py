"""データセットの仕様 DatasetSpec の形と検査"""
from dataclasses import dataclass, field
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Literal

import sqlglot
import yaml
from pydantic import BaseModel, ConfigDict, ValidationError, model_validator
from sqlglot import exp

HERE = Path(__file__).parent


class Strict(BaseModel):
    """知らない項目があれば、誤りにする。書き間違いを、黙って見逃さない"""
    model_config = ConfigDict(extra="forbid", frozen=True)


class Column(Strict):
    """列の作り方。どれか一つだけを書く"""
    key: str | None = None              # 元の列を、そのまま集計の軸にする
    month: str | None = None            # 日付の列を、月の初めの日にまとめて軸にする
    sum: str | None = None              # 元の列の合計
    count: Literal["*"] | None = None   # 行の数

    @model_validator(mode="after")
    def only_one(self):
        if len(self.model_dump(exclude_none=True)) != 1:
            raise ValueError("key・month・sum・count のどれか一つを書きます")
        return self

    @property
    def how(self):
        """(作り方, 元の列)"""
        return next(iter(self.model_dump(exclude_none=True).items()))


class DatasetSpec(Strict):
    name: str
    owner: str                          # 困ったときに聞く相手
    description: str
    source: str                         # 元の表か、ほかのデータセット
    join: dict[str, str] = {}           # {つなぐ表: つなぐ列}
    where: list[str] = []               # 条件。すべてを満たす行だけを使う
    partition: str | None = None        # 分けて入れ替える列。なければ、毎回すべてを作り直す
    columns: dict[str, Column]
    checks: dict[str, str] = {}         # 公開する前に、すべての行が満たすこと。{名前: 条件}

    @property
    def inputs(self):
        return [self.source, *self.join]


@dataclass
class Table:
    """元の表か、仕様から作られる表の形"""
    table: str
    columns: dict[str, str]             # {列: 型}
    time: str | None = None
    unique: str | None = None
    checks: dict[str, str] = field(default_factory=dict)


def sources():
    return {name: Table(**t) for name, t in yaml.safe_load((HERE / "sources.yaml").read_text()).items()}


def owner_of(spec, column, tables):
    """列が、どの表のものか。source を先に探し、次に join の順"""
    return next((t for t in spec.inputs if column in tables[t].columns), None)


def predicate(text):
    """条件を読む。書き方の違い（NOT a = b と a <> b など）は、同じ形にそろえる"""
    return sqlglot.optimizer.simplify.simplify(sqlglot.condition(text, dialect="spark"))


def shape(spec, tables, space="mart"):
    """仕様を検査して、できる表の形を返す。(形, 誤りの列)"""
    wrong = [f"{t} という表も仕様もありません" for t in spec.inputs if t not in tables]
    if wrong:
        return None, wrong
    for t, column in spec.join.items():
        if column != tables[t].unique:
            wrong.append(f"{t} とは、{tables[t].unique} で結合します（{column} では、行が増えます）")
        if column not in tables[spec.source].columns:
            wrong.append(f"{spec.source} に、結合に使う {column} がありません")
    types = {}
    for name, column in spec.columns.items():
        how, of = column.how
        found = how == "count" or owner_of(spec, of, tables)
        if not found:
            wrong.append(f"{name}：元の表に {of} という列がありません")
            continue
        kind = "bigint" if how == "count" else tables[found].columns[of]
        if how == "sum" and kind not in ("int", "bigint"):
            wrong.append(f"{name}：{of} は {kind} なので、合計できません")
        types[name] = {"key": kind, "month": "date"}.get(how, "bigint")
    for text in spec.where:
        try:
            for c in predicate(text).find_all(exp.Column):
                if not owner_of(spec, c.name, tables):
                    wrong.append(f"条件の {c.name} という列がありません")
        except sqlglot.errors.SqlglotError:
            wrong.append(f"条件を読めません：{text}")
    for label, text in spec.checks.items():
        try:
            for c in predicate(text).find_all(exp.Column):
                if c.name not in spec.columns:
                    wrong.append(f"検査「{label}」の {c.name} という列がありません")
        except sqlglot.errors.SqlglotError:
            wrong.append(f"検査「{label}」を読めません：{text}")
    if spec.partition:
        how, of = spec.columns[spec.partition].how if spec.partition in spec.columns else ("", "")
        if how not in ("key", "month") or of != tables[spec.source].time:
            wrong.append(f"partition の {spec.partition} は、{spec.source} の日付の列（{tables[spec.source].time}）から作った軸にします")
    return Table(f"{space}.{spec.name}", types, spec.partition), wrong


def read(path, kind=DatasetSpec):
    """仕様のファイルを一つ読む。(仕様, 誤りの列)"""
    messages = {"extra_forbidden": "知らない項目です", "missing": "項目がありません"}
    try:
        spec = kind(**yaml.safe_load(path.read_text()))
    except ValidationError as e:
        return None, [f"{'.'.join(map(str, x['loc']))}：" + messages.get(x["type"], x["msg"].removeprefix("Value error, ")) for x in e.errors()]
    return spec, [] if spec.name == path.stem else [f"name の {spec.name} が、ファイルの名前と違います"]


def ordered(specs):
    """元になるものが先に来るように並べる。循環していれば CycleError"""
    return [n for n in TopologicalSorter({n: s.inputs for n, s in sorted(specs.items())}).static_order() if n in specs]


def shapes(specs, space="mart"):
    """すべての表の形と、{仕様: 誤りの列}"""
    tables, wrong = sources(), {}
    try:
        names = ordered(specs)
    except CycleError as e:
        return tables, {e.args[1][0]: ["循環しています：" + " → ".join(reversed(e.args[1]))]}
    for name in names:
        made, problems = shape(specs[name], tables, space)
        if problems:
            wrong[name] = problems
        if made:
            tables[name] = made
    return tables, wrong


def load(folder=HERE / "specs", extra=(), kind=DatasetSpec):
    """フォルダーの仕様を、すべて読む。({名前: 仕様}, {名前: 誤りの列})"""
    specs, wrong = {}, {}
    for path in [*sorted(Path(folder).glob("*.yaml")), *extra]:
        spec, problems = read(path, kind)
        if problems:
            wrong[path.stem] = problems
        else:
            specs[spec.name] = spec
    return specs, wrong
