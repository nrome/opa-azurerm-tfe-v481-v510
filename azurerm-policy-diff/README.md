# azurerm-policy-diff

Finds which OPA/Rego policies are affected by moving the AzureRM provider from
4.81 to 5.10. Python 3.8+, standard library only. Everything runs locally.

## Run

```bash
# 1. Pull both provider schemas (needs terraform + registry or mirror access; no Azure creds)
python dump_schemas.py --old 4.81.0 --new 5.10.0 --out schemas

# 2. Full provider change catalogue (all resource types)
python schema_diff.py schemas/schema_4.81.0.json schemas/schema_5.10.0.json --out out

# 3. Extract what your policies depend on -> review/edit policy_refs.csv
python extract_policy_refs.py /path/to/policies --out policy_refs.csv

# 4. Join and rank
python impact_report.py --refs policy_refs.csv \
  --old schemas/schema_4.81.0.json --new schemas/schema_5.10.0.json --out out
```

Outputs: `out/impact_report.md` (the concise report), `out/impact.csv` (filterable),
`out/schema_diff.csv` and `out/schema_diff_summary.md` (provider-wide changes).

Self-test with synthetic data: `cd selftest && sh run.sh`

## Severity model

| Severity | Finding | Failure mode |
|---|---|---|
| CRITICAL | TYPE_REMOVED, ATTR_REMOVED | Fail-open: rule matches nothing, pipeline stays green |
| HIGH | NESTING_CHANGED, TYPE_CHANGED | `[_]` vs direct access breaks; comparisons misfire |
| MEDIUM | NEW_RELATED_RESOURCE, NEWLY_DEPRECATED | Settings moved to a new child resource; future removal |
| LOW | BECAME_OPTIONAL, COMPUTED_CHANGED | Absent/unknown values at plan time |
| REVIEW | PATH_NOT_IN_OLD, TYPE_NOT_IN_OLD, UNASSOCIATED | Extraction noise, or the rule is already broken on 4.81 |

## Known limits

- Extraction is regex-based. Paths built dynamically (`walk`, `concat`, keys passed
  as function params) are missed. Rows can be added to `policy_refs.csv` by hand.
- Paths in helper libraries with no resource type get `*`. Set the type by hand.
- Schema JSON has no default values. Default changes come from the 5.0 upgrade guide
  and the 5.1–5.10 CHANGELOG.
- The rename and "moved to resource" hints come from string similarity. They are
  leads to check, not conclusions.
- Confirm with real behavior: run the policy set against plan JSON from both
  provider versions and diff the allow/deny decisions.
