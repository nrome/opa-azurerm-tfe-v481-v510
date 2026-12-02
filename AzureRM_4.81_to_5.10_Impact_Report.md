# AzureRM 4.81.0 → 5.10.0: Impact Report for the OPA Policy Set

**Basis.** Every item in the official 5.0 upgrade guide (at tag `v5.10.0`) was parsed and cross-checked against the provider's released schema exports for `v4.81.0` and `v5.10.0`. The 5.1–5.10 changelogs contain no breaking-change section, so the guide plus the schema comparison covers 4.81 → 5.10. Companion files: `azurerm_4.81_to_5.10_changes.json` (machine-readable, joins against `policy_refs.csv`) and `azurerm_5.10_resource_types.json`.

## Summary

| Measure | Value |
|---|---|
| Resource types, 4.81 → 5.10 | 1141 → 1106 |
| Resource types removed / added | 38 / 3 |
| Surviving resource types with breaking attribute changes | 114 |
| Total changes listed | 536 (430 resource, 102 data source, 4 provider) |
| By severity | CRITICAL 375, HIGH 6, MEDIUM 66, LOW 86, INFO 3 |
| Confidence | certain 487 (guide and schema agree, or a schema fact); likely 49 (guide-only behaviour changes) |
| Changes not in the upgrade guide (found by schema comparison only) | 56 |

**Severity model.** CRITICAL means the rule fails open: a rule keyed on the old type or path matches nothing, no error is raised, and the pipeline stays green. HIGH means the value shape changed and comparisons misfire. MEDIUM means defaults, unknowns or requiredness changed how unset values plan. LOW means validation now rejects the value before the policy runs.

## 1. Removed resource types (38)

Rules on these types become dead code. Resources moved to the replacement types are ungoverned until rules are rewritten against the new schemas.

| Removed type | Replacement |
|---|---|
| `azurerm_ai_services` | `azurerm_cognitive_account` |
| `azurerm_app_service` | `azurerm_linux_web_app`, `azurerm_windows_web_app` |
| `azurerm_app_service_active_slot` | `azurerm_web_app_active_slot`, `azurerm_function_app_active_slot` |
| `azurerm_app_service_hybrid_connection` | `azurerm_web_app_hybrid_connection`, `azurerm_function_app_hybrid_connection` |
| `azurerm_app_service_plan` | `azurerm_service_plan` |
| `azurerm_app_service_slot` | `azurerm_linux_web_app_slot`, `azurerm_windows_web_app_slot` |
| `azurerm_app_service_source_control_token` | — (service retired) |
| `azurerm_automation_software_update_configuration` | — (service retired) |
| `azurerm_batch_certificate` | — (service retired) |
| `azurerm_data_protection_backup_instance_postgresql` | — (service retired) |
| `azurerm_data_protection_backup_policy_postgresql` | — (service retired) |
| `azurerm_databricks_workspace_customer_managed_key` | `azurerm_databricks_workspace_root_dbfs_customer_managed_key` |
| `azurerm_extended_custom_location` | `azurerm_extended_location_custom_location` |
| `azurerm_function_app` | `azurerm_linux_function_app`, `azurerm_windows_function_app` |
| `azurerm_function_app_slot` | `azurerm_linux_function_app_slot`, `azurerm_windows_function_app_slot` |
| `azurerm_hpc_cache` | — (service retired) |
| `azurerm_hpc_cache_access_policy` | — (service retired) |
| `azurerm_hpc_cache_blob_nfs_target` | — (service retired) |
| `azurerm_hpc_cache_blob_target` | — (service retired) |
| `azurerm_hpc_cache_nfs_target` | — (service retired) |
| `azurerm_maps_creator` | — (service retired) |
| `azurerm_network_packet_capture` | `azurerm_virtual_machine_packet_capture`, `azurerm_virtual_machine_scale_set_packet_capture` |
| `azurerm_orbital_contact` | — (service retired) |
| `azurerm_orbital_contact_profile` | — (service retired) |
| `azurerm_orbital_spacecraft` | — (service retired) |
| `azurerm_postgresql_active_directory_administrator` | — (service retired) |
| `azurerm_postgresql_configuration` | — (service retired) |
| `azurerm_postgresql_database` | — (service retired) |
| `azurerm_postgresql_firewall_rule` | — (service retired) |
| `azurerm_postgresql_server` | — (service retired) |
| `azurerm_postgresql_server_key` | — (service retired) |
| `azurerm_postgresql_virtual_network_rule` | — (service retired) |
| `azurerm_redis_enterprise_cluster` | `azurerm_managed_redis` |
| `azurerm_redis_enterprise_database` | `azurerm_managed_redis` |
| `azurerm_restore_point_collection` | `azurerm_virtual_machine_restore_point_collection` |
| `azurerm_security_center_auto_provisioning` | — (service retired) |
| `azurerm_static_site` | `azurerm_static_web_app` |
| `azurerm_static_site_custom_domain` | `azurerm_static_web_app_custom_domain` |

## 2. Highest-risk attribute changes for policies

### Settings moved to a separate resource

- `azurerm_storage_account.queue_properties` → `azurerm_storage_account_queue_properties`
- `azurerm_storage_account.static_website` → `azurerm_storage_account_static_website`

### Polarity-inverted renames (rename and invert the comparison)

- `azurerm_application_insights`: `daily_data_cap_notifications_disabled` → `daily_data_cap_notifications_enabled`
- `azurerm_application_insights`: `disable_ip_masking` → `ip_masking_enabled`
- `azurerm_application_insights`: `local_authentication_disabled` → `local_authentication_enabled`
- `azurerm_cosmosdb_account`: `local_authentication_disabled` → `local_authentication_enabled`
- `azurerm_linux_virtual_machine_scale_set`: `automatic_os_upgrade_policy.disable_automatic_rollback` → `automatic_os_upgrade_policy.automatic_rollback_enabled`
- `azurerm_log_analytics_workspace`: `local_authentication_disabled` → `local_authentication_enabled`
- `azurerm_windows_virtual_machine_scale_set`: `automatic_os_upgrade_policy.disable_automatic_rollback` → `automatic_os_upgrade_policy.automatic_rollback_enabled`

### Changes not documented in the upgrade guide (resources, MEDIUM and above)

