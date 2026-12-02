#!/usr/bin/env python3
"""
Dump the AzureRM provider schema for two provider versions.

Requires: terraform (>= 1.5) on PATH and access to the Terraform registry
(or a provider mirror configured in your .terraformrc). No Azure credentials
are needed: `terraform providers schema` never configures the provider.

Usage:
    python dump_schemas.py                      # 4.81.0 and 5.10.0
    python dump_schemas.py --old 4.81.0 --new 5.10.0 --out ./schemas
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

MAIN_TF = """terraform {{
  required_providers {{
    azurerm = {{
      source  = "hashicorp/azurerm"
      version = "= {version}"
    }}
  }}
}}
"""


def dump(version: str, out_dir: str) -> str:
    work = tempfile.mkdtemp(prefix=f"azurerm_{version}_")
    try:
        with open(os.path.join(work, "main.tf"), "w") as f:
            f.write(MAIN_TF.format(version=version))
        subprocess.run(["terraform", "init", "-input=false", "-backend=false"],
                       cwd=work, check=True, stdout=subprocess.DEVNULL)
        out_path = os.path.join(out_dir, f"schema_{version}.json")
        with open(out_path, "w") as f:
            subprocess.run(["terraform", "providers", "schema", "-json"],
                           cwd=work, check=True, stdout=f)
        return out_path
    finally:
        shutil.rmtree(work, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", default="4.81.0")
    ap.add_argument("--new", default="5.10.0")
    ap.add_argument("--out", default=".")
    a = ap.parse_args()
    if not shutil.which("terraform"):
        sys.exit("terraform not found on PATH")
    os.makedirs(a.out, exist_ok=True)
    for v in (a.old, a.new):
        print(f"Dumping azurerm {v} ...")
        print("  ->", dump(v, a.out))


if __name__ == "__main__":
    main()
