#!/usr/bin/env python3
from __future__ import annotations

import importlib.util
import json
import pathlib
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
HARNESS_PATH = ROOT / "scripts/poster_asset_harness.py"
sys.path.insert(0, str(HARNESS_PATH.parent))
SPEC = importlib.util.spec_from_file_location("poster_asset_harness_repeat_roles", HARNESS_PATH)
assert SPEC and SPEC.loader
HARNESS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(HARNESS)


class OrientalRepeatRoleCountsTest(unittest.TestCase):
    def test_repeat_counts_follow_normalized_content_not_asset_demo(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            contract_path = pathlib.Path(temp_dir) / "content-contract.json"
            contract_path.write_text(json.dumps({
                "package": {
                    "benefits": [
                        {"category": "食", "items": ["早餐", "下午茶"]},
                        {"category": "享", "items": ["接送"]},
                    ],
                    "rules": [
                        {"key": "可使用日期：", "value": "即日起"},
                        {"key": "加价规则：", "value": "平日不加价"},
                        {"key": "", "value": "国庆补差价"},
                    ],
                }
            }, ensure_ascii=False), encoding="utf-8")
            plan = {
                "content_contract": str(contract_path),
                "preflight": {"package_style": {"id": "oriental"}},
                "modules": [{
                    "id": "package-main",
                    "asset": str(pathlib.Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/hotel-poster-package/assets/oriental/package-E-oriental.html"),
                    "package_family": {"variant": "oriental"},
                }],
            }
            counts = HARNESS.derive_oriental_role_counts(plan)
            self.assertIsNotNone(counts)
            self.assertEqual(counts["benefit-tag"], 2)
            self.assertEqual(counts["benefit-body"], 2)
            self.assertEqual(counts["rule-key"], 2)
            self.assertEqual(counts["rule-body"], 2)


if __name__ == "__main__":
    unittest.main()