- **CRITICAL** `azurerm_federated_identity_credential.resource_group_name`: removed (schema: TypeString ->). Replaced in practice by required `user_assigned_identity_id` (parent ID instead of name).
- **HIGH** `azurerm_site_recovery_replicated_vm.network_interface`: type changed (schema: TypeSet<block> -> TypeList<block>). 
- **HIGH** `azurerm_storage_account.public_network_access_enabled`: default changed (schema: True -> (none)). Default `true` removed and attribute is Optional+Computed in 5.10: when unset, the value is unknown at plan (appears in after_unknown, absent from after). Rules comparing after.public_network_access_enabled silently pass.
- **MEDIUM** `azurerm_communication_service.data_location`: default changed (schema: United States -> (none)). 
- **MEDIUM** `azurerm_mssql_database.long_term_retention_policy.monthly_retention`: default changed (schema: (none) -> PT0S). 
- **MEDIUM** `azurerm_mssql_database.long_term_retention_policy.yearly_retention`: default changed (schema: (none) -> PT0S). 
- **MEDIUM** `azurerm_mssql_managed_database.long_term_retention_policy.monthly_retention`: default changed (schema: (none) -> PT0S). 
- **MEDIUM** `azurerm_mssql_managed_database.long_term_retention_policy.yearly_retention`: default changed (schema: (none) -> PT0S). 
- **MEDIUM** `azurerm_sentinel_threat_intelligence_indicator.validate_until_utc`: computed changed (schema: False -> True). 

### Errors in the official upgrade guide (corrected against the 5.10 schema)

- `azurerm_cdn_frontdoor_rule.actions.url_rewrite_action.destination` (resource): guide says actions.url_redirect.destination_path; v5.10 schema has actions.url_rewrite.destination_path.
- `azurerm_cdn_frontdoor_rule.actions.url_rewrite_action.preserve_unmatched_path` (resource): guide says url_redirect.preserve_unmatched_path_enabled; v5.10 schema has actions.url_rewrite.preserve_unmatched_path_enabled.
- `azurerm_redis_enterprise_database` (resource): guide names azurerm_managed_redis_database, which does not exist in 5.10; databases are configured on azurerm_managed_redis.
- `azurerm_redis_enterprise_database` (data_source): guide names azurerm_managed_redis_database, which does not exist in 5.10; databases are configured on azurerm_managed_redis.

### Provider-level

- `enhanced_validation`: moved inside `features`; location and RP validation disabled by default
- `features.virtual_machine.graceful_shutdown`: removed (schema)
- `resource_provider_registrations`: default changed from `legacy` to `none`
- `skip_provider_registration`: removed

## 3. All resource attribute changes, by resource type

Notation: path → replacement. Tags: **[C]** CRITICAL, **[H]** HIGH, **[M]** MEDIUM, **[L]** LOW; *(undocumented)* means found by schema comparison only; *(guide-only)* means a behaviour change not visible in the schema.

**`azurerm_api_management`**
- [C] `hostname_configuration.developer_portal.key_vault_id`: renamed → `hostname_configuration.developer_portal.key_vault_certificate_id`
- [C] `hostname_configuration.management.key_vault_id`: renamed → `hostname_configuration.management.key_vault_certificate_id`
- [C] `hostname_configuration.portal.key_vault_id`: renamed → `hostname_configuration.portal.key_vault_certificate_id`
- [C] `hostname_configuration.proxy.key_vault_id`: renamed → `hostname_configuration.proxy.key_vault_certificate_id`
- [C] `hostname_configuration.scm.key_vault_id`: renamed → `hostname_configuration.scm.key_vault_certificate_id`
- [C] `protocols.enable_http2`: renamed → `protocols.http2_enabled`
- [C] `security.enable_backend_ssl30`: renamed → `security.backend_ssl30_enabled`
- [C] `security.enable_backend_tls10`: renamed → `security.backend_tls10_enabled`
- [C] `security.enable_backend_tls11`: renamed → `security.backend_tls11_enabled`
- [C] `security.enable_frontend_ssl30`: renamed → `security.frontend_ssl30_enabled`
- [C] `security.enable_frontend_tls10`: renamed → `security.frontend_tls10_enabled`
- [C] `security.enable_frontend_tls11`: renamed → `security.frontend_tls11_enabled`

**`azurerm_api_management_custom_domain`**
- [C] `developer_portal.key_vault_id`: renamed → `developer_portal.key_vault_certificate_id`
- [C] `gateway.key_vault_id`: renamed → `gateway.key_vault_certificate_id`
- [C] `management.key_vault_id`: renamed → `management.key_vault_certificate_id`
- [C] `portal.key_vault_id`: renamed → `portal.key_vault_certificate_id`
- [C] `scm.key_vault_id`: renamed → `scm.key_vault_certificate_id`

**`azurerm_app_service_managed_certificate`**
- [L] `custom_hostname_binding_id`: validation changed *(guide-only)*

**`azurerm_application_gateway`**
- [C] `authentication_certificate`: removed
- [C] `backend_http_settings.authentication_certificate`: removed
- [C] `enable_http2`: renamed → `http2_enabled`
- [C] `ssl_profile.verify_client_cert_issuer_dn`: renamed → `ssl_profile.verify_client_certificate_issuer_dn`

**`azurerm_application_insights`**
- [C] `daily_data_cap_notifications_disabled`: renamed, POLARITY INVERTED → `daily_data_cap_notifications_enabled`
- [C] `disable_ip_masking`: renamed, POLARITY INVERTED → `ip_masking_enabled`
- [C] `local_authentication_disabled`: renamed, POLARITY INVERTED → `local_authentication_enabled`

**`azurerm_automation_account`**
- [C] `encryption.key_source`: removed

**`azurerm_batch_pool`**
- [C] `certificate`: removed

**`azurerm_bot_channel_ms_teams`**
- [C] `enable_calling`: renamed → `calling_enabled`

**`azurerm_bot_channels_registration`**
- [M] `microsoft_app_type`: now required

**`azurerm_bot_service_azure_bot`**
- [M] `microsoft_app_type`: now required

**`azurerm_bot_web_app`**
- [M] `microsoft_app_type`: now required

