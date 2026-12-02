#!/bin/sh
set -e
cd "$(dirname "$0")"
python3 make_fixtures.py
python3 ../extract_policy_refs.py policies --out policy_refs.csv
python3 ../schema_diff.py schema_4.81.0.json schema_5.10.0.json --out out
python3 ../impact_report.py --refs policy_refs.csv --old schema_4.81.0.json --new schema_5.10.0.json --out out
echo "See selftest/out/impact_report.md (expect CRITICAL 4, HIGH 3, MEDIUM 3, REVIEW 2)"
