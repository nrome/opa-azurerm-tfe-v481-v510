#!/usr/bin/env python3
import json
from collections import defaultdict, Counter

d = json.load(open("azurerm_4.81_to_5.10_changes.json"))
T = json.load(open("azurerm_5.10_resource_types.json"))
E = d["changes"]
c = d["counts"]
R = [e for e in E if e["object_kind"] == "resource"]
DS = [e for e in E if e["object_kind"] == "data_source"]

def rep(e):
    r = e["replacement"]
    return ", ".join(f"`{x}`" for x in r) if r else ""

SHORT = {"ATTR_RENAMED": "renamed", "ATTR_RENAMED_INVERTED": "renamed, POLARITY INVERTED", "ATTR_REMOVED": "removed",
         "ATTR_MOVED_TO_RESOURCE": "moved to resource", "SHAPE_OR_TYPE_CHANGED": "shape/type changed",
         "TYPE_CHANGED": "type changed", "MAX_ITEMS_CHANGED": "max items changed", "DEFAULT_CHANGED": "default changed",
         "COMPUTED_CHANGED": "computed changed", "BECAME_REQUIRED": "now required", "BEHAVIOUR_CHANGED": "behaviour changed",
         "VALIDATION_CHANGED": "validation changed", "BECAME_OPTIONAL": "now optional", "BECAME_FORCE_NEW": "now ForceNew"}

md = []
w = md.append
w("# AzureRM 4.81.0 → 5.10.0: Impact Report for the OPA Policy Set\n")
w("**Basis.** Every item in the official 5.0 upgrade guide (at tag `v5.10.0`) was parsed and cross-checked against the "
  "provider's released schema exports for `v4.81.0` and `v5.10.0`. The 5.1–5.10 changelogs contain no breaking-change section, "
  "so the guide plus the schema comparison covers 4.81 → 5.10. Companion files: `azurerm_4.81_to_5.10_changes.json` "
  "(machine-readable, joins against `policy_refs.csv`) and `azurerm_5.10_resource_types.json`.\n")

w("## Summary\n")
w("| Measure | Value |\n|---|---|")
w(f"| Resource types, 4.81 → 5.10 | {T['counts']['resource_types_4.81']} → {T['counts']['resource_types_5.10']} |")
w(f"| Resource types removed / added | {T['counts']['removed_resource_types']} / {T['counts']['added_resource_types']} |")
w(f"| Surviving resource types with breaking attribute changes | {T['counts']['resource_types_with_breaking_attribute_changes']} |")
w(f"| Total changes listed | {c['total']} ({c['by_object_kind'].get('resource',0)} resource, {c['by_object_kind'].get('data_source',0)} data source, {c['by_object_kind'].get('provider',0)} provider) |")
w("| By severity | " + ", ".join(f"{k} {c['by_severity'].get(k,0)}" for k in ("CRITICAL","HIGH","MEDIUM","LOW","INFO")) + " |")
conf = Counter(e["confidence"] for e in E)
w(f"| Confidence | certain {conf['certain']} (guide and schema agree, or a schema fact); likely {conf['likely']} (guide-only behaviour changes) |")
w(f"| Changes not in the upgrade guide (found by schema comparison only) | {c['documented_vs_schema_only'].get('schema_only',0)} |\n")
w("**Severity model.** CRITICAL means the rule fails open: a rule keyed on the old type or path matches nothing, no error is raised, and the pipeline stays green. "
  "HIGH means the value shape changed and comparisons misfire. MEDIUM means defaults, unknowns or requiredness changed how unset values plan. "
  "LOW means validation now rejects the value before the policy runs.\n")

w("## 1. Removed resource types (38)\n")
w("Rules on these types become dead code. Resources moved to the replacement types are ungoverned until rules are rewritten against the new schemas.\n")
w("| Removed type | Replacement |\n|---|---|")
for x in T["removed_resource_types"]:
    w(f"| `{x['type']}` | {', '.join('`'+r+'`' for r in x['replacement']) or '— (service retired)'} |")
w("")

w("## 2. Highest-risk attribute changes for policies\n")
w("### Settings moved to a separate resource\n")
for e in R:
    if e["change"] == "ATTR_MOVED_TO_RESOURCE":
        w(f"- `{e['resource_type']}.{e['attr_path']}` → {rep(e)}")
w("\n### Polarity-inverted renames (rename and invert the comparison)\n")
for e in R:
    if e["change"] == "ATTR_RENAMED_INVERTED":
        w(f"- `{e['resource_type']}`: `{e['attr_path']}` → {rep(e)}")
