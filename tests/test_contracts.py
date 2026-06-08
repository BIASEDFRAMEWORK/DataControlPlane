from __future__ import annotations

import json
import unittest
from pathlib import Path

from scripts.validate_contract import validate_contract


ROOT = Path(__file__).resolve().parents[1]


class ContractValidationTests(unittest.TestCase):
    def test_all_demo_contracts_are_valid(self) -> None:
        for path in sorted((ROOT / "contracts").glob("*.json")):
            with self.subTest(contract=path.name):
                contract = json.loads(path.read_text(encoding="utf-8"))
                self.assertEqual([], validate_contract(contract))


if __name__ == "__main__":
    unittest.main()
