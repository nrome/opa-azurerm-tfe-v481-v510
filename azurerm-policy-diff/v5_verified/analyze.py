#!/usr/bin/env python3
"""Cross-check the official 5.0 upgrade guide against the released schema exports
(.release/provider-schema.json) for v4.81.0 and v5.10.0."""
import json, re, sys
from collections import Counter, defaultdict

OLD, NEW, GUIDE = sys.argv[1:4]

# ---------------- schema ----------------
def flatten(schema, prefix="", out=None):
    out = {} if out is None else out
    for name, f in schema.items():
        p = prefix + name
        e = f.get("elem")
        block = isinstance(e, dict) and "schema" in e
        out[p] = {
            "type": f.get("type"),
            "elem": (None if not isinstance(e, dict) else ("block" if block else e.get("type"))),
            "required": bool(f.get("required")), "optional": bool(f.get("optional")),
            "computed": bool(f.get("computed")), "forceNew": bool(f.get("forceNew")),
            "default": f.get("default", None), "has_default": "default" in f,
            "maxItems": f.get("maxItems", 0), "block": block,
        }
        if block:
            flatten(e["schema"], p + ".", out)
    return out

def load(path):
    d = json.load(open(path))["providerSchema"]
    return ({t: flatten(r["schema"]) for t, r in d["resources"].items()},
            {t: flatten(r["schema"]) for t, r in d["dataSources"].items()},
            flatten(d["schema"]))

oR, oD, oP = load(OLD)
nR, nD, nP = load(NEW)

def sig(m):
    return f'{m["type"]}' + (f'<{m["elem"]}>' if m["elem"] else "")

def schema_diff(o, n, kind):
    rows = []
    for t in sorted(set(o) - set(n)):
        rows.append(dict(kind=kind, type=t, path=None, change="TYPE_REMOVED"))
    for t in sorted(set(n) - set(o)):
        rows.append(dict(kind=kind, type=t, path=None, change="TYPE_ADDED"))
    for t in sorted(set(o) & set(n)):
        fo, fn = o[t], n[t]
        rem = sorted(set(fo) - set(fn)); add = sorted(set(fn) - set(fo))
        for p in rem:
            if any(p.startswith(r + ".") for r in rem): continue
            rows.append(dict(kind=kind, type=t, path=p, change="ATTR_REMOVED", old=sig(fo[p])))
        for p in add:
            if any(p.startswith(a + ".") for a in add): continue
            rows.append(dict(kind=kind, type=t, path=p, change="ATTR_ADDED", new=sig(fn[p]),
                             detail="required" if fn[p]["required"] else ""))
        for p in sorted(set(fo) & set(fn)):
            a, b = fo[p], fn[p]
            if sig(a) != sig(b):
                rows.append(dict(kind=kind, type=t, path=p, change="TYPE_CHANGED", old=sig(a), new=sig(b)))
            if a["maxItems"] != b["maxItems"] and (a["block"] or b["block"]):
                rows.append(dict(kind=kind, type=t, path=p, change="MAX_ITEMS_CHANGED", old=a["maxItems"], new=b["maxItems"]))
            if not a["required"] and b["required"]:
                rows.append(dict(kind=kind, type=t, path=p, change="BECAME_REQUIRED"))
            if a["required"] and not b["required"]:
                rows.append(dict(kind=kind, type=t, path=p, change="BECAME_OPTIONAL"))
            if (a["has_default"], a["default"]) != (b["has_default"], b["default"]):
                rows.append(dict(kind=kind, type=t, path=p, change="DEFAULT_CHANGED",
                                 old=a["default"] if a["has_default"] else "(none)",
                                 new=b["default"] if b["has_default"] else "(none)"))
            if a["computed"] != b["computed"]:
                rows.append(dict(kind=kind, type=t, path=p, change="COMPUTED_CHANGED", old=a["computed"], new=b["computed"]))
            if not a["forceNew"] and b["forceNew"]:
                rows.append(dict(kind=kind, type=t, path=p, change="BECAME_FORCE_NEW"))
    return rows

sdiff = schema_diff(oR, nR, "resource") + schema_diff(oD, nD, "data_source")

# ---------------- guide ----------------
lines = open(GUIDE, encoding="utf-8").read().splitlines()
section, cur, bullets = None, None, []
SECT = {"## Removed Resources": "removed_resource", "## Removed Data Sources": "removed_data_source",
        "## Breaking Changes in Resources": "resource", "## Breaking Changes in Data Sources": "data_source"}