w("\n### Changes not documented in the upgrade guide (resources, MEDIUM and above)\n")
for e in R:
    if not e["documented"] and e["severity"] in ("CRITICAL", "HIGH", "MEDIUM"):
        w(f"- **{e['severity']}** `{e['resource_type']}.{e['attr_path']}`: {SHORT.get(e['change'], e['change'])} ({'; '.join(e['evidence'])}). {e['note']}")
w("\n### Errors in the official upgrade guide (corrected against the 5.10 schema)\n")
for e in E:
    if "GUIDE ERRATUM" in (e["note"] or ""):
        w(f"- `{e['resource_type']}{'.' + e['attr_path'] if e['attr_path'] else ''}` ({e['object_kind']}): {e['note'].replace('GUIDE ERRATUM: ', '')}")
w("\n### Provider-level\n")
for e in E:
    if e["object_kind"] == "provider":
        w(f"- `{e['attr_path']}`: {e['guide_text']}")
w("")

w("## 3. All resource attribute changes, by resource type\n")
w("Notation: path → replacement. Tags: **[C]** CRITICAL, **[H]** HIGH, **[M]** MEDIUM, **[L]** LOW; *(undocumented)* means found by schema comparison only; *(guide-only)* means a behaviour change not visible in the schema.\n")
by = defaultdict(list)
for e in R:
    if e["attr_path"] and e["change"] != "TYPE_REMOVED":
        by[e["resource_type"]].append(e)
for t in sorted(by):
    w(f"**`{t}`**")
    for e in sorted(by[t], key=lambda x: ("CHML".index(x["severity"][0]) if x["severity"][0] in "CHML" else 9, x["attr_path"])):
        tag = f"[{e['severity'][0]}]"
        extra = " *(undocumented)*" if not e["documented"] else (" *(guide-only)*" if e["confidence"] != "certain" else "")
        detail = f" → {rep(e)}" if rep(e) else ""
        if e["change"] in ("DEFAULT_CHANGED", "TYPE_CHANGED", "MAX_ITEMS_CHANGED", "COMPUTED_CHANGED") and e["evidence"]:
            ev = [x for x in e["evidence"] if "->" in x]
            if ev: detail += f" ({ev[0].replace('schema: ','').replace('schema default: ','')})"
        w(f"- {tag} `{e['attr_path']}`: {SHORT.get(e['change'], e['change'])}{detail}{extra}")
    w("")

w("## 4. Data sources\n")
w(f"Removed: {', '.join('`'+x['type']+'`' for x in T['removed_data_source_types'])}. "
  f"Another {len([e for e in DS if e['change']!='TYPE_REMOVED'])} attribute changes span {len({e['resource_type'] for e in DS if e['change']!='TYPE_REMOVED'})} data sources (mostly mirroring the resource renames). "
  "They are in the JSON and CSV with object_kind = data_source. They affect policies only if rules read data-source entries (mode == \"data\") from plan JSON.\n")

w("## 5. New resource types in 5.x (ungoverned by default)\n")
w(", ".join(f"`{t}`" for t in T["added_resource_types"]) + "\n")

w("## Limits\n")
w("- 48 guide items are behaviour changes the schema cannot show, such as validation and ID-format rules. They are marked *likely* and taken from the guide text.")
w("- Newly added optional attributes are excluded because they are not breaking. They are counted in the schema comparison only.")
w("- This report is static analysis. Confirm by running the policy set against `terraform show -json` plan output generated under both provider versions and comparing the allow/deny decisions.\n")
w("**Sources:** [5.0 upgrade guide @ v5.10.0](https://github.com/hashicorp/terraform-provider-azurerm/blob/v5.10.0/website/docs/guides/5.0-upgrade-guide.html.markdown), "
  "[schema v4.81.0](https://github.com/hashicorp/terraform-provider-azurerm/blob/v4.81.0/.release/provider-schema.json), "
  "[schema v5.10.0](https://github.com/hashicorp/terraform-provider-azurerm/blob/v5.10.0/.release/provider-schema.json), "
  "[CHANGELOG @ v5.10.0](https://github.com/hashicorp/terraform-provider-azurerm/blob/v5.10.0/CHANGELOG.md)")
open("AzureRM_4.81_to_5.10_Impact_Report.md", "w").write("\n".join(md) + "\n")
print(len(md), "lines")
