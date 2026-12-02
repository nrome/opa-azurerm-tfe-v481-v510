# Verified 4.81 -> 5.10 change list (reproducible)

Inputs (public): from github.com/hashicorp/terraform-provider-azurerm
  git show v4.81.0:.release/provider-schema.json > schema_v4.81.0.json
  git show v5.10.0:.release/provider-schema.json > schema_v5.10.0.json
  git show v5.10.0:website/docs/guides/5.0-upgrade-guide.html.markdown > guide_5.0.md

  python analyze.py schema_v4.81.0.json schema_v5.10.0.json guide_5.0.md   # -> analysis.json
  python build_outputs.py   # -> azurerm_4.81_to_5.10_changes.json/.csv, azurerm_5.10_resource_types.json
  python build_report.py    # -> AzureRM_4.81_to_5.10_Impact_Report.md

Compare your repo's resource types:
  python compare_resource_types.py --repo-types <policy dir | policy_refs.csv | list.txt> \
      --types azurerm_5.10_resource_types.json --changes azurerm_4.81_to_5.10_changes.json
Match attribute-level refs:
  python ../known_changes/match_known_changes.py --refs policy_refs.csv --known azurerm_4.81_to_5.10_changes.json
