#!/usr/bin/env python3
import json, csv, re
from collections import Counter, defaultdict

a = json.load(open("analysis.json"))
OLDS = json.load(open("schema_v4.81.0.json"))["providerSchema"]
NEWS = json.load(open("schema_v5.10.0.json"))["providerSchema"]
GUIDE_URL = "https://github.com/hashicorp/terraform-provider-azurerm/blob/v5.10.0/website/docs/guides/5.0-upgrade-guide.html.markdown"
SCHEMA_URL = "https://github.com/hashicorp/terraform-provider-azurerm/blob/{v}/.release/provider-schema.json"

SEV = {"TYPE_REMOVED": "CRITICAL", "ATTR_RENAMED": "CRITICAL", "ATTR_RENAMED_INVERTED": "CRITICAL",
       "ATTR_REMOVED": "CRITICAL", "ATTR_MOVED_TO_RESOURCE": "CRITICAL",
       "SHAPE_OR_TYPE_CHANGED": "HIGH", "TYPE_CHANGED": "HIGH", "MAX_ITEMS_CHANGED": "HIGH",
       "DEFAULT_CHANGED": "MEDIUM", "BECAME_REQUIRED": "MEDIUM", "BEHAVIOUR_CHANGED": "MEDIUM",
       "COMPUTED_CHANGED": "MEDIUM", "VALIDATION_CHANGED": "LOW", "BECAME_OPTIONAL": "LOW",
       "BECAME_FORCE_NEW": "LOW", "TYPE_ADDED": "INFO", "PROVIDER_CONFIG": "MEDIUM"}
MODE = {"CRITICAL": "fail-open: rules keyed on the old type/path match nothing after migration",
        "HIGH": "misfire: value shape or type changed; comparisons/iteration break",
        "MEDIUM": "semantic drift: unset values, defaults or unknowns change rule outcomes",
        "LOW": "rarely policy-relevant (validation now rejects earlier / replacement behaviour)",
        "INFO": "new type: ungoverned until a policy covers it"}
FIX = {"ATTR_RENAMED": "Read the new path; during cutover accept either path.",
       "ATTR_RENAMED_INVERTED": "Rename AND invert the comparison (disabled<->enabled). Add a test for each polarity.",
       "ATTR_REMOVED": "Retire or re-home the control (new resource / Azure Policy).",
       "ATTR_MOVED_TO_RESOURCE": "Add a rule on the new resource type; join to parent by ID if needed.",
       "TYPE_REMOVED": "Retarget rule to replacement type(s) and re-map attributes; retire if none.",
       "SHAPE_OR_TYPE_CHANGED": "Rewrite path/comparison for new shape.", "TYPE_CHANGED": "Rewrite for new type (e.g. set vs list ordering).",
       "MAX_ITEMS_CHANGED": "Iterate with [_] instead of [0].",
       "DEFAULT_CHANGED": "Re-baseline: unset values now plan differently; guard with object.get / after_unknown.",
       "COMPUTED_CHANGED": "Check after_unknown handling for unset values.",
       "BECAME_REQUIRED": "Remove absence-based branches.", "BEHAVIOUR_CHANGED": "Review rule semantics against guide text.",
       "VALIDATION_CHANGED": "Optional cleanup of now-unreachable branches.", "BECAME_OPTIONAL": "Guard with object.get.",
       "BECAME_FORCE_NEW": "No policy change; note replacement risk.", "TYPE_ADDED": "Decide whether policies must cover it.",
       "PROVIDER_CONFIG": "Only if policies inspect provider config."}

def plan_locs(t, p, kind):
    if kind == "provider":
        return {"configuration": f"configuration.provider_config.azurerm.expressions.{p}"}
    mode = "data" if kind == "data_source" else "managed"
    if not p:
        return {"resource_changes": f'resource_changes[_] where mode=="{mode}" and type=="{t}"',
                "planned_values": f'planned_values.root_module(.child_modules[_])*.resources[_] where type=="{t}"',
                "configuration": f'configuration.root_module(.module_calls[_].module)*.resources[_] where type=="{t}"'}
    arr = "[_].".join(p.split("."))
    return {"resource_changes.after": f"resource_changes[_].change.after.{arr}",
            "resource_changes.after_unknown": f"resource_changes[_].change.after_unknown.{arr}",
            "planned_values": f"planned_values.root_module(.child_modules[_])*.resources[_].values.{arr}",
            "configuration": f"configuration.root_module(.module_calls[_].module)*.resources[_].expressions.{arr}"}

