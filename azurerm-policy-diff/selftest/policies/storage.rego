package terraform.azure.storage

import rego.v1

storage := [r | some r in input.resource_changes; r.type == "azurerm_storage_account"]

deny contains msg if {
	some r in storage
	r.change.after.min_tls_version != "TLS1_2"
	msg := sprintf("%s: TLS too low", [r.address])
}

deny contains msg if {
	some r in storage
	after := r.change.after
	rules := after.network_rules[_]
	rules.default_action != "Deny"
	msg := "network default action must be Deny"
}

deny contains msg if {
	r := input.resource_changes[_]
	r.type == "azurerm_storage_account"
	count(r.change.after.static_website) > 0
	msg := "static website not allowed"
}

deny contains msg if {
	r := input.resource_changes[_]
	r.type == "azurerm_storage_account"
	object.get(r.change.after, "allow_nested_items_to_be_public", true) == true
	msg := "public blobs"
}

deny contains msg if {
	r := input.resource_changes[_]
	r.type == "azurerm_storage_account"
	r.change.after.enable_https_traffic_only == false
	msg := "https"
}

deny contains msg if {
	r := input.resource_changes[_]
	r.type == "azurerm_storage_account"
	not r.change.after.tags["cost_center"]
	msg := "tag"
}
