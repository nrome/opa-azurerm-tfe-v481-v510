#!/usr/bin/env python3
"""
Compare the azurerm resource types used in your repo against v5.10.

Input (--repo-types) can be any of:
  - policy_refs.csv from extract_policy_refs.py (uses the resource_type column)
  - a .json list of type names, or {"resource_types": [...]}
  - a .txt file, one type per line
  - a directory: every "azurerm_*" string in *.rego / *.tf / *.json files is collected

Usage:
    python compare_resource_types.py --repo-types ./policies \
        --types azurerm_5.10_resource_types.json \
        [--changes azurerm_4.81_to_5.10_changes.json] --out type_comparison.json
"""
import argparse, csv, json, os, re
from collections import defaultdict

TYPE_RE = re.compile(r"\bazurerm_[a-z0-9_]+\b")


def read_repo_types(src):
    found = defaultdict(set)  # type -> files
    if os.path.isdir(src):
        for root, _, files in os.walk(src):
            for fn in files:
                if fn.endswith((".rego", ".tf", ".json", ".yaml", ".yml")):
                    p = os.path.join(root, fn)
                    for t in TYPE_RE.findall(open(p, encoding="utf-8", errors="replace").read()):
                        found[t].add(os.path.relpath(p, src))
    elif src.endswith(".csv"):
        for r in csv.DictReader(open(src, encoding="utf-8")):
            t = (r.get("resource_type") or "").strip()
            if t.startswith("azurerm_"):
                found[t].add(r.get("file", ""))
    elif src.endswith(".json"):
        d = json.load(open(src, encoding="utf-8"))
        for t in (d.get("resource_types", []) if isinstance(d, dict) else d):
            found[t].add(src)
    else:
        for line in open(src, encoding="utf-8"):
            for t in TYPE_RE.findall(line):
                found[t].add(src)
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo-types", required=True)
    ap.add_argument("--types", required=True, help="azurerm_5.10_resource_types.json")
    ap.add_argument("--changes", help="azurerm_4.81_to_5.10_changes.json (adds per-type change detail)")
    ap.add_argument("--out", default="type_comparison.json")
    a = ap.parse_args()

    ref = json.load(open(a.types, encoding="utf-8"))
    new_r, new_d = set(ref["resource_types"]), set(ref["data_source_types"])
    removed = {x["type"]: x["replacement"] for x in ref["removed_resource_types"]}
    breaking = ref["resource_types_with_breaking_attribute_changes"]
    by_type = defaultdict(list)
    if a.changes:
        for e in json.load(open(a.changes, encoding="utf-8"))["changes"]:
            if e["object_kind"] == "resource" and e["attr_path"]:
                by_type[e["resource_type"]].append({k: e[k] for k in ("id", "severity", "change", "attr_path", "replacement")})

    repo = read_repo_types(a.repo_types)
    out = {"removed_in_5x": [], "attribute_breaking_changes": [], "unchanged": [],
           "data_source_only": [], "unknown_type": []}
    for t in sorted(repo):
        files = sorted(repo[t])
        if t in removed:
            out["removed_in_5x"].append({"type": t, "replacement": removed[t],
                                         "replacement_in_repo": [r for r in removed[t] if r in repo], "files": files})
        elif t in new_r:
            if t in breaking:
                out["attribute_breaking_changes"].append({"type": t, "breaking_change_count": breaking[t],
                                                          "changes": by_type.get(t, []), "files": files})
            else:
                out["unchanged"].append(t)
        elif t in new_d:
            out["data_source_only"].append({"type": t, "files": files})
        else:
            out["unknown_type"].append({"type": t, "files": files,
                                        "note": "not an azurerm 4.81/5.10 resource; typo, retired before 4.81, or not a type"})
    out["summary"] = {"repo_types": len(repo), "removed_in_5x": len(out["removed_in_5x"]),
                      "attribute_breaking_changes": len(out["attribute_breaking_changes"]),
                      "unchanged": len(out["unchanged"]), "data_source_only": len(out["data_source_only"]),
                      "unknown_type": len(out["unknown_type"])}
    json.dump(out, open(a.out, "w", encoding="utf-8"), indent=1)
    print(json.dumps(out["summary"], indent=1))
    for x in out["removed_in_5x"]:
        print(f"  REMOVED  {x['type']} -> {', '.join(x['replacement']) or '(no replacement)'}")


if __name__ == "__main__":
    main()
