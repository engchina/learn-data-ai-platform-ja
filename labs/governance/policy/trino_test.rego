package trino_test

import data.trino

columns := {"internal.users": {"user_id": "番号", "name": "個人", "prefecture": "一般", "birth_year": "組み合わせ"}}

ask(user, purpose, operation, resource) := {
	"context": {"identity": {"user": user, "extraCredentials": purpose}},
	"action": {"operation": operation, "resource": resource},
}

masks(user, purpose) := {input_.columnName: m.viewExpression.expression |
	names := ["user_id", "name", "prefecture", "birth_year", "nickname"]
	fields := [{"column": {"catalogName": "shiosai", "schemaName": "internal", "tableName": "users", "columnName": n, "columnType": "integer"}} | some n in names]
	some m in trino.batchColumnMasks with input as {"context": {"identity": {"user": user, "extraCredentials": purpose}}, "action": {"operation": "GetColumnMask", "filterResources": fields}} with data.columns as columns
	input_ := fields[m.index].column
}

test_analyst_never_sees_persons if {
	masks("analyst", {}) == {"name": "NULL", "birth_year": "birth_year - birth_year % 10", "nickname": "NULL"}
	masks("analyst", {"purpose": "inquiry"}) == masks("analyst", {})
}

test_support_sees_persons_only_for_support if {
	masks("support", {"purpose": "inquiry"}) == {"nickname": "NULL"}
	masks("support", {})["name"] == "NULL"
	masks("support", {"purpose": "ads"})["name"] == "NULL"
}

test_support_sees_only_own_area if {
	found := trino.rowFilters with input as ask("support", {}, "GetRowFilters", {"table": {"schemaName": "internal", "tableName": "users"}})
	found == {{"expression": "prefecture IN ('大阪府', '兵庫県')"}}
}

test_schema_is_limited_by_role if {
	users := {"table": {"schemaName": "internal", "tableName": "users"}}
	trino.allow with input as ask("analyst", {}, "SelectFromColumns", users)
	not trino.allow with input as ask("accountant", {}, "SelectFromColumns", users)
}

test_unknown_user_and_writes_are_refused if {
	users := {"table": {"schemaName": "market", "tableName": "orders"}}
	not trino.allow with input as ask("nobody", {}, "SelectFromColumns", users)
	not trino.allow with input as ask("nobody", {}, "ExecuteQuery", {})
	not trino.allow with input as ask("analyst", {}, "InsertIntoTable", users)
}
