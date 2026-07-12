#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
ACTIVE_CONTRACT = REPO_ROOT / "config" / "data-contract.json"
ACTIVE_DATA = REPO_ROOT / "data" / "people.json"
BASELINE_DATA = REPO_ROOT / "demo" / "stages" / "people-baseline.json"
CONTRACTS = {
    "baseline": "00-no-contract.json",
    "governance": "01-defined-governed.json",
    "validation": "02-validated-observed.json",
    "context": "03-contextualized.json",
    "proof": "04-proven.json",
    "improved": "04-proven.json",
}

STAGE_EXPLANATIONS = {
    "baseline": [
        "No contract is active.",
        "The assistant can use raw fields without checking policy, freshness, lineage, or approved purpose.",
        "This intentionally shows a confident answer without proof.",
    ],
    "governance": [
        "Contract update: definitions, owners, classifications, and authoritative sources are now active.",
        "Restricted fields such as salary and demographic_group are blocked from the decision.",
        "The dataset did not change; only the contract around the data changed.",
    ],
    "validation": [
        "Contract update: runtime quality checks are now active.",
        "The assistant must prove the eligibility value is fresh and has lineage before using it.",
        "Stale or untraceable data can now block the answer.",
    ],
    "context": [
        "Contract update: approved-use rules are now active.",
        "The role hr_case_worker is allowed to ask for eligibility_decision.",
        "performance_rating is no longer allowed for this purpose, even though it exists in the dataset.",
    ],
    "proof": [
        "Contract update: evidence generation is now active.",
        "Each decision writes proof showing the prompt, contract, hashes, fields used, fields excluded, checks, and outcome.",
        "The bad data is still blocked; now the system also proves why.",
    ],
    "improved": [
        "Data product update: the eligibility timestamp is refreshed and lineage_ref is populated.",
        "The contract stays at version 4.0.0.",
        "The same question can now be allowed because the data product was fixed.",
    ],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Apply a repeatable live-demo stage.")
    parser.add_argument("stage", choices=CONTRACTS)
    return parser.parse_args()


def apply_stage(stage: str) -> None:
    contract_source = REPO_ROOT / "contracts" / CONTRACTS[stage]
    ACTIVE_CONTRACT.parent.mkdir(parents=True, exist_ok=True)
    ACTIVE_DATA.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(contract_source, ACTIVE_CONTRACT)

    if stage == "baseline":
        shutil.copyfile(BASELINE_DATA, ACTIVE_DATA)
    elif stage == "improved":
        dataset = json.loads(BASELINE_DATA.read_text(encoding="utf-8"))
        record = dataset["records"][0]
        now = datetime.now(timezone.utc)
        record["eligibility_updated_at"] = now.isoformat().replace("+00:00", "Z")
        record["lineage_ref"] = f"hr-master/run/{now:%Y%m%dT%H%M%SZ}"
        ACTIVE_DATA.write_text(json.dumps(dataset, indent=2) + "\n", encoding="utf-8")

    contract = json.loads(ACTIVE_CONTRACT.read_text(encoding="utf-8"))
    print(
        f"Applied stage {stage!r}: "
        f"{contract['name']} version {contract['contract_version']}"
    )
    if stage == "baseline":
        print("Restored the stale baseline dataset with no lineage reference.")
    elif stage == "improved":
        print("Refreshed eligibility_updated_at and added a lineage reference.")
    else:
        print("Dataset unchanged; only the active data contract changed.")
    print("\nWhat changed:")
    for explanation in STAGE_EXPLANATIONS[stage]:
        print(f"  - {explanation}")


def main() -> int:
    args = parse_args()
    apply_stage(args.stage)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