**`azurerm_cdn_endpoint_custom_domain`**
- [L] `cdn_managed_https.tls_version`: validation changed *(guide-only)*
- [L] `user_managed_https.tls_version`: validation changed *(guide-only)*

**`azurerm_cdn_frontdoor_custom_domain`**
- [C] `tls.minimum_tls_version`: renamed → `tls.minimum_version`

**`azurerm_cdn_frontdoor_rule`**
- [C] `actions.request_header_action`: renamed → `actions.modify_request_header`
- [C] `actions.request_header_action.header_action`: renamed → `actions.modify_request_header.operator`
- [C] `actions.request_header_action.value`: renamed → `actions.modify_request_header.header_value`
- [C] `actions.response_header_action`: renamed → `actions.modify_response_header`
- [C] `actions.response_header_action.header_action`: renamed → `actions.modify_response_header.operator`
- [C] `actions.response_header_action.value`: renamed → `actions.modify_response_header.header_value`
- [C] `actions.route_configuration_override_action`: renamed → `actions.route_configuration_override`
- [C] `actions.route_configuration_override_action.cache_behavior`: renamed → `actions.route_configuration_override.caching.behaviour`
- [C] `actions.route_configuration_override_action.cache_duration`: renamed → `actions.route_configuration_override.caching.duration`
- [C] `actions.route_configuration_override_action.cdn_frontdoor_origin_group_id`: renamed → `actions.route_configuration_override.origin_group.cdn_frontdoor_origin_group_id`
- [C] `actions.route_configuration_override_action.compression_enabled`: renamed → `actions.route_configuration_override.caching.compression_enabled`
- [C] `actions.route_configuration_override_action.forwarding_protocol`: renamed → `actions.route_configuration_override.origin_group.forwarding_protocol`
- [C] `actions.route_configuration_override_action.query_string_caching_behavior`: renamed → `actions.route_configuration_override.caching.query_string_behaviour`
- [C] `actions.route_configuration_override_action.query_string_parameters`: renamed → `actions.route_configuration_override.caching.query_string_parameters`
- [C] `actions.url_redirect_action`: renamed → `actions.url_redirect`
- [C] `actions.url_redirect_action.destination_hostname`: renamed → `actions.url_redirect.destination_host_name`
- [C] `actions.url_rewrite_action`: renamed → `actions.url_rewrite`
- [C] `actions.url_rewrite_action.destination`: renamed → `actions.url_rewrite.destination_path`
- [C] `actions.url_rewrite_action.preserve_unmatched_path`: renamed → `actions.url_rewrite.preserve_unmatched_path_enabled`
- [C] `behavior_on_match`: renamed → `behaviour_on_match`
- [C] `conditions.client_port_condition`: renamed → `conditions.client_port`
- [C] `conditions.client_port_condition.match_values`: renamed → `conditions.client_port.values`
- [C] `conditions.client_port_condition.negate_condition`: removed
- [C] `conditions.cookies_condition`: renamed → `conditions.request_cookies`
- [C] `conditions.cookies_condition.cookie_name`: renamed → `conditions.request_cookies.name`
- [C] `conditions.cookies_condition.match_values`: renamed → `conditions.request_cookies.values`
- [C] `conditions.cookies_condition.negate_condition`: removed
- [C] `conditions.host_name_condition`: renamed → `conditions.host_name`
- [C] `conditions.host_name_condition.match_values`: renamed → `conditions.host_name.values`
- [C] `conditions.host_name_condition.negate_condition`: removed
- [C] `conditions.http_version_condition`: renamed → `conditions.http_version`
- [C] `conditions.http_version_condition.match_values`: renamed → `conditions.http_version.values`
- [C] `conditions.http_version_condition.negate_condition`: removed
- [C] `conditions.is_device_condition`: renamed → `conditions.device_type`
- [C] `conditions.is_device_condition.match_values`: renamed → `conditions.device_type.values`
- [C] `conditions.is_device_condition.negate_condition`: removed
- [C] `conditions.post_args_condition`: renamed → `conditions.post_argument`
- [C] `conditions.post_args_condition.match_values`: renamed → `conditions.post_argument.values`
- [C] `conditions.post_args_condition.negate_condition`: removed
- [C] `conditions.post_args_condition.post_args_name`: renamed → `conditions.post_argument.name`
- [C] `conditions.query_string_condition`: renamed → `conditions.query_string`
- [C] `conditions.query_string_condition.match_values`: renamed → `conditions.query_string.values`
- [C] `conditions.query_string_condition.negate_condition`: removed
- [C] `conditions.remote_address_condition`: renamed → `conditions.remote_address`
- [C] `conditions.remote_address_condition.match_values`: renamed → `conditions.remote_address.values`
- [C] `conditions.remote_address_condition.negate_condition`: removed
- [C] `conditions.request_body_condition`: renamed → `conditions.request_body`
- [C] `conditions.request_body_condition.match_values`: renamed → `conditions.request_body.values`
- [C] `conditions.request_body_condition.negate_condition`: removed
- [C] `conditions.request_header_condition`: renamed → `conditions.request_header`
- [C] `conditions.request_header_condition.header_name`: renamed → `conditions.request_header.name`
- [C] `conditions.request_header_condition.match_values`: renamed → `conditions.request_header.values`
- [C] `conditions.request_header_condition.negate_condition`: removed
- [C] `conditions.request_method_condition`: renamed → `conditions.request_method`
- [C] `conditions.request_method_condition.match_values`: renamed → `conditions.request_method.values`
- [C] `conditions.request_method_condition.negate_condition`: removed
- [C] `conditions.request_scheme_condition`: renamed → `conditions.request_scheme`
- [C] `conditions.request_scheme_condition.match_values`: renamed → `conditions.request_scheme.values`
- [C] `conditions.request_scheme_condition.negate_condition`: removed
- [C] `conditions.request_uri_condition`: renamed → `conditions.request_url`
- [C] `conditions.request_uri_condition.match_values`: renamed → `conditions.request_url.values`
- [C] `conditions.request_uri_condition.negate_condition`: removed
- [C] `conditions.server_port_condition`: renamed → `conditions.server_port`
- [C] `conditions.server_port_condition.match_values`: renamed → `conditions.server_port.values`
- [C] `conditions.server_port_condition.negate_condition`: removed
- [C] `conditions.socket_address_condition`: renamed → `conditions.socket_address`
- [C] `conditions.socket_address_condition.match_values`: renamed → `conditions.socket_address.values`
- [C] `conditions.socket_address_condition.negate_condition`: removed
- [C] `conditions.ssl_protocol_condition`: renamed → `conditions.ssl_protocol`
- [C] `conditions.ssl_protocol_condition.match_values`: renamed → `conditions.ssl_protocol.values`
- [C] `conditions.ssl_protocol_condition.negate_condition`: removed
- [C] `conditions.url_file_extension_condition`: renamed → `conditions.request_file_extension`
- [C] `conditions.url_file_extension_condition.match_values`: renamed → `conditions.request_file_extension.values`
- [C] `conditions.url_file_extension_condition.negate_condition`: removed
- [C] `conditions.url_filename_condition`: renamed → `conditions.request_filename`
- [C] `conditions.url_filename_condition.match_values`: renamed → `conditions.request_filename.values`
- [C] `conditions.url_filename_condition.negate_condition`: removed
- [C] `conditions.url_path_condition`: renamed → `conditions.request_path`
- [C] `conditions.url_path_condition.match_values`: renamed → `conditions.request_path.values`
- [C] `conditions.url_path_condition.negate_condition`: removed
- [M] `azurerm_cdn_frontdoor_rule`: behaviour changed *(guide-only)*
- [M] `conditions.device_type.operator`: now required
- [M] `conditions.device_type.values`: now required
- [M] `conditions.http_version.operator`: now required
- [M] `conditions.post_argument.operator`: now required
- [M] `conditions.remote_address.operator`: now required
- [M] `conditions.remote_address.values`: now required
- [M] `conditions.request_method.operator`: now required
- [M] `conditions.request_scheme.operator`: now required
- [M] `conditions.socket_address.operator`: now required
- [M] `conditions.ssl_protocol.operator`: now required
- [L] `conditions.remote_address.operator`: validation changed *(guide-only)*
- [L] `conditions.socket_address.operator`: validation changed *(guide-only)*
- [L] `url_redirect.destination_fragment`: validation changed *(guide-only)*
- [L] `url_redirect.destination_host_name`: validation changed *(guide-only)*
- [L] `url_redirect.destination_path`: validation changed *(guide-only)*
- [L] `url_redirect.query_string`: validation changed *(guide-only)*

