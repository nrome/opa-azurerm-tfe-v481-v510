import json
def attr(t, **k): d={"type":t}; d.update(k); return d
def blk(mode, attrs, mx=0): return {"nesting_mode":mode,"max_items":mx,"block":{"attributes":attrs}}
def schema(res):
    return {"format_version":"1.0","provider_schemas":{"registry.terraform.io/hashicorp/azurerm":{"resource_schemas":{k:{"version":0,"block":v} for k,v in res.items()},"data_source_schemas":{}}}}
sa_old={"attributes":{"name":attr("string",required=True),"min_tls_version":attr("string",optional=True),
 "tags":attr(["map","string"],optional=True),"public_network_access_enabled":attr("bool",optional=True),
 "allow_nested_items_to_be_public":attr("bool",optional=True)},
 "block_types":{"static_website":blk("list",{"index_document":attr("string",optional=True)},1),
 "queue_properties":blk("list",{"logging_enabled":attr("bool",optional=True)},1),
 "network_rules":blk("list",{"default_action":attr("string",required=True)},1)}}
sa_new={"attributes":{"name":attr("string",required=True),"min_tls_version":attr("string",optional=True,deprecated=True),
 "tags":attr(["map","string"],optional=True),"public_network_access_enabled":attr("bool",optional=True,computed=True),
 "allow_nested_items_to_be_public_enabled":attr("bool",optional=True)},
 "block_types":{"network_rules":blk("single",{"default_action":attr("string",required=True)})}}
kv_old={"attributes":{"purge_protection_enabled":attr("bool",optional=True),"soft_delete_retention_days":attr("number",optional=True)}}
kv_new={"attributes":{"purge_protection_enabled":attr("bool",optional=True),"soft_delete_retention_days":attr("string",optional=True)}}
old={"azurerm_storage_account":sa_old,"azurerm_key_vault":kv_old,"azurerm_sql_server":{"attributes":{"version":attr("string",required=True)}},"azurerm_mssql_server":{"attributes":{"version":attr("string",required=True)}}}
new={"azurerm_storage_account":sa_new,"azurerm_key_vault":kv_new,"azurerm_mssql_server":{"attributes":{"version":attr("string",required=True)}},
 "azurerm_storage_account_static_website":{"attributes":{"index_document":attr("string",optional=True)}},
 "azurerm_storage_account_queue_properties":{"attributes":{"logging_enabled":attr("bool",optional=True)}}}
json.dump(schema(old),open("schema_4.81.0.json","w")); json.dump(schema(new),open("schema_5.10.0.json","w"))
