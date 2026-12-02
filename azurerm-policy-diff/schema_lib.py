"""Shared helpers: load and flatten `terraform providers schema -json` output."""
import json

# Paths in Terraform plan JSON drop list/set indices, so a flattened path like
# "network_rules.default_action" is what a Rego rule reads as
# after.network_rules[_].default_action.


def load_schema(path):
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    ps = d.get("provider_schemas", {})
    keys = [k for k in ps if k.rstrip("/").endswith("/azurerm")]
    if not keys:
        raise SystemExit(f"{path}: no azurerm provider schema found (keys: {list(ps)})")
    p = ps[keys[0]]
    return {
        "resource": {n: flatten(s.get("block", {})) for n, s in (p.get("resource_schemas") or {}).items()},
        "data": {n: flatten(s.get("block", {})) for n, s in (p.get("data_source_schemas") or {}).items()},
        "deprecated_types": {n for n, s in (p.get("resource_schemas") or {}).items()
                             if _dep(s.get("block", {}))},
    }


def _dep(obj):
    if obj.get("deprecated"):
        return "flag"
    if "deprecat" in (obj.get("description") or "").lower():
        return "description"
    return ""


def flatten(block, prefix="", out=None):
    out = {} if out is None else out
    for name, a in (block.get("attributes") or {}).items():
        path = prefix + name
        nt = a.get("nested_type")
        out[path] = {
            "kind": "attribute",
            "type": json.dumps(a["type"]) if "type" in a else f"nested_{nt.get('nesting_mode', '')}",
            "nesting": nt.get("nesting_mode", "") if nt else "",
            "max_items": "",
            "required": bool(a.get("required")),
            "computed": bool(a.get("computed")),
            "deprecated": _dep(a),
            "leaf": nt is None,
        }
        if nt:
            flatten(nt, path + ".", out)
    for name, b in (block.get("block_types") or {}).items():
        path = prefix + name
        inner = b.get("block", {})
        out[path] = {
            "kind": "block",
            "type": "block",
            "nesting": b.get("nesting_mode", ""),
            "max_items": b.get("max_items", 0),
            "required": (b.get("min_items") or 0) > 0,
            "computed": False,
            "deprecated": _dep(inner),
            "leaf": False,
        }
        flatten(inner, path + ".", out)
    return out


def resolve(flat, path):
    """Return (matched_path, how). how in {'exact','via_map_or_object', None}.

    A policy path like tags.environment resolves through the `tags` map attribute.
    """
    if path in flat:
        return path, "exact"
    segs = path.split(".")
    for i in range(len(segs) - 1, 0, -1):
        pre = ".".join(segs[:i])
        if pre in flat:
            meta = flat[pre]
            if meta["kind"] == "attribute" and meta["leaf"]:
                return pre, "via_map_or_object"
            return None, None
    return None, None


def plan_shape(meta):
    """How the value looks in plan JSON: object vs array matters for Rego paths."""
    if meta["kind"] == "block" or meta["nesting"]:
        return "object" if meta["nesting"] in ("single", "group") else (
            "map" if meta["nesting"] == "map" else "array")
    return "scalar_or_collection"