buf = None
in_code = False
for ln in lines:
    if ln.startswith("```"):
        in_code = not in_code; continue
    if in_code: continue
    if ln.startswith("## "):
        section = SECT.get(ln.strip()); cur = None; continue
    m = re.match(r"^### `(azurerm_[a-z0-9_]+)`", ln)
    if m and section:
        cur = m.group(1); continue
    if section and cur and (re.match(r"^\s*[\*\-] ", ln) or (ln.strip() and not ln.startswith(("#", "-->", "~>", "|", "---", "<")) and not ln.startswith("  ") and "`" in ln and not ln.strip().startswith("---"))):
        buf = {"section": section, "type": cur, "text": re.sub(r"^\s*[\*\-] ", "", ln).strip()}
        bullets.append(buf); continue
    if buf and ln.strip() and not ln.startswith("#") and section and cur and ln.startswith("  "):
        buf["text"] += " " + ln.strip()

def classify(b):
    t, s = b["text"], b["section"]
    ticks = re.findall(r"`([^`]+)`", t)
    out = {"guide_text": t}
    if s in ("removed_resource", "removed_data_source"):
        out["change"] = "TYPE_REMOVED"
        m = re.search(r"superseded by (.*?)(?: and has been| has been|$)", t)
        out["replacement"] = re.findall(r"`(azurerm_[a-z0-9_]+)`", m.group(1)) if m else []
        out["path"] = None
        return out
    path = ticks[0] if ticks else None
    m1 = re.search(r"`([^`]+)` block's `([^`]+)` (?:property|block)", t)
    m2 = re.search(r"`([^`]+)` (?:property|block) (?:in|within) the `([^`]+)` block", t)
    mval = re.search(r"`([^`]+)` value (?:for|of) the `([^`]+)` property", t)
    if m1: path = m1.group(1) + "." + m1.group(2)
    elif m2: path = m2.group(2) + "." + m2.group(1)
    elif mval: path = mval.group(2)
    out["path"] = path
    low = re.sub(r"`[^`]*`", "X", t).lower()
    m = re.search(r"(?:in favou?r of|renamed to) (?:the )?`([^`]+)`", t)
    if mval:
        out["change"] = "VALIDATION_CHANGED"
    elif m and ("removed" in low or "renamed" in low):
        rep = m.group(1)
        if path and "." in path and "." not in rep and not rep.startswith("azurerm_"):
            rep = path.rsplit(".", 1)[0] + "." + rep
        out["change"] = "ATTR_RENAMED"; out["replacement"] = [rep]
        a, bb = path or "", rep
        if (re.search(r"disabl", a) and re.search(r"enabl", bb)) or (re.search(r"enabl", a) and re.search(r"disabl", bb)):
            out["change"] = "ATTR_RENAMED_INVERTED"
    elif re.search(r"(new|separate|dedicated) `?azurerm_|moved to|has been split", t, re.I) and re.search(r"`azurerm_[a-z0-9_]+`", t):
        out["change"] = "ATTR_MOVED_TO_RESOURCE"
        out["replacement"] = [x for x in re.findall(r"`(azurerm_[a-z0-9_]+)`", t) if x != b["type"]]
    elif "removed" in low:
        others = [x for x in re.findall(r"`(azurerm_[a-z0-9_]+)`", t) if x != b["type"]]
        if others and re.search(r"use|instead|favou?r|replac|superseded|managed (via|using|by)|separate", low):
            out["change"] = "ATTR_MOVED_TO_RESOURCE"; out["replacement"] = others
        else:
            out["change"] = "ATTR_REMOVED"
    elif "now required" in low or "is now required" in low or "must now be" in low:
        out["change"] = "BECAME_REQUIRED"
    elif "default" in low:
        out["change"] = "DEFAULT_CHANGED"
    elif "renamed" in low:
        out["change"] = "ATTR_RENAMED"; out["replacement"] = ticks[1:2]
    elif re.search(r"no longer (accepts|supports)|possible values|validat", low):
        out["change"] = "VALIDATION_CHANGED"
    elif re.search(r"type|list|set|block", low):
        out["change"] = "SHAPE_OR_TYPE_CHANGED"
    else:
        out["change"] = "BEHAVIOUR_CHANGED"
    return out

guide = []
for b in bullets:
    c = classify(b)
    kind = "data_source" if b["section"] in ("data_source", "removed_data_source") else "resource"
    guide.append({"kind": kind, "type": b["type"], **c})

# ---------------- cross-check ----------------
def schema_for(kind, ver):
    return (oR if kind == "resource" else oD) if ver == "old" else (nR if kind == "resource" else nD)

def norm_path(p):
    return re.sub(r"\[\d+\]|\.0\.", ".", p).strip(".") if p else p

matched_sdiff = set()
sindex = defaultdict(list)
for i, r in enumerate(sdiff):
    sindex[(r["kind"], r["type"], r["path"])].append(i)

