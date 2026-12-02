#!/usr/bin/env python3
"""
Join your policy references against the old and new provider schemas and
produce a severity-ranked impact report.

Usage:
    python impact_report.py --refs policy_refs.csv \
        --old schema_4.81.0.json --new schema_5.10.0.json --out ./out
Outputs:
    out/impact.csv         one row per (policy ref, finding)
    out/impact_report.md   concise report for remediation review
"""
import argparse
import csv
import difflib
import os
from collections import Counter, defaultdict

from schema_lib import load_schema, plan_shape, resolve

SEV_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "REVIEW": 4, "OK": 5}

FINDINGS = {
    "TYPE_REMOVED": ("CRITICAL", "fail-open",
                     "Resource type gone in new version; rule matches nothing."),
    "ATTR_REMOVED": ("CRITICAL", "fail-open",
                     "Attribute path gone; rule reads undefined and silently passes."),
    "NESTING_CHANGED": ("HIGH", "fail-open / error",
                        "Block shape changed (array vs object); [_] iteration or direct access breaks."),
    "TYPE_CHANGED": ("HIGH", "false result / error",
                     "Value type changed; comparisons may never match or always match."),
    "NEW_RELATED_RESOURCE": ("MEDIUM", "coverage gap",
                             "New resource may now hold settings this policy checks on the parent."),
    "NEWLY_DEPRECATED": ("MEDIUM", "future fail-open",
                         "Deprecated in new version; will be removed in next major."),
    "BECAME_OPTIONAL": ("LOW", "semantic drift",
                        "Value can now be absent; check rules that assume presence."),
    "COMPUTED_CHANGED": ("LOW", "semantic drift",
                         "May be unknown at plan time; check after_unknown handling."),
    "PATH_NOT_IN_OLD": ("REVIEW", "already non-functional?",
                        "Path not in 4.x schema either: extraction noise, or rule is broken today."),
    "TYPE_NOT_IN_OLD": ("REVIEW", "unknown",
                        "Type not in 4.x resource schema (data source? typo? non-azurerm?)."),
    "UNASSOCIATED": ("REVIEW", "unknown",
                     "No resource type tied to this path; set resource_type in the refs CSV."),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refs", required=True)
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--out", default="out")
    ap.add_argument("--show-ok", action="store_true", help="include OK rows in impact.csv")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    old, new = load_schema(a.old), load_schema(a.new)
    O, N = old["resource"], new["resource"]
    added_types = sorted(set(N) - set(O))

    with open(a.refs, encoding="utf-8") as f:
        refs = list(csv.DictReader(f))

    results = []
    policy_types = set()

    def add(ref, code, hint="", old_v="", new_v=""):
        sev, mode, why = FINDINGS[code] if code in FINDINGS else ("OK", "", "")
        results.append({
            "severity": sev, "finding": code, "failure_mode": mode,
            "resource_type": ref["resource_type"], "attr_path": ref["attr_path"],
            "old": old_v, "new": new_v, "hint": hint, "why": why,
            "file": ref["file"], "rule": ref["rule"], "rule_line": ref.get("rule_line", ""), "line": ref["line"],
            "association": ref["association"],
        })

    for ref in refs:
        t, p = ref["resource_type"].strip(), ref["attr_path"].strip()
        if t == "*":
            add(ref, "UNASSOCIATED")
            continue
        if not t.startswith("azurerm_"):
            continue
        policy_types.add(t)
        if t not in O:
            add(ref, "TYPE_NOT_IN_OLD", "exists as data source" if t in old["data"] else "")
            continue
        if t not in N:
            c = difflib.get_close_matches(t, added_types, n=3, cutoff=0.7)
            add(ref, "TYPE_REMOVED", ("candidate: " + ", ".join(c)) if c else "see 5.0 upgrade guide")
            continue
        if not p:
            continue
        op, ohow = resolve(O[t], p)
        if op is None:
            add(ref, "PATH_NOT_IN_OLD")
            continue
        np_, nhow = resolve(N[t], p)
        if np_ is None:
            leaf = p.split(".")[-1]
            hints = [x for x in added_types if x.startswith(t + "_") and
                     any(seg.rstrip("s") in x for seg in p.split("."))]
            parent = p.rsplit(".", 1)[0] if "." in p else ""
            siblings = [k.split(".")[-1] for k in N[t]
                        if (k.rsplit(".", 1)[0] if "." in k else "") == parent]
            ren = difflib.get_close_matches(leaf, siblings, n=2, cutoff=0.6)
            h = []
            if hints:
                h.append("moved to resource? " + ", ".join(hints))
            if ren:
                h.append("renamed? " + ", ".join((parent + "." if parent else "") + r for r in ren))
            add(ref, "ATTR_REMOVED", "; ".join(h), O[t][op]["type"])
            continue
        # walk every segment of the path for shape changes (a parent block
        # changing list->single breaks the child path too)
        segs = op.split(".")
        flagged = False
        for i in range(1, len(segs) + 1):
            sp = ".".join(segs[:i])
            if sp not in O[t] or sp not in N[t]:
                continue
            ob, nb = O[t][sp], N[t][sp]
            if plan_shape(ob) != plan_shape(nb):
                add(ref, "NESTING_CHANGED", f"at {sp}", f"{ob['nesting']}/{plan_shape(ob)}",
                    f"{nb['nesting']}/{plan_shape(nb)}")
                flagged = True
        om, nm = O[t][op], N[t][np_]
        if om["type"] != nm["type"]:
            add(ref, "TYPE_CHANGED", "", om["type"], nm["type"]); flagged = True
        if not om["deprecated"] and nm["deprecated"]:
            add(ref, "NEWLY_DEPRECATED", "", "", nm["deprecated"]); flagged = True
        if om["required"] and not nm["required"]:
            add(ref, "BECAME_OPTIONAL"); flagged = True
        if om["computed"] != nm["computed"]:
            add(ref, "COMPUTED_CHANGED", "", str(om["computed"]), str(nm["computed"])); flagged = True
        if not flagged and a.show_ok:
            add(ref, "OK")

    # coverage gaps: new child resources of types the policies govern
    for t in sorted(policy_types):
        for x in added_types:
            if x.startswith(t + "_"):
                add({"resource_type": t, "attr_path": "", "file": "", "rule": "", "rule_line": "",
                     "line": "", "association": ""}, "NEW_RELATED_RESOURCE", f"new type: {x}")

    # de-duplicate identical findings coming from multiple refs of the same rule
    uniq, seen = [], set()
    for r in results:
        k = (r["finding"], r["resource_type"], r["attr_path"], r["file"], r["rule"], r["rule_line"], r["hint"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    uniq.sort(key=lambda r: (SEV_ORDER[r["severity"]], r["resource_type"], r["attr_path"], r["file"]))

    cols = ["severity", "finding", "failure_mode", "resource_type", "attr_path", "old", "new",
            "hint", "file", "rule", "line", "association", "why"]
    with open(os.path.join(a.out, "impact.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(uniq)

    write_md(a, uniq, refs, policy_types)
    print(f"{len(uniq)} findings -> {a.out}/impact.csv, {a.out}/impact_report.md")


def write_md(a, rows, refs, policy_types):
    sev = Counter(r["severity"] for r in rows)
    rules = {(r["file"], r["rule"], r.get("rule_line", "")) for r in refs}
    hit_rules = {(r["file"], r["rule"], r["rule_line"]) for r in rows
                 if r["severity"] in ("CRITICAL", "HIGH") and r["file"]}
    by_finding = Counter(r["finding"] for r in rows)
    md = []
    md.append(f"# AzureRM upgrade impact on OPA policy set\n")
    md.append(f"`{os.path.basename(a.old)}` -> `{os.path.basename(a.new)}`\n")
    md.append("## Summary\n")
    md.append(f"- Rules scanned: **{len(rules)}**; resource types referenced: **{len(policy_types)}**")
    md.append(f"- Rules with CRITICAL/HIGH findings: **{len(hit_rules)}**")
    md.append("- Findings by severity: " + ", ".join(f"{k} {sev[k]}" for k in SEV_ORDER if sev[k]))
    md.append("- Findings by type: " + ", ".join(f"{k} {v}" for k, v in by_finding.most_common()))
    md.append("\n**Fail-open findings (CRITICAL) produce no error at runtime. "
              "Each one is a control that silently stops enforcing after the upgrade.**\n")

    groups = defaultdict(list)
    for r in rows:
        groups[r["severity"]].append(r)
    for s in ("CRITICAL", "HIGH", "MEDIUM", "LOW", "REVIEW"):
        if not groups[s]:
            continue
        md.append(f"## {s}\n")
        md.append("| Finding | Resource type | Attribute path | Old -> New | Hint | Policy (file:rule:line) |")
        md.append("|---|---|---|---|---|---|")
        for r in groups[s]:
            change = f"{r['old']} -> {r['new']}" if (r["old"] or r["new"]) else ""
            loc = f"{os.path.basename(r['file'])}:{r['rule']}:{r['line']}" if r["file"] else "-"
            md.append(f"| {r['finding']} | `{r['resource_type']}` | `{r['attr_path'] or '-'}` | "
                      f"{change.replace('|', '/')} | {r['hint']} | {loc} |")
        md.append("")
    md.append("## Not covered by this analysis\n")
    md.append("- Default-value changes (not in schema JSON): check the 5.0 upgrade guide and 5.1-5.10 CHANGELOG.")
    md.append("- Provider-level config changes (e.g. resource provider registration, enhanced validation) "
              "unless your policies inspect provider configuration.")
    md.append("- Runtime confirmation: run the policy set against plan JSON from both versions and diff decisions.")
    with open(os.path.join(a.out, "impact_report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")


if __name__ == "__main__":
    main()