**`azurerm_cdn_frontdoor_security_policy`**
- [L] `security_policies.firewall.association.domain.cdn_frontdoor_domain_id`: validation changed *(guide-only)*

**`azurerm_cognitive_account_rai_policy`**
- [L] `content_filter.severity_threshold`: now optional *(undocumented)*

**`azurerm_communication_service`**
- [M] `data_location`: now required
- [M] `data_location`: default changed (United States -> (none)) *(undocumented)*

**`azurerm_container_app`**
- [C] `template.container.liveness_probe.termination_grace_period_seconds`: removed
- [C] `template.container.startup_probe.termination_grace_period_seconds`: removed

**`azurerm_container_app_environment`**
- [M] `logs_destination`: default changed ((none) -> )

**`azurerm_container_app_job`**
- [C] `template.container.liveness_probe.termination_grace_period_seconds`: removed
- [C] `template.container.startup_probe.termination_grace_period_seconds`: removed

**`azurerm_container_registry`**
- [C] `georeplications.regional_endpoint_enabled`: renamed → `georeplications.global_endpoint_routing_enabled`
- [C] `trust_policy_enabled`: removed
- [M] `encryption`: default changed (True -> False)

**`azurerm_cosmosdb_account`**
- [C] `local_authentication_disabled`: renamed, POLARITY INVERTED → `local_authentication_enabled`
- [C] `managed_hsm_key_id`: renamed → `key_vault_key_id`
- [L] `minimal_tls_version`: validation changed *(guide-only)*

**`azurerm_cost_anomaly_alert`**
- [L] `display_name`: validation changed *(guide-only)*
- [L] `email_subject`: validation changed *(guide-only)*

**`azurerm_cost_management_scheduled_action`**
- [L] `display_name`: validation changed *(guide-only)*
- [L] `email_subject`: validation changed *(guide-only)*

**`azurerm_dashboard_grafana`**
- [L] `grafana_major_version`: validation changed *(guide-only)*
- [L] `sku`: validation changed *(guide-only)*

**`azurerm_data_factory_integration_runtime_self_hosted`**
- [L] `rbac_authorization.resource_id`: validation changed *(guide-only)*

**`azurerm_data_factory_linked_service_azure_blob_storage`**
- [C] `key_vault_sas_token`: renamed → `sas_token_linked_key_vault_key`

**`azurerm_data_factory_linked_service_azure_databricks`**
- [C] `msi_work_space_resource_id`: renamed → `msi_workspace_id`

**`azurerm_data_factory_linked_service_mysql`**
- [M] `driver_version`: default changed (V1 -> V2)

**`azurerm_data_factory_pipeline`**
- [C] `moniter_metrics_after_duration`: renamed → `monitor_metrics_after_duration`

**`azurerm_datadog_monitor_sso_configuration`**
- [C] `single_sign_on_enabled`: renamed → `single_sign_on`

**`azurerm_dedicated_host`**
- [L] `license_type`: validation changed

**`azurerm_disk_encryption_set`**
- [C] `managed_hsm_key_id`: renamed → `key_vault_key_id`

**`azurerm_eventgrid_event_subscription`**
- [C] `eventhub_endpoint_id`: renamed → `eventhub_id`
- [C] `hybrid_connection_endpoint_id`: renamed → `hybrid_connection_id`
- [C] `service_bus_queue_endpoint_id`: renamed → `service_bus_queue_id`
- [C] `service_bus_topic_endpoint_id`: renamed → `service_bus_topic_id`
- [L] `azure_function_endpoint.function_id`: validation changed *(guide-only)*

**`azurerm_eventgrid_system_topic`**
- [C] `metric_arm_resource_id`: renamed → `metric_resource_id`
- [C] `source_arm_resource_id`: renamed → `source_resource_id`

