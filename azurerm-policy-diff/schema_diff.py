#!/usr/bin/env python3
"""
Full schema diff between two azurerm provider versions (every resource, not
just the ones your policies use). This is the "what changed in the provider"
catalogue.

Usage:
    python schema_diff.py schema_4.81.0.json schema_5.10.0.json --out ./out
Outputs:
    out/schema_diff.csv          one row per change
    out/schema_diff_summary.md   counts + removed/added resource types
"""
import argparse
import csv
import difflib
import os

from schema_lib import load_schema, plan_shape

FIELDS = ["object_kind", "resource_type", "path", "change", "old", "new", "hint"]


def diff_kind(kind, old, new, rows):
    o, n = old[kind], new[kind]
    removed = sorted(set(o) - set(n))
    added = sorted(set(n) - set(o))
    for t in removed:
        cands = difflib.get_close_matches(t, added, n=3, cutoff=0.75)
        rows.append([kind, t, "", "TYPE_REMOVED", "", "",
                     ("possible replacement: " + ", ".join(cands)) if cands else ""])
    for t in added:
        rows.append([kind, t, "", "TYPE_ADDED", "", "", ""])
    for t in sorted(set(o) & set(n)):
        fo, fn = o[t], n[t]
        rem_paths = sorted(set(fo) - set(fn))
        add_paths = sorted(set(fn) - set(fo))
        rem_top = {p for p in rem_paths if not any(p.startswith(r + ".") for r in rem_paths)}
        for p in rem_paths:
            if p not in rem_top:
                continue  # child of a removed block; parent row covers it
            hints = []
            leaf = p.split(".")[-1]
            moved = [a for a in added if a.startswith(t + "_") and leaf.rstrip("s") in a]
            if moved:
                hints.append("possibly moved to resource: " + ", ".join(moved))
            parent = p.rsplit(".", 1)[0] + "." if "." in p else ""
            siblings = [a.split(".")[-1] for a in add_paths
                        if (a.rsplit(".", 1)[0] + "." if "." in a else "") == parent]
            ren = difflib.get_close_matches(leaf, siblings, n=2, cutoff=0.6)
            if ren:
                hints.append("possible rename to: " + ", ".join(parent + r for r in ren))
            rows.append([kind, t, p, "ATTR_REMOVED", fo[p]["type"], "", "; ".join(hints)])
        for p in add_paths:
            if any(p.startswith(a + ".") for a in add_paths):
                continue
            rows.append([kind, t, p, "ATTR_ADDED", "", fn[p]["type"],
                         "required" if fn[p]["required"] else ""])
        for p in sorted(set(fo) & set(fn)):
            a, b = fo[p], fn[p]
            if a["type"] != b["type"]:
                rows.append([kind, t, p, "TYPE_CHANGED", a["type"], b["type"], ""])
            if plan_shape(a) != plan_shape(b) or a["nesting"] != b["nesting"]:
                rows.append([kind, t, p, "NESTING_CHANGED",
                             f"{a['nesting']} ({plan_shape(a)})", f"{b['nesting']} ({plan_shape(b)})",
                             "Rego path shape changes ([_] vs direct access)"])
            if not a["required"] and b["required"]:
                rows.append([kind, t, p, "BECAME_REQUIRED", "", "", ""])
            if a["required"] and not b["required"]:
                rows.append([kind, t, p, "BECAME_OPTIONAL", "", "",
                             "absent value now possible; check policies assuming presence"])
            if a["computed"] != b["computed"]:
                rows.append([kind, t, p, "COMPUTED_CHANGED", str(a["computed"]), str(b["computed"]),
                             "value may be unknown at plan time"])
            if not a["deprecated"] and b["deprecated"]:
                rows.append([kind, t, p, "NEWLY_DEPRECATED", "", b["deprecated"],
                             "expect removal in next major"])
    return removed, added


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("old")
    ap.add_argument("new")
    ap.add_argument("--out", default="out")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    old, new = load_schema(a.old), load_schema(a.new)
    rows = []
    rr, ra = diff_kind("resource", old, new, rows)
    dr, da = diff_kind("data", old, new, rows)

    with open(os.path.join(a.out, "schema_diff.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(FIELDS)
        w.writerows(rows)

    counts = {}
    for r in rows:
        counts[(r[0], r[3])] = counts.get((r[0], r[3]), 0) + 1
    with open(os.path.join(a.out, "schema_diff_summary.md"), "w", encoding="utf-8") as f:
        f.write(f"# AzureRM schema diff: {os.path.basename(a.old)} -> {os.path.basename(a.new)}\n\n")
        f.write(f"Resources: {len(old['resource'])} -> {len(new['resource'])}  |  "
                f"Data sources: {len(old['data'])} -> {len(new['data'])}\n\n")
        f.write("| Object | Change | Count |\n|---|---|---|\n")
        for (k, c), v in sorted(counts.items()):
            f.write(f"| {k} | {c} | {v} |\n")
        f.write("\n## Removed resource types\n\n")
        f.write("\n".join(f"- `{t}`" for t in rr) or "_none_")
        f.write("\n\n## Added resource types\n\n")
        f.write("\n".join(f"- `{t}`" for t in ra) or "_none_")
        f.write("\n\n> Schema JSON carries no default values. Default-value changes must be "
                "taken from the 5.0 upgrade guide and 5.x CHANGELOG by hand.\n")
    print(f"{len(rows)} changes -> {a.out}/schema_diff.csv, {a.out}/schema_diff_summary.md")


if __name__ == "__main__":
    main()
