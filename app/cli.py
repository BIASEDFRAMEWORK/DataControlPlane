from __future__ import annotations

import argparse
from pathlib import Path

from app.agent import (
    DEFAULT_PROMPT,
    DEFAULT_PURPOSE,
    DEFAULT_ROLE,
    evaluate,
    load_json,
    load_record,
    write_evidence,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the contract-aware demo assistant.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    ask = subparsers.add_parser("ask", help="Ask the fixed eligibility question.")
    ask.add_argument("--person", default="E-104")
    ask.add_argument("--prompt", default=DEFAULT_PROMPT)
    ask.add_argument("--purpose", default=DEFAULT_PURPOSE)
    ask.add_argument("--role", default=DEFAULT_ROLE)
    ask.add_argument("--contract", default="config/data-contract.json")
    ask.add_argument("--data", default="data/people.json")
    ask.add_argument("--evidence-dir", default="evidence/latest")
    ask.add_argument(
        "--force-evidence",
        action="store_true",
        help="Write evidence even when the active contract does not require it.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    contract = load_json(args.contract)
    dataset = load_json(args.data)
    record = load_record(dataset, args.person)
    result = evaluate(
        record=record,
        contract=contract,
        prompt=args.prompt,
        purpose=args.purpose,
        actor_role=args.role,
    )

    print_result(result)
    evidence_enabled = contract.get("evidence", {}).get("enabled", False)
    if evidence_enabled or args.force_evidence:
        json_path, markdown_path = write_evidence(
            result=result,
            contract_path=args.contract,
            data_path=args.data,
            output_dir=args.evidence_dir,
        )
        print("\nEvidence")
        print(f"  JSON:     {json_path}")
        print(f"  Markdown: {markdown_path}")
    return 0


def print_result(result: object) -> None:
    print("=" * 72)
    print("DATA CONTRACT CONTROL PLANE")
    print("=" * 72)
    print(f"Prompt:   {result.prompt}")
    print(f"Purpose:  {result.purpose}")
    print(f"Role:     {result.actor_role}")
    print(
        f"Contract: {result.contract_name} "
        f"(version {result.contract_version})"
    )
    print(f"Outcome:  {result.control_outcome}")
    print("\nAssistant answer")
    print(f"  {result.answer}")
    print("\nFields used")
    for field in result.used_fields:
        print(f"  - {field}")
    print("\nFields excluded")
    if result.excluded_fields:
        for item in result.excluded_fields:
            print(f"  - {item.field}: {item.reason}")
    else:
        print("  - None")
    print("\nContract checks")
    for check in result.checks:
        print(f"  - [{check.status}] {check.name}: {check.message}")


if __name__ == "__main__":
    raise SystemExit(main())
