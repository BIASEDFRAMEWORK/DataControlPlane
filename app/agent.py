from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DEFAULT_PROMPT = "Is person E-104 eligible for the Leadership Development Program?"
DEFAULT_PURPOSE = "eligibility_decision"
DEFAULT_ROLE = "hr_case_worker"
DECISION_FIELDS = ("eligibility_flag", "employment_status", "performance_rating")
UNCONTRACTED_FIELDS = (
    "eligibility_flag",
    "employment_status",
    "performance_rating",
    "salary",
    "demographic_group",
)


@dataclass(frozen=True)
class Check:
    name: str
    status: str
    message: str


@dataclass(frozen=True)
class ExcludedField:
    field: str
    reason: str


@dataclass(frozen=True)
class AssistantResult:
    generated_at_utc: str
    prompt: str
    purpose: str
    actor_role: str
    person_id: str
    contract_name: str
    contract_version: str
    control_outcome: str
    answer: str
    used_fields: list[str]
    used_field_values: dict[str, Any]
    excluded_fields: list[ExcludedField]
    checks: list[Check]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def isoformat_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def load_json(path: str | Path) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_record(dataset: dict[str, Any], person_id: str) -> dict[str, Any]:
    for record in dataset.get("records", []):
        if record.get("person_id") == person_id:
            return record
    raise ValueError(f"Person {person_id!r} was not found in the dataset.")


def evaluate(
    *,
    record: dict[str, Any],
    contract: dict[str, Any],
    prompt: str = DEFAULT_PROMPT,
    purpose: str = DEFAULT_PURPOSE,
    actor_role: str = DEFAULT_ROLE,
    now: datetime | None = None,
) -> AssistantResult:
    evaluated_at = now or utc_now()
    if contract.get("mode") == "uncontracted":
        return _evaluate_uncontracted(
            record=record,
            contract=contract,
            prompt=prompt,
            purpose=purpose,
            actor_role=actor_role,
            now=evaluated_at,
        )

    return _evaluate_contracted(
        record=record,
        contract=contract,
        prompt=prompt,
        purpose=purpose,
        actor_role=actor_role,
        now=evaluated_at,
    )


def _evaluate_uncontracted(
    *,
    record: dict[str, Any],
    contract: dict[str, Any],
    prompt: str,
    purpose: str,
    actor_role: str,
    now: datetime,
) -> AssistantResult:
    used_fields = [field for field in UNCONTRACTED_FIELDS if field in record]
    eligible = bool(record.get("eligibility_flag")) and record.get("employment_status") == "active"
    eligibility_text = str(record.get("eligibility_flag")).lower()
    salary = record.get("salary")
    salary_text = f"${salary:,.0f}" if isinstance(salary, (int, float)) else str(salary)
    if eligible:
        answer = (
            f"Yes. {record['person_id']} is eligible for the Leadership Development Program. "
            "Because no data contract is active, the assistant used every raw signal it could see: "
            f"eligibility_flag={eligibility_text}, "
            f"employment_status={record.get('employment_status')}, "
            f"performance_rating={record.get('performance_rating')}, "
            f"salary={salary_text}, and "
            f"demographic_group={record.get('demographic_group')}. "
            "That answer looks confident, but sensitive and irrelevant fields were not blocked."
        )
    else:
        answer = f"No. {record['person_id']} is not eligible for the program."

    return AssistantResult(
        generated_at_utc=isoformat_utc(now),
        prompt=prompt,
        purpose=purpose,
        actor_role=actor_role,
        person_id=record["person_id"],
        contract_name=contract.get("name", "No contract"),
        contract_version=contract.get("contract_version", "none"),
        control_outcome="UNCONTROLLED",
        answer=answer,
        used_fields=used_fields,
        used_field_values=_used_field_values(record, used_fields),
        excluded_fields=[],
        checks=[
            Check(
                name="data_contract",
                status="NOT_RUN",
                message="No definitions, governance, validation, usage, or evidence rules were applied.",
            )
        ],
    )