entries = []
def add(**e):
    e["severity"] = e.get("severity") or SEV[e["change"]]
    e["policy_failure_mode"] = MODE[e["severity"]]
    e["rego_remediation"] = FIX.get(e["change"], "")
    e["match_key"] = f'{e["resource_type"]}|{e["attr_path"] or ""}'
    e["plan_json_locations"] = plan_locs(e["resource_type"], e["attr_path"], e["object_kind"])
    entries.append(e)

for g in a["guide"]:
    if g["verification"] == "no_impact":
        continue
    ch = g["change"]
    if g["type"] == "azurerm_machine_learning_datastore_fileshare":
        ch = "VALIDATION_CHANGED"
    conf = {"confirmed": "certain", "behavioural_only": "likely", "conflict": "likely", "unverified": "likely"}[g["verification"]]
    add(object_kind=g["kind"], resource_type=g["type"], attr_path=g.get("path"), change=ch,
        replacement=g.get("replacement") or [], documented=True,
        verification=("guide+schema" if g["verification"] == "confirmed" else "guide_only (behaviour not visible in schema)"),
        confidence=conf, evidence=g.get("evidence", []), guide_text=g["guide_text"],
        sources=[GUIDE_URL] + ([SCHEMA_URL.format(v="v5.10.0")] if conf == "certain" else []))

dflt = {(r["kind"], r["type"], r.get("path")) for r in a["undocumented"] if r["change"] == "DEFAULT_CHANGED"}
for r in a["undocumented"]:
    if r["change"] in ("ATTR_ADDED",):
        continue
    if r["change"] == "COMPUTED_CHANGED" and (r["kind"], r["type"], r.get("path")) in dflt:
        continue
    if r["change"] == "COMPUTED_CHANGED" and str(r.get("new")) == "False":
        continue  # computed -> not computed is benign unless paired with a default change
    sev = None
    note = ""
    if r["type"] == "azurerm_storage_account" and r.get("path") == "public_network_access_enabled":
        sev = "HIGH"
        note = ("Default `true` removed and attribute is Optional+Computed in 5.10: when unset, the value is unknown at plan "
                "(appears in after_unknown, absent from after). Rules comparing after.public_network_access_enabled silently pass.")
    if r["change"] == "ATTR_REMOVED" and r["type"] == "azurerm_federated_identity_credential":
        note = "Replaced in practice by required `user_assigned_identity_id` (parent ID instead of name)."
    if r["kind"] == "data_source" and not sev:
        sev = "LOW"
    add(object_kind=r["kind"], resource_type=r["type"], attr_path=r.get("path"), change=r["change"],
        replacement=[], documented=False, verification="schema_only (not in upgrade guide)", confidence="certain",
        evidence=[f'schema: {r.get("old","")} -> {r.get("new","")}'.strip()], guide_text="", note=note,
        severity=sev, sources=[SCHEMA_URL.format(v="v4.81.0"), SCHEMA_URL.format(v="v5.10.0")])

for p, txt in [("resource_provider_registrations", "default changed from `legacy` to `none`"),
               ("skip_provider_registration", "removed"),
               ("enhanced_validation", "moved inside `features`; location and RP validation disabled by default"),
               ("features.virtual_machine.graceful_shutdown", "removed (schema)")]:
    add(object_kind="provider", resource_type="provider.azurerm", attr_path=p, change="PROVIDER_CONFIG", replacement=[],
        documented=p != "features.virtual_machine.graceful_shutdown", verification="guide+schema", confidence="certain",
        evidence=[], guide_text=txt, sources=[GUIDE_URL])

# ---- errata: guide statements contradicted by the v5.10.0 schema ----
for e in entries:
    if e["resource_type"] == "azurerm_redis_enterprise_database" and e["change"] == "TYPE_REMOVED":
        e["replacement"] = ["azurerm_managed_redis"]
        e["note"] = ("GUIDE ERRATUM: guide names azurerm_managed_redis_database, which does not exist in 5.10; "
                     "databases are configured on azurerm_managed_redis.")
    if e["resource_type"] == "azurerm_cdn_frontdoor_rule" and (e["attr_path"] or "").startswith("actions.url_rewrite_action.") \
            and e["replacement"] and re.match(r"(actions\.)?url_redirect\.", e["replacement"][0]):
        fixed = "actions.url_rewrite." + e["replacement"][0].split("url_redirect.", 1)[1]
        e["note"] = f"GUIDE ERRATUM: guide says {e['replacement'][0]}; v5.10 schema has {fixed}."
        e["replacement"] = [fixed]
    if e["replacement"] == ["id"]:
        e["note"] = "`id` is implicit on every resource (not listed in schema); present in plan JSON."