**`azurerm_eventgrid_system_topic_event_subscription`**
- [C] `eventhub_endpoint_id`: renamed → `eventhub_id`
- [C] `hybrid_connection_endpoint_id`: renamed → `hybrid_connection_id`
- [C] `service_bus_queue_endpoint_id`: renamed → `service_bus_queue_id`
- [C] `service_bus_topic_endpoint_id`: renamed → `service_bus_topic_id`
- [L] `azure_function_endpoint.function_id`: validation changed *(guide-only)*

**`azurerm_eventhub`**
- [C] `namespace_name`: renamed → `namespace_id`
- [C] `resource_group_name`: renamed → `namespace_id`

**`azurerm_eventhub_namespace`**
- [L] `minimum_tls_version`: validation changed *(guide-only)*

**`azurerm_express_route_connection`**
- [C] `enable_internet_security`: renamed → `internet_security_enabled`
- [C] `private_link_fast_path_enabled`: removed

**`azurerm_federated_identity_credential`**
- [C] `parent_id`: renamed → `user_assigned_identity_id`
- [C] `resource_group_name`: removed *(undocumented)*

**`azurerm_hdinsight_hadoop_cluster`**
- [C] `storage_account.storage_container_id`: renamed → `storage_account.storage_container_url`
- [C] `storage_account.storage_resource_id`: renamed → `storage_account.storage_account_id`
- [C] `storage_account_gen2.managed_identity_resource_id`: renamed → `storage_account_gen2.user_assigned_identity_id`
- [C] `storage_account_gen2.storage_resource_id`: renamed → `storage_account_gen2.storage_account_id`
- [M] `tls_min_version`: now required

**`azurerm_hdinsight_hbase_cluster`**
- [C] `storage_account.storage_container_id`: renamed → `storage_account.storage_container_url`
- [C] `storage_account.storage_resource_id`: renamed → `storage_account.storage_account_id`
- [C] `storage_account_gen2.managed_identity_resource_id`: renamed → `storage_account_gen2.user_assigned_identity_id`
- [C] `storage_account_gen2.storage_resource_id`: renamed → `storage_account_gen2.storage_account_id`
- [M] `tls_min_version`: now required

**`azurerm_hdinsight_interactive_query_cluster`**
- [C] `storage_account.storage_container_id`: renamed → `storage_account.storage_container_url`
- [C] `storage_account.storage_resource_id`: renamed → `storage_account.storage_account_id`
- [C] `storage_account_gen2.managed_identity_resource_id`: renamed → `storage_account_gen2.user_assigned_identity_id`
- [C] `storage_account_gen2.storage_resource_id`: renamed → `storage_account_gen2.storage_account_id`
- [M] `tls_min_version`: now required

**`azurerm_hdinsight_kafka_cluster`**
- [C] `storage_account.storage_container_id`: renamed → `storage_account.storage_container_url`
- [C] `storage_account.storage_resource_id`: renamed → `storage_account.storage_account_id`
- [C] `storage_account_gen2.managed_identity_resource_id`: renamed → `storage_account_gen2.user_assigned_identity_id`
- [C] `storage_account_gen2.storage_resource_id`: renamed → `storage_account_gen2.storage_account_id`
- [M] `tls_min_version`: now required

**`azurerm_hdinsight_spark_cluster`**
- [C] `storage_account.storage_container_id`: renamed → `storage_account.storage_container_url`
- [C] `storage_account.storage_resource_id`: renamed → `storage_account.storage_account_id`
- [C] `storage_account_gen2.managed_identity_resource_id`: renamed → `storage_account_gen2.user_assigned_identity_id`
- [C] `storage_account_gen2.storage_resource_id`: renamed → `storage_account_gen2.storage_account_id`
- [M] `tls_min_version`: now required

**`azurerm_iot_security_solution`**
- [C] `recommendations_enabled`: renamed → `recommendations`

**`azurerm_iothub_device_update_instance`**
- [L] `diagnostic_storage_account.connection_string`: now optional *(undocumented)*

**`azurerm_key_vault`**
- [C] `contact`: removed
- [C] `enable_rbac_authorization`: renamed → `rbac_authorization_enabled`
- [M] `rbac_authorization_enabled`: now required

**`azurerm_key_vault_certificate_contacts`**
- [M] `contact`: now required

**`azurerm_kubernetes_cluster`**
- [C] `default_node_pool.kubelet_config.container_log_max_line`: renamed → `default_node_pool.kubelet_config.container_log_max_files`
- [C] `default_node_pool.linux_os_config.transparent_huge_page_enabled`: renamed → `default_node_pool.linux_os_config.transparent_huge_page`
- [M] `node_provisioning_profile`: now required
- [M] `oidc_issuer_enabled`: default changed ((none) -> True)

**`azurerm_kubernetes_cluster_node_pool`**
- [C] `kubelet_config.container_log_max_line`: renamed → `kubelet_config.container_log_max_files`
- [C] `linux_os_config.transparent_huge_page_enabled`: renamed → `linux_os_config.transparent_huge_page`

**`azurerm_kusto_attached_database_configuration`**
- [C] `cluster_resource_id`: renamed → `cluster_id`

**`azurerm_kusto_cluster`**
- [C] `language_extensions`: renamed → `language_extension`
- [C] `virtual_network_configuration`: removed

**`azurerm_kusto_eventgrid_data_connection`**
- [C] `eventgrid_resource_id`: renamed → `eventgrid_event_subscription_id`
- [C] `managed_identity_resource_id`: renamed → `managed_identity_id`

**`azurerm_lb`**
- [M] `public_ip_address_id`: behaviour changed
- [M] `subnet_id`: behaviour changed

**`azurerm_lb_nat_rule`**
- [C] `enable_floating_ip`: renamed → `floating_ip_enabled`
- [C] `enable_tcp_reset`: renamed → `tcp_reset_enabled`

**`azurerm_lb_outbound_rule`**
- [C] `enable_tcp_reset`: renamed → `tcp_reset_enabled`

**`azurerm_lb_rule`**
- [C] `enable_floating_ip`: renamed → `floating_ip_enabled`
- [C] `enable_tcp_reset`: renamed → `tcp_reset_enabled`

**`azurerm_linux_function_app`**
- [L] `site_config.remote_debugging_version`: validation changed *(guide-only)*

**`azurerm_linux_function_app_slot`**
- [L] `site_config.remote_debugging_version`: validation changed *(guide-only)*

