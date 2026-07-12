from __future__ import annotations

import json
import tempfile
import unittest
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

from app.agent import evaluate, load_json, load_record, write_evidence


ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 6, 7, 12, 0, tzinfo=timezone.utc)


class AgentBehaviorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        dataset = load_json(ROOT / "demo" / "stages" / "people-baseline.json")
        cls.record = load_record(dataset, "E-104")

    def evaluate_contract(self, filename: str, record: dict | None = None):
        return evaluate(
            record=record or self.record,
            contract=load_json(ROOT / "contracts" / filename),
            now=NOW,
        )

    def test_baseline_is_confident_but_uncontrolled(self) -> None:
        result = self.evaluate_contract("00-no-contract.json")
        self.assertEqual("UNCONTROLLED", result.control_outcome)
        self.assertIn("performance_rating", result.used_fields)
        self.assertIn("salary", result.used_fields)
        self.assertIn("demographic_group", result.used_fields)
        self.assertIn("Yes.", result.answer)
        self.assertIn("salary=$118,000", result.answer)
        self.assertIn("demographic_group=Group B", result.answer)

    def test_governance_excludes_restricted_fields(self) -> None:
        result = self.evaluate_contract("01-defined-governed.json")
        excluded = {item.field for item in result.excluded_fields}
        self.assertEqual("ALLOWED", result.control_outcome)
        self.assertIn("salary", excluded)
        self.assertIn("demographic_group", excluded)
        self.assertIn("performance_rating", result.used_fields)

    def test_validation_blocks_stale_data_without_lineage(self) -> None:
        result = self.evaluate_contract("02-validated-observed.json")
        failed = {check.name for check in result.checks if check.status == "FAIL"}
        self.assertEqual("BLOCKED", result.control_outcome)
        self.assertIn("eligibility_flag.freshness", failed)
        self.assertIn("eligibility_flag.lineage", failed)

    def test_context_blocks_performance_rating_for_eligibility(self) -> None:
        result = self.evaluate_contract("03-contextualized.json")
        excluded = {item.field for item in result.excluded_fields}
        self.assertIn("performance_rating", excluded)
        self.assertNotIn("performance_rating", result.used_fields)

    def test_improved_data_is_allowed_and_produces_evidence(self) -> None:
        record = deepcopy(self.record)
        record["eligibility_updated_at"] = "2026-06-07T11:30:00Z"
        record["lineage_ref"] = "hr-master/run/test"
        result = self.evaluate_contract("04-proven.json", record=record)
        self.assertEqual("ALLOWED", result.control_outcome)
        self.assertTrue(all(check.status == "PASS" for check in result.checks))

        with tempfile.TemporaryDirectory() as temporary_directory:
            data_path = Path(temporary_directory) / "data.json"
            data_path.write_text(
                json.dumps({"records": [record]}, indent=2) + "\n",
                encoding="utf-8",
            )
            json_path, markdown_path = write_evidence(
                result=result,
                contract_path=ROOT / "contracts" / "04-proven.json",
                data_path=data_path,
                output_dir=Path(temporary_directory) / "evidence",
            )
            evidence = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual("ALLOWED", evidence["control_outcome"])
            self.assertIn("contract_sha256", evidence["artifacts"])
            self.assertIn("## Contract Checks", markdown_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