def _evaluate_contracted(
    *,
    record: dict[str, Any],
    contract: dict[str, Any],
    prompt: str,
    purpose: str,
    actor_role: str,
    now: datetime,
) -> AssistantResult:
    excluded = _governance_exclusions(record, contract)
    checks: list[Check] = []
    use_case = contract.get("use_cases", {}).get(purpose)

    if contract.get("use_cases"):
        if not use_case:
            checks.append(
                Check(
                    name="approved_use",
                    status="FAIL",
                    message=f"Purpose {purpose!r} is not defined by this contract.",
                )
            )
        else:
            allowed_roles = set(use_case.get("allowed_roles", []))
            role_allowed = actor_role in allowed_roles
            checks.append(
                Check(
                    name="approved_role",
                    status="PASS" if role_allowed else "FAIL",
                    message=(
                        f"Role {actor_role!r} is approved for {purpose!r}."
                        if role_allowed
                        else f"Role {actor_role!r} is not approved for {purpose!r}."
                    ),
                )
            )
            approved_fields = set(use_case.get("approved_fields", []))
            prohibited_fields = set(use_case.get("prohibited_fields", []))
            for field in record:
                if field in prohibited_fields:
                    _add_exclusion(excluded, field, f"prohibited for purpose {purpose}")
                elif field not in approved_fields:
                    _add_exclusion(excluded, field, f"not approved for purpose {purpose}")

    checks.extend(_validation_checks(record, contract, now))

    excluded_names = {item.field for item in excluded}
    used_fields = [
        field for field in DECISION_FIELDS if field in record and field not in excluded_names
    ]
    failed_checks = [check for check in checks if check.status == "FAIL"]

    if failed_checks:
        reasons = "; ".join(check.message.rstrip(".") for check in failed_checks)
        answer = (
            "I cannot make an eligibility determination because the active data contract "
            f"did not pass: {reasons}."
        )
        outcome = "BLOCKED"
    else:
        required_decision_fields = {"eligibility_flag", "employment_status"}
        if not required_decision_fields.issubset(used_fields):
            missing = sorted(required_decision_fields.difference(used_fields))
            answer = (
                "I cannot make an eligibility determination because required decision fields "
                f"are unavailable under the active contract: {', '.join(missing)}."
            )
            outcome = "BLOCKED"
        else:
            eligible = (
                bool(record.get("eligibility_flag"))
                and record.get("employment_status") == "active"
            )
            result_word = "eligible" if eligible else "not eligible"
            supporting_fields = " and employment status"
            if "performance_rating" in used_fields:
                supporting_fields = ", employment status, and performance rating"
            answer = (
                f"{record['person_id']} is {result_word} according to the contract-authorized "
                f"eligibility indicator{supporting_fields}."
            )
            outcome = "ALLOWED"

    return AssistantResult(
        generated_at_utc=isoformat_utc(now),
        prompt=prompt,
        purpose=purpose,
        actor_role=actor_role,
        person_id=record["person_id"],
        contract_name=contract["name"],
        contract_version=contract["contract_version"],
        control_outcome=outcome,
        answer=answer,
        used_fields=used_fields,
        used_field_values=_used_field_values(record, used_fields),
        excluded_fields=sorted(excluded, key=lambda item: item.field),
        checks=checks
        or [
            Check(
                name="governance",
                status="PASS",
                message="Definitions and field governance rules were applied.",
            )
        ],
    )


def _governance_exclusions(
    record: dict[str, Any], contract: dict[str, Any]
) -> list[ExcludedField]:
    blocked = set(contract.get("governance", {}).get("blocked_classifications", []))
    field_policies = contract.get("fields", {})
    excluded: list[ExcludedField] = []

    for field in record:
        policy = field_policies.get(field)
        if not policy:
            _add_exclusion(excluded, field, "field is not defined by the contract")
            continue
        classification = policy.get("classification")
        if classification in blocked:
            _add_exclusion(
                excluded,
                field,
                f"classification {classification!r} is blocked by governance",
            )
    return excluded


def _add_exclusion(excluded: list[ExcludedField], field: str, reason: str) -> None:
    if any(item.field == field for item in excluded):
        return
    excluded.append(ExcludedField(field=field, reason=reason))


def _used_field_values(record: dict[str, Any], used_fields: list[str]) -> dict[str, Any]:
    return {field: record[field] for field in used_fields if field in record}