def resolve_suffix(flat, p):
    if p is None or p in flat: return p
    c = [x for x in flat if x.endswith("." + p)]
    return c[0] if len(c) == 1 else p

for g in guide:
    k, t, p = g["kind"], g["type"], norm_path(g.get("path"))
    O, N = schema_for(k, "old"), schema_for(k, "new")
    if t in O and p and p not in O[t]:
        p = resolve_suffix(O[t], p)
    if g.get("replacement") and t in N:
        g["replacement"] = [r if r.startswith("azurerm_") else resolve_suffix(N[t], norm_path(r)) for r in g["replacement"]]
    g["path"] = p
    ev = []
    if g["change"] == "TYPE_REMOVED":
        ok = t in O and t not in N
        ev.append(f"schema: type {'removed' if ok else ('absent in 4.81 (already gone; no impact)' if t not in O else 'STILL PRESENT in 5.10')}")
        for i in sindex.get((k, t, None), []): matched_sdiff.add(i)
        for rep in g.get("replacement", []):
            ev.append(f"replacement {rep}: {'present' if rep in N else 'NOT FOUND'} in 5.10")
        g["verification"] = "confirmed" if ok else ("no_impact" if t not in O else "conflict")
    elif p and t in O:
        inO = p in O[t]; inN = t in N and p in N[t]
        if g["change"] in ("ATTR_REMOVED", "ATTR_RENAMED", "ATTR_RENAMED_INVERTED", "ATTR_MOVED_TO_RESOURCE"):
            ok = inO and not inN
            ev.append(f"schema: path {'removed' if ok else ('not in 4.81' if not inO else 'STILL PRESENT in 5.10')}")
            for rep in g.get("replacement", []) or []:
                rp = norm_path(rep)
                if rp.startswith("azurerm_"):
                    ev.append(f"{rep}: {'present' if rp in N else 'NOT FOUND'}")
                else:
                    ev.append(f"{rep}: {'present' if t in N and rp in N[t] else 'NOT FOUND'} in 5.10")
            # mark the schema rows (path and its ancestors-of-removal) as explained
            for i in sindex.get((k, t, p), []): matched_sdiff.add(i)
            g["verification"] = "confirmed" if ok else ("no_impact" if not inO else "conflict")
        elif g["change"] == "BECAME_REQUIRED":
            ok = inN and N[t][p]["required"] and not (inO and O[t][p]["required"])
            for i in sindex.get((k, t, p), []):
                if sdiff[i]["change"] in ("BECAME_REQUIRED", "ATTR_ADDED"): matched_sdiff.add(i)
            g["verification"] = "confirmed" if ok else "unverified"
        elif g["change"] == "DEFAULT_CHANGED":
            hits = [i for i in sindex.get((k, t, p), []) if sdiff[i]["change"] in ("DEFAULT_CHANGED", "COMPUTED_CHANGED")]
            for i in hits:
                matched_sdiff.add(i); ev.append(f"schema default: {sdiff[i]['old']} -> {sdiff[i]['new']}")
            g["verification"] = "confirmed" if hits else "unverified"
        else:
            hits = sindex.get((k, t, p), [])
            for i in hits:
                matched_sdiff.add(i); ev.append(f"schema: {sdiff[i]['change']} {sdiff[i].get('old','')}->{sdiff[i].get('new','')}")
            g["verification"] = "confirmed" if hits else "behavioural_only"
    else:
        g["verification"] = "unverified"
        if t not in O: ev.append("type not in 4.81 schema")
    g["evidence"] = ev

# replacement-target additions explained by guide renames
for g in guide:
    for rep in g.get("replacement", []) or []:
        rp = norm_path(rep)
        key = (g["kind"], rp, None) if rp.startswith("azurerm_") else (g["kind"], g["type"], rp)
        for i in sindex.get(key, []): matched_sdiff.add(i)

undocumented = [r for i, r in enumerate(sdiff) if i not in matched_sdiff]

json.dump({"guide": guide, "schema_diff": sdiff, "undocumented": undocumented,
           "provider_schema_removed": sorted(set(oP) - set(nP)),
           "provider_schema_added": sorted(set(nP) - set(oP)),
           "counts": {"old_resources": len(oR), "new_resources": len(nR),
                      "old_data_sources": len(oD), "new_data_sources": len(nD)}},
          open("analysis.json", "w"), indent=1, default=str)

print("guide bullets:", len(guide), Counter(g["change"] for g in guide))
print("verification:", Counter(g["verification"] for g in guide))
print("schema diff rows:", len(sdiff), Counter(r["change"] for r in sdiff))
print("undocumented:", len(undocumented), Counter(r["change"] for r in undocumented))
print("provider-level removed:", sorted(set(oP) - set(nP)), "added:", sorted(set(nP) - set(oP)))
