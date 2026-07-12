from __future__ import annotations

import argparse
from pathlib import Path

from app.agent import (
    DEFAULT_PROMPT,
    DEFAULT_PURPOSE,
    DEFAULT_ROLE,
    AssistantResult,
    evaluate,
    load_json,
    load_record,
    write_evidence,
)


FIELD_LABELS = {
    "eligibility_flag": "official eligibility flag",
    "employment_status": "employment status",
    "performance_rating": "performance rating",
    "salary": "compensation data",
    "demographic_group": "demographic data",
}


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


def print_result(result: AssistantResult) -> None:
    print("=" * 72)
    print("DATA CONTRACT CONTROL PLANE")
    print("=" * 72)
    print("\nUSER PROMPT")
    print(f"  {result.prompt}")
    print("\nRUN CONTEXT")
    print(f"  Purpose:  {result.purpose}")
    print(f"  Role:     {result.actor_role}")
    print(
        f"  Contract: {result.contract_name} "
        f"(version {result.contract_version})"
    )
    print(f"  Outcome:  {result.control_outcome}")
    print("\nRULES ENGINE RESULT")
    for line in _rules_engine_result(result):
        print(f"  {line}")
    print("\nPlain-English takeaway")
    print(f"  {_plain_english_takeaway(result)}")
    print("\nAssistant answer")
    print(f"  {result.answer}")
    field_section_title = (
        "Data checked before blocking"
        if result.control_outcome == "BLOCKED"
        else "Data used for this answer"
    )
    print(f"\n{field_section_title}")
    if result.used_fields:
        for field in result.used_fields:
            print(f"  - {_format_field_with_value(result, field)}")
    else:
        print("  - None")
    print("\nData blocked by contract")
    if result.excluded_fields:
        for item in result.excluded_fields:
            print(f"  - {item.field}: {item.reason}. Value was not used.")
    else:
        print("  - None")
    print("\nContract checks")
    for check in result.checks:
        print(f"  - [{check.status}] {check.name}: {check.message}")


def _rules_engine_result(result: AssistantResult) -> list[str]:
    if result.control_outcome == "UNCONTROLLED":
        return [
            "STATUS: OFF / NO CONTRACT",
            "EFFECT: No rules ran before the answer.",
            "RISK: The assistant could use salary and demographic_group because nothing blocked them.",
        ]

    blocked_fields = ", ".join(item.field for item in result.excluded_fields) or "None"
    failed_checks = [check for check in result.checks if check.status == "FAIL"]
    if failed_checks:
        failed_names = ", ".join(check.name for check in failed_checks)
        return [
            "STATUS: ON / CONTRACT ENFORCED",
            f"DATA REMOVED BEFORE ANSWER: {blocked_fields}",
            f"ANSWER BLOCKED BY CHECKS: {failed_names}",
        ]

    return [
        "STATUS: ON / CONTRACT ENFORCED",
        f"DATA REMOVED BEFORE ANSWER: {blocked_fields}",
        "ANSWER ALLOWED: Required data passed the active contract rules.",
    ]


def _plain_english_takeaway(result: AssistantResult) -> str:
    if result.control_outcome == "UNCONTROLLED":
        return (
            "The assistant answered, but no contract checked whether the data was "
            "safe, fresh, traceable, or appropriate for this decision."
        )

    failed_checks = [check for check in result.checks if check.status == "FAIL"]
    if failed_checks:
        reasons = "; ".join(check.message.rstrip(".") for check in failed_checks)
        return f"The contract stopped the answer before a user could rely on bad context: {reasons}."

    if result.control_outcome == "ALLOWED":
        return (
            "The contract allowed the answer because the required data passed the "
            "active rules, and excluded fields stayed out of the decision."
        )

    return "The contract changed what the assistant was allowed to use and prove."


def _format_field_with_value(result: AssistantResult, field: str) -> str:
    label = FIELD_LABELS.get(field, field.replace("_", " "))
    value = result.used_field_values.get(field)
    return f"{field} = {_format_value(field, value)} ({label})"


def _format_value(field: str, value: object) -> str:
    if field == "eligibility_flag":
        return "true / officially eligible" if value else "false / not officially eligible"
    if field == "employment_status":
        return f"{value} / currently employed" if value == "active" else str(value)
    if field == "performance_rating":
        return f"{value} / performance score"
    if field == "salary" and isinstance(value, (int, float)):
        return f"${value:,.0f}"
    return str(value)


if __name__ == "__main__":
    raise SystemExit(main())