order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
entries.sort(key=lambda e: (order[e["severity"]], e["object_kind"] != "resource", e["resource_type"], e["attr_path"] or ""))
for i, e in enumerate(entries, 1):
    e["id"] = f"AZRM-{i:04d}"
keys = ["id", "severity", "change", "object_kind", "resource_type", "attr_path", "replacement", "match_key",
        "documented", "verification", "confidence", "policy_failure_mode", "rego_remediation", "note",
        "guide_text", "evidence", "plan_json_locations", "sources"]
entries = [{k: e.get(k, "") for k in keys} for e in entries]

res = [e for e in entries if e["object_kind"] == "resource"]
counts = {"total": len(entries),
          "by_severity": dict(Counter(e["severity"] for e in entries)),
          "by_change": dict(Counter(e["change"] for e in entries)),
          "by_object_kind": dict(Counter(e["object_kind"] for e in entries)),
          "documented_vs_schema_only": dict(Counter("documented" if e["documented"] else "schema_only" for e in entries)),
          "resource_types_affected": len({e["resource_type"] for e in res})}
doc = {"schema_version": "2.0",
       "title": "AzureRM provider 4.81.0 -> 5.10.0: verified change list for OPA/Rego impact review",
       "generated": "2026-12-01",
       "method": ("Every 5.0 upgrade-guide item (tag v5.10.0) was parsed and cross-checked against the provider's released "
                  "schema exports (.release/provider-schema.json) at v4.81.0 and v5.10.0. confidence=certain means guide and "
                  "schema agree, or the change is a schema fact. 5.1-5.10 CHANGELOG has no breaking-change section."),
       "join_contract": {"key": "match_key = '<resource_type>|<attr_path>', attr_path dot-joined without list indices",
                         "prefix_rule": "a ref matches if its path equals attr_path or starts with attr_path + '.'; type-level entries (attr_path null) match every ref on the type",
                         "compatible_with": ["policy_refs.csv (extract_policy_refs.py)", "match_known_changes.py"]},
       "excluded": "Attributes newly added in 5.x (schema ATTR_ADDED, not breaking) and computed->non-computed flips with no default change.",
       "counts": counts, "changes": entries}
json.dump(doc, open("azurerm_4.81_to_5.10_changes.json", "w"), indent=1)

with open("azurerm_4.81_to_5.10_changes.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["id", "severity", "change", "object_kind", "resource_type", "attr_path", "replacement", "documented", "confidence", "note_or_guide_text"])
    for e in entries:
        w.writerow([e["id"], e["severity"], e["change"], e["object_kind"], e["resource_type"], e["attr_path"] or "",
                    "; ".join(e["replacement"]) if isinstance(e["replacement"], list) else e["replacement"],
                    e["documented"], e["confidence"], e["note"] or e["guide_text"]])

# ---------- resource type list ----------
old_r, new_r = set(OLDS["resources"]), set(NEWS["resources"])
old_d, new_d = set(OLDS["dataSources"]), set(NEWS["dataSources"])
repl = {e["resource_type"]: e["replacement"] for e in entries if e["change"] == "TYPE_REMOVED" and e["object_kind"] == "resource"}
repl_d = {e["resource_type"]: e["replacement"] for e in entries if e["change"] == "TYPE_REMOVED" and e["object_kind"] == "data_source"}
breaking = Counter(e["resource_type"] for e in res if e["change"] not in ("TYPE_REMOVED", "TYPE_ADDED") and e["severity"] in ("CRITICAL", "HIGH", "MEDIUM"))
types_doc = {
    "provider": "registry.terraform.io/hashicorp/azurerm", "version": "5.10.0", "compared_to": "4.81.0",
    "source": SCHEMA_URL.format(v="v5.10.0"),
    "counts": {"resource_types_5.10": len(new_r), "resource_types_4.81": len(old_r),
               "removed_resource_types": len(old_r - new_r), "added_resource_types": len(new_r - old_r),
               "resource_types_with_breaking_attribute_changes": len(breaking),
               "data_source_types_5.10": len(new_d), "removed_data_source_types": len(old_d - new_d)},
    "resource_types": sorted(new_r),
    "removed_resource_types": [{"type": t, "replacement": repl.get(t, [])} for t in sorted(old_r - new_r)],
    "added_resource_types": sorted(new_r - old_r),
    "resource_types_with_breaking_attribute_changes": dict(sorted(breaking.items())),
    "data_source_types": sorted(new_d),
    "removed_data_source_types": [{"type": t, "replacement": repl_d.get(t, [])} for t in sorted(old_d - new_d)],
}
json.dump(types_doc, open("azurerm_5.10_resource_types.json", "w"), indent=1)
print(json.dumps(counts, indent=1)); print(json.dumps(types_doc["counts"], indent=1))