**`azurerm_linux_virtual_machine`**
- [H] `vm_agent_platform_updates_enabled`: shape/type changed *(guide-only)*

**`azurerm_linux_virtual_machine_scale_set`**
- [C] `automatic_os_upgrade_policy.disable_automatic_rollback`: renamed, POLARITY INVERTED → `automatic_os_upgrade_policy.automatic_rollback_enabled`
- [C] `automatic_os_upgrade_policy.enable_automatic_os_upgrade`: renamed → `automatic_os_upgrade_policy.automatic_os_upgrade_enabled`
- [C] `data_disk.ultra_ssd_disk_iops_read_write`: renamed → `data_disk.disk_iops_read_write`
- [C] `data_disk.ultra_ssd_disk_mbps_read_write`: renamed → `data_disk.disk_mbps_read_write`
- [C] `network_interface.enable_accelerated_networking`: renamed → `network_interface.accelerated_networking_enabled`
- [C] `network_interface.enable_ip_forwarding`: renamed → `network_interface.ip_forwarding_enabled`

**`azurerm_linux_web_app`**
- [C] `site_config.application_stack.ruby_version`: removed
- [L] `site_config.remote_debugging_version`: validation changed *(guide-only)*

**`azurerm_linux_web_app_slot`**
- [C] `site_config.application_stack.ruby_version`: removed
- [L] `site_config.remote_debugging_version`: validation changed *(guide-only)*

**`azurerm_local_network_gateway`**
- [H] `address_space`: shape/type changed

**`azurerm_log_analytics_linked_storage_account`**
- [C] `workspace_resource_id`: removed
- [M] `workspace_id`: now required

**`azurerm_log_analytics_storage_insights`**
- [M] `storage_account_id`: behaviour changed

**`azurerm_log_analytics_workspace`**
- [C] `internet_ingestion_enabled`: renamed → `internet_ingestion_access_type`
- [C] `internet_query_enabled`: renamed → `internet_query_access_type`
- [C] `local_authentication_disabled`: renamed, POLARITY INVERTED → `local_authentication_enabled`

**`azurerm_logic_app_standard`**
- [C] `site_config.public_network_access_enabled`: removed
- [M] `client_certificate_mode`: default changed ((none) -> Required)
- [M] `public_network_access`: default changed ((none) -> Enabled)
- [L] `app_service_plan_id`: validation changed *(guide-only)*
- [L] `site_config.min_tls_version`: validation changed *(guide-only)*
- [L] `site_config.scm_min_tls_version`: validation changed *(guide-only)*

**`azurerm_machine_learning_datastore_fileshare`**
- [L] `storage_fileshare_id`: validation changed *(guide-only)*

**`azurerm_maintenance_assignment_virtual_machine_scale_set`**
- [M] `virtual_machine_scale_set_id`: behaviour changed *(guide-only)*

**`azurerm_monitor_aad_diagnostic_setting`**
- [C] `enabled_log.retention_policy`: removed

**`azurerm_monitor_diagnostic_setting`**
- [C] `enabled_log.retention_policy`: removed
- [C] `metric`: renamed → `enabled_metric`
- [C] `metric.retention_policy`: removed

**`azurerm_mssql_database`**
- [C] `long_term_retention_policy.immutable_backups_enabled`: removed
- [C] `threat_detection_policy.email_account_admins`: renamed → `threat_detection_policy.email_account_admins_enabled`
- [M] `enclave_type`: behaviour changed
- [M] `long_term_retention_policy.monthly_retention`: default changed ((none) -> PT0S) *(undocumented)*
- [M] `long_term_retention_policy.weekly_retention`: default changed ((none) -> PT0S)
- [M] `long_term_retention_policy.yearly_retention`: default changed ((none) -> PT0S) *(undocumented)*

**`azurerm_mssql_database_extended_auditing_policy`**
- [C] `storage_endpoint`: renamed → `blob_storage_endpoint`

**`azurerm_mssql_elasticpool`**
- [M] `enclave_type`: behaviour changed

**`azurerm_mssql_managed_database`**
- [C] `long_term_retention_policy.immutable_backups_enabled`: removed
- [M] `long_term_retention_policy.monthly_retention`: default changed ((none) -> PT0S) *(undocumented)*
- [M] `long_term_retention_policy.weekly_retention`: default changed ((none) -> PT0S)
- [M] `long_term_retention_policy.yearly_retention`: default changed ((none) -> PT0S) *(undocumented)*

**`azurerm_mssql_managed_instance`**
- [M] `proxy_override`: default changed ((none) -> Redirect)
- [L] `minimum_tls_version`: validation changed *(guide-only)*
- [L] `proxy_override`: validation changed

**`azurerm_mssql_managed_instance_transparent_data_encryption`**
- [C] `managed_hsm_key_id`: renamed → `key_vault_key_id`

**`azurerm_mssql_server`**
- [L] `minimum_tls_version`: validation changed *(guide-only)*

**`azurerm_mssql_server_extended_auditing_policy`**
- [C] `storage_endpoint`: renamed → `blob_storage_endpoint`

**`azurerm_mssql_server_security_alert_policy`**
- [C] `email_account_admins`: renamed → `email_account_admins_enabled`

**`azurerm_mssql_server_transparent_data_encryption`**
- [C] `managed_hsm_key_id`: renamed → `key_vault_key_id`

**`azurerm_mssql_virtual_machine`**
- [C] `auto_backup.encryption_enabled`: removed

**`azurerm_mysql_flexible_server`**
- [C] `customer_managed_key.managed_hsm_key_id`: renamed → `customer_managed_key.key_vault_key_id`
- [C] `public_network_access_enabled`: renamed → `public_network_access`

**`azurerm_netapp_volume`**
- [C] `export_policy_rule.protocols_enabled`: renamed → `export_policy_rule.protocol`
- [C] `mount_ip_addresses`: renamed → `mount_target`

**`azurerm_network_watcher_flow_log`**
- [C] `network_security_group_id`: renamed → `target_resource_id`

**`azurerm_nginx_deployment`**
- [C] `diagnose_support_enabled`: removed
- [C] `logging_storage_account`: renamed → `azurerm_monitor_diagnostic_setting`
- [C] `managed_resource_group`: removed

**`azurerm_oracle_exadata_infrastructure`**
- [L] `zones`: now optional *(undocumented)*

