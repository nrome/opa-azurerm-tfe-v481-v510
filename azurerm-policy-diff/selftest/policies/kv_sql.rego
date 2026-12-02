package terraform.azure.kv

deny[msg] {
	r := input.resource_changes[_]
	r.type == "azurerm_key_vault"
	r.change.after.soft_delete_retention_days < 90
	msg := "retention"
}

deny[msg] {
	r := input.resource_changes[_]
	r.type == "azurerm_sql_server"
	r.change.after.version != "12.0"
	msg := "sql version"
}