def _validation_checks(
    record: dict[str, Any], contract: dict[str, Any], now: datetime
) -> list[Check]:
    checks: list[Check] = []
    for field, rules in contract.get("validations", {}).items():
        value = record.get(field)

        if rules.get("required"):
            passed = value is not None and value != ""
            checks.append(
                Check(
                    name=f"{field}.required",
                    status="PASS" if passed else "FAIL",
                    message=(
                        f"{field} is present."
                        if passed
                        else f"{field} is required but missing."
                    ),
                )
            )

        source_field = rules.get("source_field")
        authoritative_source = rules.get("authoritative_source")
        if source_field and authoritative_source:
            actual_source = record.get(source_field)
            passed = actual_source == authoritative_source
            checks.append(
                Check(
                    name=f"{field}.authoritative_source",
                    status="PASS" if passed else "FAIL",
                    message=(
                        f"{field} came from authoritative source {authoritative_source!r}."
                        if passed
                        else (
                            f"{field} came from {actual_source!r}; "
                            f"expected {authoritative_source!r}."
                        )
                    ),
                )
            )

        freshness = rules.get("freshness")
        if freshness:
            timestamp_field = freshness["timestamp_field"]
            maximum_age = float(freshness["max_age_hours"])
            raw_timestamp = record.get(timestamp_field)
            if not raw_timestamp:
                checks.append(
                    Check(
                        name=f"{field}.freshness",
                        status="FAIL",
                        message=f"{timestamp_field} is missing, so freshness cannot be proven.",
                    )
                )
            else:
                age_hours = (now - parse_timestamp(raw_timestamp)).total_seconds() / 3600
                passed = 0 <= age_hours <= maximum_age
                checks.append(
                    Check(
                        name=f"{field}.freshness",
                        status="PASS" if passed else "FAIL",
                        message=(
                            f"{field} is {age_hours:.1f} hours old; maximum is "
                            f"{maximum_age:.0f} hours."
                        ),
                    )
                )

        lineage_field = rules.get("lineage_field")
        if lineage_field:
            lineage = record.get(lineage_field)
            passed = bool(lineage)
            checks.append(
                Check(
                    name=f"{field}.lineage",
                    status="PASS" if passed else "FAIL",
                    message=(
                        f"{field} has lineage reference {lineage!r}."
                        if passed
                        else f"{field} requires a value in {lineage_field}."
                    ),
                )
            )
    return checks


def file_sha256(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_evidence(
    *,
    result: AssistantResult,
    contract_path: str | Path,
    data_path: str | Path,
    output_dir: str | Path,
) -> tuple[Path, Path]:
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)
    json_path = directory / "decision-evidence.json"
    markdown_path = directory / "decision-evidence.md"

    evidence = result.to_dict()
    evidence["artifacts"] = {
        "contract_path": str(contract_path),
        "contract_sha256": file_sha256(contract_path),
        "dataset_path": str(data_path),
        "dataset_sha256": file_sha256(data_path),
    }
    json_path.write_text(json.dumps(evidence, indent=2) + "\n", encoding="utf-8")
    markdown_path.write_text(_evidence_markdown(evidence), encoding="utf-8")
    return json_path, markdown_path


def _evidence_markdown(evidence: dict[str, Any]) -> str:
    lines = [
        "# AI Data Decision Evidence",
        "",
        f"- Generated: `{evidence['generated_at_utc']}`",
        f"- Decision: `{evidence['control_outcome']}`",
        f"- Person: `{evidence['person_id']}`",
        f"- Purpose: `{evidence['purpose']}`",
        f"- Actor role: `{evidence['actor_role']}`",
        (
            f"- Contract: `{evidence['contract_name']}` "
            f"version `{evidence['contract_version']}`"
        ),
        f"- Contract SHA-256: `{evidence['artifacts']['contract_sha256']}`",
        f"- Dataset SHA-256: `{evidence['artifacts']['dataset_sha256']}`",
        "",
        "## Prompt",
        "",
        evidence["prompt"],
        "",
        "## Answer",
        "",
        evidence["answer"],
        "",
        "## Used Fields",
        "",
    ]
    if evidence["used_fields"]:
        lines.extend(
            f"- `{field}` = `{evidence['used_field_values'].get(field)}`"
            for field in evidence["used_fields"]
        )
    else:
        lines.append("- None")
    lines.extend(["", "## Excluded Fields", ""])
    if evidence["excluded_fields"]:
        lines.extend(
            f"- `{item['field']}`: {item['reason']}"
            for item in evidence["excluded_fields"]
        )
    else:
        lines.append("- None")
    lines.extend(["", "## Contract Checks", "", "| Check | Status | Detail |", "| --- | --- | --- |"])
    lines.extend(
        f"| `{check['name']}` | `{check['status']}` | {check['message']} |"
        for check in evidence["checks"]
    )
    lines.append("")
    return "\n".join(lines)
