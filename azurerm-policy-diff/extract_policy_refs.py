#!/usr/bin/env python3
"""
Extract the azurerm resource types and attribute paths your Rego policies
depend on. Runs locally; nothing leaves your machine.

Heuristic (regex) extraction, deliberately over-inclusive. Review the CSV
before trusting it; you can hand-edit or append rows and the report step
will use whatever is in the file.

Recognises:
  - "azurerm_*" string literals (types)
  - <x>.change.after.a.b[_].c / .before / .values / .after_unknown chains
  - aliases:  after := r.change.after ;  rules := after.network_rules[_]
  - object.get(after, "key", d) and object.get(after, ["a","b"], d)
  - after["key"] bracket access
Association: attributes are tied to the types referenced in the same rule
body; if the rule names no type, the file's types are used (association=file);
if the file names none, resource_type is "*" (association=none -> review).

Usage:
    python extract_policy_refs.py ./policies --out policy_refs.csv
"""
import argparse
import csv
import os
import re

TYPE_RE = re.compile(r'"(azurerm_[a-z0-9_]+)"')
SEG = r'(?:\.[A-Za-z_][A-Za-z0-9_]*|\[[^\]\n]*\])'
ROOT_RE = re.compile(r'\.(?:after_unknown|after|before|values)((?:' + SEG + r')*)')
ALIAS_ROOT_RE = re.compile(
    r'\b([A-Za-z_]\w*)\s*:?=\s*[A-Za-z_][\w.\[\]"]*\.(?:after_unknown|after|before|values)((?:' + SEG + r')*)\s*(?:$|#|;)')
OBJGET_RE = re.compile(r'object\.get\(\s*([A-Za-z_][\w.\[\]"]*)\s*,\s*("[^"]*"|\[[^\]]*\])')
RULE_START_RE = re.compile(r'^(?!package\b|import\b|default\b|#)([A-Za-z_][\w]*)')
SKIP_ROOTS = {"input", "data", "some", "every", "not", "with", "else", "true", "false", "null"}


def norm(chain):
    """'.a[_].b["c"][0]' -> 'a.b.c'"""
    out = []
    for m in re.finditer(SEG, chain):
        s = m.group(0)
        if s.startswith("."):
            out.append(s[1:])
        else:
            inner = s[1:-1].strip()
            if inner.startswith('"') and inner.endswith('"'):
                out.append(inner[1:-1])
            # numeric / variable / _ index: list or set, drop
    return ".".join(out)


def parse_objget_key(k):
    k = k.strip()
    if k.startswith('"'):
        return k.strip('"')
    return ".".join(x.strip().strip('"') for x in k.strip("[]").split(",") if x.strip())


def scan_file(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.readlines()
    file_types = set()
    rules = []  # (rule_name, start_line, [lines])
    cur = ("<file>", 1, [])
    for i, line in enumerate(lines, 1):
        file_types.update(TYPE_RE.findall(line))
        m = RULE_START_RE.match(line)
        if m and line[:1] not in (" ", "\t", "}"):
            rules.append(cur)
            cur = (m.group(1), i, [])
        cur[2].append((i, line))
    rules.append(cur)

    aliases = {}  # name -> prefix path
    refs = []
    for rule, start, body in rules:
        rule_types = set()
        rule_attrs = []  # (line, path, via)
        for ln, line in body:
            code = line.split("#", 1)[0]
            rule_types.update(TYPE_RE.findall(code))
            # direct root chains
            for m in ROOT_RE.finditer(code):
                p = norm(m.group(1))
                if p:
                    rule_attrs.append((ln, p, "direct"))
            # alias definitions rooted at after/before/values
            for m in ALIAS_ROOT_RE.finditer(code):
                aliases[m.group(1)] = norm(m.group(2))
            # alias derived from alias:  y := x.a[_]
            for m in re.finditer(r'\b([A-Za-z_]\w*)\s*:?=\s*([A-Za-z_]\w*)((?:' + SEG + r')+)', code):
                if m.group(2) in aliases and m.group(1) != m.group(2):
                    base = aliases[m.group(2)]
                    sub = norm(m.group(3))
                    aliases[m.group(1)] = ".".join(x for x in (base, sub) if x)
            # some y in x.a
            for m in re.finditer(r'\bsome\s+(?:[A-Za-z_]\w*\s*,\s*)?([A-Za-z_]\w*)\s+in\s+([A-Za-z_]\w*)((?:' + SEG + r')*)', code):
                if m.group(2) in aliases:
                    aliases[m.group(1)] = ".".join(x for x in (aliases[m.group(2)], norm(m.group(3))) if x)
            # alias usages
            for name, base in list(aliases.items()):
                if name in SKIP_ROOTS:
                    continue
                for m in re.finditer(r'(?<![\w.])' + re.escape(name) + r'((?:' + SEG + r')+)', code):
                    sub = norm(m.group(1))
                    if sub:
                        full = ".".join(x for x in (base, sub) if x)
                        rule_attrs.append((ln, full, f"alias:{name}"))
            # object.get
            for m in OBJGET_RE.finditer(code):
                obj, key = m.group(1), parse_objget_key(m.group(2))
                root = re.match(r'[A-Za-z_]\w*', obj).group(0)
                rest = obj[len(root):]
                if root in aliases:
                    base = ".".join(x for x in (aliases[root], norm(rest)) if x)
                else:
                    rm = ROOT_RE.search(obj)
                    if not rm:
                        continue
                    base = norm(rm.group(1))
                full = ".".join(x for x in (base, key) if x)
                rule_attrs.append((ln, full, "object.get"))

        if rule_types:
            types, assoc = sorted(rule_types), "rule"
        elif file_types:
            types, assoc = sorted(file_types), "file"
        else:
            types, assoc = ["*"], "none"
        for t in sorted(rule_types):
            refs.append([path, rule, start, start, t, "", "rule", "type_literal"])
        seen = set()
        for ln, p, via in rule_attrs:
            for t in types:
                key = (t, p)
                if key in seen:
                    continue
                seen.add(key)
                refs.append([path, rule, start, ln, t, p, assoc, via])
    return refs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("policy_dir")
    ap.add_argument("--out", default="policy_refs.csv")
    ap.add_argument("--include-tests", action="store_true", help="also scan *_test.rego")
    a = ap.parse_args()
    rows = []
    for root, _, files in os.walk(a.policy_dir):
        for fn in sorted(files):
            if not fn.endswith(".rego"):
                continue
            if fn.endswith("_test.rego") and not a.include_tests:
                continue
            p = os.path.join(root, fn)
            rows.extend(scan_file(p))
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "rule", "rule_line", "line", "resource_type", "attr_path", "association", "via"])
        w.writerows(rows)
    types = {r[4] for r in rows}
    print(f"{len(rows)} refs, {len(types)} resource types -> {a.out}")
    unassoc = sum(1 for r in rows if r[6] == "none")
    if unassoc:
        print(f"  {unassoc} refs have no resource type (helper libs?) - set resource_type by hand")


if __name__ == "__main__":
    main()
