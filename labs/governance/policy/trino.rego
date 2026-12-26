# だれに、何を、どこまで見せるか。書いてないことは、すべて断る
#   data.columns  表ごとの、列の分類（仕様から作る。labs/dataspec/ds.sh classes --json）
#   data.users    利用者の役割と、受け持ちの地域（users.json）
#   data.roles    役割ごとの、読める名前空間と、名乗ってよい目的（users.json）
package trino

default allow := false

me := data.users[input.context.identity.user]

role := data.roles[me.role]

# 目的は、本人が接続のときに名乗る（英数字だけ）。役割に許した目的だけを認める
purpose := input.context.identity.extraCredentials.purpose

for_support if {
	purpose == "inquiry"
	purpose in role.purposes
}

# ---- 使ってよい操作 ----

allow if {
	me
	input.action.operation in {"ExecuteQuery", "AccessCatalog", "FilterCatalogs", "ReadSystemInformation"}
}

# 自分の問い合わせだけを、見たり止めたりできる
allow if {
	input.action.operation in {"ViewQueryOwnedBy", "FilterViewQueryOwnedBy", "KillQueryOwnedBy"}
	input.action.resource.user.user == input.context.identity.user
}

allow if {
	input.action.operation in {"ShowSchemas", "FilterSchemas", "ShowTables", "FilterTables", "ShowColumns", "FilterColumns", "SelectFromColumns"}
	readable(object.union(
		object.get(input.action.resource, "schema", {}),
		object.get(input.action.resource, "table", {}),
	))
}

allow if input.action.operation == "ShowSchemas"

readable(at) if at.schemaName in role.schemas

readable(at) if at.schemaName == "information_schema"

# ---- 列を隠す ----

batchColumnMasks contains {"index": i, "viewExpression": {"expression": hide(class(at), at)}} if {
	some i, resource in input.action.filterResources
	at := resource.column
	at.schemaName != "information_schema"
	hide(class(at), at)
}

# 仕様にない列は「未分類」になる
class(at) := object.get(data.columns, [sprintf("%s.%s", [at.schemaName, at.tableName]), at.columnName], "未分類")

hide("個人", _) := "NULL" if not for_support

hide("未分類", _) := "NULL"

# 組み合わせると人が分かる列は、粗くする
hide("組み合わせ", at) := sprintf("%s - %s %% 10", [c, c]) if {
	c := at.columnName
	not for_support
	at.columnType in {"integer", "bigint"}
}

hide("組み合わせ", at) := sprintf("CAST(date_trunc('year', %s) AS date)", [c]) if {
	c := at.columnName
	not for_support
	at.columnType == "date"
}

# ---- 行を絞る ----

# 受け持ちの地域がある利用者には、その地域の利用者の行だけを見せる
rowFilters contains {"expression": sprintf("prefecture IN (%s)", [concat(", ", [sprintf("'%s'", [p]) | some p in me.prefectures])])} if {
	input.action.resource.table.schemaName == "internal"
	input.action.resource.table.tableName == "users"
	me.prefectures
}
