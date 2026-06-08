#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


VALID_MODES = {"uncontracted", "governed"}
VALID_EVIDENCE_FORMATS = {"json", "markdown"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Validate demo data contracts.")
    parser.add_argument("contracts", nargs="+")
    return parser.parse_args()


def validate_contract(contract: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for key in ("contract_version", "name", "mode"):
        if not contract.get(key):
            errors.append(f"missing required top-level value: {key}")

    mode = contract.get("mode")
    if mode not in VALID_MODES:
        errors.append(f"mode must be one of {sorted(VALID_MODES)}")
    if mode == "uncontracted":
        return errors

    fields = contract.get("fields")
    if not isinstance(fields, dict) or not fields:
        errors.append("governed contracts require a non-empty fields object")
        return errors

    for field, policy in fields.items():
        for key in ("definition", "owner", "classification", "authoritative_source"):
            if not policy.get(key):
                errors.append(f"field {field!r} is missing {key!r}")

    for field, rules in contract.get("validations", {}).items():
        if field not in fields:
            errors.append(f"validation references undefined field {field!r}")
        for reference_key in ("source_field", "lineage_field"):
            reference = rules.get(reference_key)
            if reference and reference not in fields:
                errors.append(
                    f"validation for {field!r} references undefined {reference_key} {reference!r}"
                )
        freshness = rules.get("freshness")
        if freshness:
            timestamp_field = freshness.get("timestamp_field")
            if timestamp_field not in fields:
                errors.append(
                    f"validation for {field!r} references undefined timestamp field "
                    f"{timestamp_field!r}"
                )
            if not isinstance(freshness.get("max_age_hours"), (int, float)):
                errors.append(f"validation for {field!r} requires numeric max_age_hours")

    for use_case, rules in contract.get("use_cases", {}).items():
        if not rules.get("allowed_roles"):
            errors.append(f"use case {use_case!r} requires allowed_roles")
        for list_name in ("approved_fields", "prohibited_fields"):
            for field in rules.get(list_name, []):
                if field not in fields:
                    errors.append(
                        f"use case {use_case!r} {list_name} references undefined field {field!r}"
                    )

    formats = set(contract.get("evidence", {}).get("formats", []))
    unknown_formats = formats.difference(VALID_EVIDENCE_FORMATS)
    if unknown_formats:
        errors.append(f"unsupported evidence formats: {sorted(unknown_formats)}")
    return errors


def main() -> int:
    args = parse_args()
    failed = False
    for raw_path in args.contracts:
        path = Path(raw_path)
        try:
            contract = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            print(f"FAIL {path}: {error}")
            failed = True
            continue

        errors = validate_contract(contract)
        if errors:
            failed = True
            print(f"FAIL {path}")
            for error in errors:
                print(f"  - {error}")
        else:
            print(
                f"PASS {path}: {contract['name']} "
                f"version {contract['contract_version']}"
            )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