**`azurerm_orchestrated_virtual_machine_scale_set`**
- [C] `data_disk.ultra_ssd_disk_iops_read_write`: renamed → `data_disk.disk_iops_read_write`
- [C] `data_disk.ultra_ssd_disk_mbps_read_write`: renamed → `data_disk.disk_mbps_read_write`
- [C] `network_interface.enable_accelerated_networking`: renamed → `network_interface.accelerated_networking_enabled`
- [C] `network_interface.enable_ip_forwarding`: renamed → `network_interface.ip_forwarding_enabled`
- [C] `os_profile.windows_configuration.enable_automatic_updates`: renamed → `os_profile.windows_configuration.automatic_updates_enabled`
- [C] `sku_profile.vm_sizes`: renamed → `sku_profile.virtual_machine_size`

**`azurerm_palo_alto_next_generation_firewall_virtual_hub_local_rulestack`**
- [M] `plan_id`: default changed (panw-cloud-ngfw-payg -> panw-cngfw-payg)

**`azurerm_palo_alto_next_generation_firewall_virtual_hub_panorama`**
- [M] `plan_id`: default changed (panw-cloud-ngfw-payg -> panw-cngfw-payg)

**`azurerm_palo_alto_next_generation_firewall_virtual_network_local_rulestack`**
- [M] `plan_id`: default changed (panw-cloud-ngfw-payg -> panw-cngfw-payg)

**`azurerm_palo_alto_next_generation_firewall_virtual_network_panorama`**
- [M] `plan_id`: default changed (panw-cloud-ngfw-payg -> panw-cngfw-payg)

**`azurerm_policy_set_definition`**
- [C] `management_group_id`: renamed → `azurerm_management_group_policy_set_definition`

**`azurerm_powerbi_embedded`**
- [M] `mode`: default changed (Gen1 -> Gen2)

**`azurerm_private_dns_a_record`**
- [C] `resource_group_name`: renamed → `private_dns_zone_id`
- [C] `zone_name`: renamed → `private_dns_zone_id`

**`azurerm_private_dns_aaaa_record`**
- [C] `resource_group_name`: renamed → `private_dns_zone_id`
- [C] `zone_name`: renamed → `private_dns_zone_id`

**`azurerm_private_dns_cname_record`**
- [C] `resource_group_name`: renamed → `private_dns_zone_id`
- [C] `zone_name`: renamed → `private_dns_zone_id`

**`azurerm_private_dns_mx_record`**
- [C] `resource_group_name`: renamed → `private_dns_zone_id`
- [C] `zone_name`: renamed → `private_dns_zone_id`

**`azurerm_private_dns_ptr_record`**
- [C] `resource_group_name`: renamed → `private_dns_zone_id`
- [C] `zone_name`: renamed → `private_dns_zone_id`

**`azurerm_private_dns_srv_record`**
- [C] `resource_group_name`: renamed → `private_dns_zone_id`
- [C] `zone_name`: renamed → `private_dns_zone_id`

**`azurerm_private_dns_txt_record`**
- [C] `resource_group_name`: renamed → `private_dns_zone_id`
- [C] `zone_name`: renamed → `private_dns_zone_id`

**`azurerm_private_dns_zone_virtual_network_link`**
- [C] `private_dns_zone_name`: renamed → `private_dns_zone_id`
- [C] `resource_group_name`: renamed → `private_dns_zone_id`

**`azurerm_private_link_service`**
- [C] `enable_proxy_protocol`: renamed → `proxy_protocol_enabled`

**`azurerm_recovery_services_vault`**
- [C] `soft_delete_enabled`: removed

**`azurerm_redhat_openshift_cluster`**
- [L] `service_principal`: now optional *(undocumented)*

**`azurerm_redis_cache`**
- [L] `minimum_tls_version`: validation changed *(guide-only)*

**`azurerm_resource_group`**
- [L] `managed_by`: now ForceNew *(undocumented)*

**`azurerm_security_center_automation`**
- [M] `action.type`: behaviour changed

**`azurerm_sentinel_alert_rule_anomaly_built_in`**
- [L] `display_name`: now ForceNew *(undocumented)*
- [L] `name`: now ForceNew *(undocumented)*

**`azurerm_sentinel_alert_rule_fusion`**
- [C] `name`: removed

**`azurerm_sentinel_threat_intelligence_indicator`**
- [M] `description`: behaviour changed
- [M] `validate_until_utc`: computed changed (False -> True) *(undocumented)*
- [L] `display_name`: now ForceNew *(undocumented)*
- [L] `validate_from_utc`: now ForceNew *(undocumented)*

**`azurerm_servicebus_namespace`**
- [L] `minimum_tls_version`: validation changed *(guide-only)*

**`azurerm_site_recovery_protection_container_mapping`**
- [C] `automatic_update.enabled`: removed
- [M] `automatic_update.automation_account_id`: now required

**`azurerm_site_recovery_replicated_vm`**
- [C] `network_interface.failover_test_public_ip_address_id`: renamed → `network_interface.ip_configuration.failover_test_public_ip_address_id`
- [C] `network_interface.failover_test_static_ip`: renamed → `network_interface.ip_configuration.failover_test_static_ip`
- [C] `network_interface.failover_test_subnet_name`: renamed → `network_interface.ip_configuration.failover_test_subnet_name`
- [C] `network_interface.recovery_load_balancer_backend_address_pool_ids`: renamed → `network_interface.ip_configuration.recovery_load_balancer_backend_address_pool_ids`
- [C] `network_interface.recovery_public_ip_address_id`: renamed → `network_interface.ip_configuration.recovery_public_ip_address_id`
- [C] `network_interface.target_static_ip`: renamed → `network_interface.ip_configuration.target_static_ip`
- [C] `network_interface.target_subnet_name`: renamed → `network_interface.ip_configuration.target_subnet_name`
- [H] `network_interface`: type changed (TypeSet<block> -> TypeList<block>) *(undocumented)*
- [M] `network_interface.ip_configuration.name`: behaviour changed *(guide-only)*

**`azurerm_spring_cloud_connection`**
- [L] `client_type`: validation changed

**`azurerm_static_web_app`**
- [L] `identity.type`: validation changed *(guide-only)*

