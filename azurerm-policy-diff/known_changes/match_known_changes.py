#!/usr/bin/env python3
"""
Match your extracted policy references against the known-changes JSON list.
Works without the provider schemas (no terraform/registry access needed).

Usage:
    python match_known_changes.py --refs policy_refs.csv \
        --known azurerm_4.81_to_5.10_known_changes.json --out known_matches.json
Also writes known_matches.md (concise table, CRITICAL first).
"""
import argparse
import csv
import json
import os

ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


def matches(entry, rtype, rpath):
    # data sources only match refs written as data.<type>; provider entries as provider.azurerm
    want = {"data_source": "data." + entry["resource_type"]}.get(entry["object_kind"], entry["resource_type"])
    if want != rtype:
        return False
    ep = entry["attr_path"]
    if ep is None:                 # type-level change: every ref on the type
        return True
    return rpath == ep or rpath.startswith(ep + ".")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--refs", required=True)
    ap.add_argument("--known", required=True)
    ap.add_argument("--out", default="known_matches.json")
    ap.add_argument("--min-confidence", choices=["guessing", "likely", "certain"], default="guessing")
    a = ap.parse_args()
    rank = {"guessing": 0, "likely": 1, "certain": 2}
    known = [e for e in json.load(open(a.known, encoding="utf-8"))["changes"]
             if rank[e["confidence"]] >= rank[a.min_confidence]]
    refs = list(csv.DictReader(open(a.refs, encoding="utf-8")))

    hits = {}
    for r in refs:
        t, p = r["resource_type"].strip(), r["attr_path"].strip()
        for e in known:
            if matches(e, t, p):
                h = hits.setdefault(e["id"], {**{k: e[k] for k in (
                    "id", "severity", "change", "resource_type", "attr_path", "replacement",
                    "policy_failure_mode", "rego_remediation", "note", "confidence", "plan_json_locations")},
                    "policy_refs": []})
                loc = {"file": r["file"], "rule": r["rule"], "line": r["line"], "ref_path": p}
                if loc not in h["policy_refs"]:
                    h["policy_refs"].append(loc)
    out = sorted(hits.values(), key=lambda h: (ORDER[h["severity"]], h["resource_type"], h["attr_path"] or ""))
    policy_types = sorted({r["resource_type"] for r in refs})
    summary = {
        "refs_scanned": len(refs),
        "policy_resource_types": len(policy_types),
        "known_changes_checked": len(known),
        "matched_changes": len(out),
        "by_severity": {s: sum(1 for h in out if h["severity"] == s) for s in ORDER},
        "rules_affected": len({(l["file"], l["rule"], l["line"]) for h in out for l in h["policy_refs"]}),
    }
    json.dump({"summary": summary, "matches": out}, open(a.out, "w", encoding="utf-8"), indent=2)

    md = ["# Known AzureRM 5.x changes hitting the policy set\n",
          "| Severity | Change | Resource type | Path | Replacement | Confidence | Policy refs |",
          "|---|---|---|---|---|---|---|"]
    for h in out:
        rep = h["replacement"]
        rep = ", ".join(rep) if isinstance(rep, list) else (rep or "")
        refs_s = "; ".join(f"{os.path.basename(l['file'])}:{l['line']}" for l in h["policy_refs"][:5])
        if len(h["policy_refs"]) > 5:
            refs_s += f" (+{len(h['policy_refs']) - 5})"
        md.append(f"| {h['severity']} | {h['change']} | `{h['resource_type']}` | `{h['attr_path'] or '(type)'}` | "
                  f"{rep} | {h['confidence']} | {refs_s} |")
    md.append(f"\n{json.dumps(summary)}\n")
    open(os.path.splitext(a.out)[0] + ".md", "w", encoding="utf-8").write("\n".join(md))
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