**`azurerm_storage_account`**
- [C] `customer_managed_key.managed_hsm_key_id`: renamed → `customer_managed_key.key_vault_key_id`
- [C] `queue_properties`: moved to resource → `azurerm_storage_account_queue_properties`
- [C] `static_website`: moved to resource → `azurerm_storage_account_static_website`
- [H] `public_network_access_enabled`: default changed (True -> (none)) *(undocumented)*
- [M] `allow_nested_items_to_be_public`: default changed (True -> False)
- [L] `min_tls_version`: validation changed *(guide-only)*

**`azurerm_storage_account_customer_managed_key`**
- [C] `key_name`: renamed → `key_vault_key_id`
- [C] `key_vault_id`: renamed → `key_vault_key_id`
- [C] `key_vault_uri`: renamed → `key_vault_key_id`
- [C] `key_version`: renamed → `key_vault_key_id`
- [C] `managed_hsm_key_id`: renamed → `key_vault_key_id`

**`azurerm_storage_blob`**
- [C] `storage_account_name`: renamed → `storage_container_id`
- [C] `storage_container_name`: renamed → `storage_container_id`

**`azurerm_storage_container`**
- [C] `resource_manager_id`: renamed → `id`
- [C] `storage_account_name`: renamed → `storage_account_id`

**`azurerm_storage_queue`**
- [C] `resource_manager_id`: renamed → `id`
- [C] `storage_account_name`: renamed → `storage_account_id`

**`azurerm_storage_share`**
- [C] `resource_manager_id`: renamed → `acl.id`
- [C] `storage_account_name`: renamed → `storage_account_id`

**`azurerm_storage_share_directory`**
- [C] `storage_share_id`: renamed → `storage_share_url`

**`azurerm_storage_share_file`**
- [C] `storage_share_id`: renamed → `storage_share_url`

**`azurerm_storage_table`**
- [C] `storage_account_name`: renamed → `storage_account_id`

**`azurerm_storage_table_entity`**
- [M] `storage_table_id`: behaviour changed *(guide-only)*

**`azurerm_subnet`**
- [C] `service_endpoints`: renamed → `service_endpoint`

**`azurerm_synapse_spark_pool`**
- [L] `spark_version`: validation changed *(guide-only)*

**`azurerm_virtual_network`**
- [C] `subnet.service_endpoints`: renamed → `subnet.service_endpoint`

**`azurerm_virtual_network_gateway`**
- [C] `enable_bgp`: renamed → `bgp_enabled`

**`azurerm_virtual_network_gateway_connection`**
- [C] `enable_bgp`: renamed → `bgp_enabled`

**`azurerm_web_application_firewall_policy`**
- [M] `policy_settings.file_upload_enforcement`: default changed (True -> False)

**`azurerm_windows_function_app`**
- [L] `site_config.remote_debugging_version`: validation changed *(guide-only)*

**`azurerm_windows_function_app_slot`**
- [L] `site_config.remote_debugging_version`: validation changed *(guide-only)*

**`azurerm_windows_virtual_machine`**
- [C] `enable_automatic_updates`: renamed → `automatic_updates_enabled`
- [H] `vm_agent_platform_updates_enabled`: shape/type changed *(guide-only)*

**`azurerm_windows_virtual_machine_scale_set`**
- [C] `automatic_os_upgrade_policy.disable_automatic_rollback`: renamed, POLARITY INVERTED → `automatic_os_upgrade_policy.automatic_rollback_enabled`
- [C] `automatic_os_upgrade_policy.enable_automatic_os_upgrade`: renamed → `automatic_os_upgrade_policy.automatic_os_upgrade_enabled`
- [C] `data_disk.ultra_ssd_disk_iops_read_write`: renamed → `data_disk.disk_iops_read_write`
- [C] `data_disk.ultra_ssd_disk_mbps_read_write`: renamed → `data_disk.disk_mbps_read_write`
- [C] `enable_automatic_updates`: renamed → `automatic_updates_enabled`
- [C] `network_interface.enable_accelerated_networking`: renamed → `network_interface.accelerated_networking_enabled`
- [C] `network_interface.enable_ip_forwarding`: renamed → `network_interface.ip_forwarding_enabled`

**`azurerm_windows_web_app`**
- [M] `virtual_network_image_pull_enabled`: default changed ((none) -> False)
- [L] `site_config.remote_debugging_version`: validation changed *(guide-only)*

**`azurerm_windows_web_app_slot`**
- [M] `virtual_network_image_pull_enabled`: default changed ((none) -> False)
- [L] `site_config.remote_debugging_version`: validation changed *(guide-only)*

## 4. Data sources

Removed: `azurerm_app_service`, `azurerm_app_service_plan`, `azurerm_batch_certificate`, `azurerm_function_app`, `azurerm_postgresql_server`, `azurerm_redis_enterprise_database`. Another 96 attribute changes span 44 data sources (mostly mirroring the resource renames). They are in the JSON and CSV with object_kind = data_source. They affect policies only if rules read data-source entries (mode == "data") from plan JSON.

## 5. New resource types in 5.x (ungoverned by default)

`azurerm_oracle_autonomous_database_cross_region_disaster_recovery`, `azurerm_playwright_workspace`, `azurerm_storage_discovery_workspace`

## Limits

- 48 guide items are behaviour changes the schema cannot show, such as validation and ID-format rules. They are marked *likely* and taken from the guide text.
- Newly added optional attributes are excluded because they are not breaking. They are counted in the schema comparison only.
- This report is static analysis. Confirm by running the policy set against `terraform show -json` plan output generated under both provider versions and comparing the allow/deny decisions.

**Sources:** [5.0 upgrade guide @ v5.10.0](https://github.com/hashicorp/terraform-provider-azurerm/blob/v5.10.0/website/docs/guides/5.0-upgrade-guide.html.markdown), [schema v4.81.0](https://github.com/hashicorp/terraform-provider-azurerm/blob/v4.81.0/.release/provider-schema.json), [schema v5.10.0](https://github.com/hashicorp/terraform-provider-azurerm/blob/v5.10.0/.release/provider-schema.json), [CHANGELOG @ v5.10.0](https://github.com/hashicorp/terraform-provider-azurerm/blob/v5.10.0/CHANGELOG.md)
