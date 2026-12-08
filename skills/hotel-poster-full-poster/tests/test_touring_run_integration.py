#!/usr/bin/env python3
"""Regression tests for the full-poster ↔ Touring Hero evidence chain."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
TOURING_VALIDATOR = (
    Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/touring-hero/scripts/validate_touring_run.py"
)
sys.path.insert(0, str(SCRIPTS))
SPEC = importlib.util.spec_from_file_location(
    "poster_asset_harness_touring_test",
    SCRIPTS / "poster_asset_harness.py",
)
HARNESS = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(HARNESS)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_png(path: Path, width: int = 1024, height: int = 1536) -> None:
    def chunk(name: bytes, data: bytes) -> bytes:
        checksum = zlib.crc32(name + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + name + data + struct.pack(">I", checksum)

    row = b"\x00" + b"\x00\x00\x00" * width
    data = b"\x89PNG\r\n\x1a\n"
    data += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    data += chunk(b"IDAT", zlib.compress(row * height))
    data += chunk(b"IEND", b"")
    path.write_bytes(data)


class TouringRunIntegrationTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="full-poster-touring-integration-")
        self.root = Path(self.temp.name)
        self.prompt = self.root / "hero-prompt.md"
        self.contract = self.root / "hero-contract.json"
        self.prompt_report = self.root / "hero-prompt-validation.json"
        self.background = self.root / "background.png"
        self.title = self.root / "title.png"
        self.output = self.root / "touring-output.png"
        for path in (self.background, self.title, self.output):
            write_png(path)
        self.prompt.write_text("validated prompt", encoding="utf-8")
        self.contract.write_text(json.dumps({
            "generation_model": "GPT Image 2",
            "output_width": 1024,
            "output_height": 1536,
            "required_upload_min": 2,
        }), encoding="utf-8")
        self.prompt_report.write_text(json.dumps({
            "status": "passed",
            "prompt_sha256": sha(self.prompt),
            "contract_sha256": sha(self.contract),
        }), encoding="utf-8")
        self.run_path = self.root / "touring-run.json"
        self.run = {
            "version": 2,
            "prompt_file": str(self.prompt),
            "contract_file": str(self.contract),
            "prompt_validation_report": str(self.prompt_report),
            "baseline": {
                "captured_at": "2026-07-27T10:00:00+08:00",
                "result_ids": ["old-result"],
            },
            "submission": {
                "clicked_at": "2026-07-27T10:01:00+08:00",
                "page_url": "https://touring.alibaba-inc.com/#/ai-image-generate-pro-home",
                "model": "GPT Image 2",
                "width": 1024,
                "height": 1536,
                "count": 1,
                "uploads": [str(self.background), str(self.title)],
            },
            "generating": {
                "observed": True,
                "observed_at": "2026-07-27T10:01:02+08:00",
                "visible_text": "正在为你生成图片,请稍等...",
                "generate_button_disabled": True,
            },
            "completion": {
                "observed": True,
                "observed_at": "2026-07-27T10:03:00+08:00",
                "generate_button_enabled": True,
            },
            "results": [{
                "id": "new-result",
                "source_url": "https://img.alicdn.com/a-ideaid_new-result-1024-1536.png",
                "output_file": str(self.output),
                "sha256": sha(self.output),
                "visual_validation": {
                    "status": "passed",
                    "title_exact": True,
                    "price_exact": True,
                    "highlights_exact": True,
                    "no_location_or_address": True,
                    "no_logo_or_topbar": True,
                    "no_watermark": True,
                    "background_fidelity": True,
                },
            }],
            "selected_result_id": "new-result",
        }
        self.report_path = self.root / "touring-run-validation.json"
        self._write_and_validate_run()

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _write_and_validate_run(self) -> None:
        self.run_path.write_text(json.dumps(self.run), encoding="utf-8")
        result = subprocess.run(
            [
                sys.executable,
                str(TOURING_VALIDATOR),
                "--run",
                str(self.run_path),
                "--report",
                str(self.report_path),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def _plan(self) -> dict:
        return {
            "hero_prompt_contract": {
                "file": str(self.prompt),
                "contract_file": str(self.contract),
                "validation_report": str(self.prompt_report),
            },
            "hero_touring_run": {
                "run_file": str(self.run_path),
                "validation_report": str(self.report_path),
                "selected_output": str(self.output),
                "selected_result_id": "new-result",
                "output_sha256": sha(self.output),
            },
            "preflight": {
                "hero_image": {
                    "mode": "finished-bitmap",
                    "source_kind": "touring-generated",
                    "source_file": str(self.output),
                    "source_sha256": sha(self.output),
                },
            },
        }

    def test_valid_run_is_bound(self) -> None:
        errors, paths = HARNESS.validate_hero_touring_run(self._plan())
        self.assertEqual(errors, [])
        self.assertEqual(paths["selected_output"], self.output.resolve())

    def test_historical_result_is_rejected_by_independent_validator(self) -> None:
        plan = self._plan()
        self.run["baseline"]["result_ids"].append("new-result")
        self.run_path.write_text(json.dumps(self.run), encoding="utf-8")
        report = json.loads(self.report_path.read_text(encoding="utf-8"))
        report["run_sha256"] = sha(self.run_path)
        self.report_path.write_text(json.dumps(report), encoding="utf-8")
        errors, _ = HARNESS.validate_hero_touring_run(plan)
        self.assertTrue(any("validator failed independently" in error for error in errors))

    def test_selected_output_hash_mismatch_is_rejected(self) -> None:
        plan = self._plan()
        plan["hero_touring_run"]["output_sha256"] = "bad"
        errors, _ = HARNESS.validate_hero_touring_run(plan)
        self.assertIn(
            "hero_touring_run output_sha256 differs from selected output",
            errors,
        )

    def test_selected_layout_requires_layout_validator_report(self) -> None:
        contract = json.loads(self.contract.read_text(encoding="utf-8"))
        contract.update({
            "hero_template_route": {
                "layout_match": "modern-design__subject-center__adaptive-color-editorial-band",
            },
            "layout_asset_manifest": str(
                Path("/__HOTEL_POSTER_SUITE__/agent") / "skills/touring-hero/assets/layouts/modern-design/"
                "subject-center__adaptive-color-editorial-band/asset.json"
            ),
        })
        self.contract.write_text(json.dumps(contract), encoding="utf-8")
        prompt_report = json.loads(self.prompt_report.read_text(encoding="utf-8"))
        prompt_report["contract_sha256"] = sha(self.contract)
        self.prompt_report.write_text(json.dumps(prompt_report), encoding="utf-8")
        self.run_path.write_text(json.dumps(self.run), encoding="utf-8")
        errors, _ = HARNESS.validate_hero_touring_run(self._plan())
        self.assertTrue(
            any("layout validator was not run" in error for error in errors),
            errors,
        )

    def test_frozen_report_hash_mismatch_is_rejected(self) -> None:
        plan = self._plan()
        plan["hero_touring_run"].update({
            "run_file_sha256": sha(self.run_path),
            "validation_report_sha256": "bad",
            "selected_output_sha256": sha(self.output),
        })
        errors, _ = HARNESS.validate_hero_touring_run(
            plan,
            require_frozen_hashes=True,
        )
        self.assertIn(
            "hero_touring_run.validation_report changed after asset-plan freeze",
            errors,
        )

    def test_html_must_reference_selected_output(self) -> None:
        html_path = self.root / "poster.html"
        html_path.write_text(
            f"<div class='hero' style=\"background-image:url('{self.output}')\"></div>",
            encoding="utf-8",
        )
        refs = HARNESS.html_local_file_references(
            html_path.read_text(encoding="utf-8"),
            html_path,
        )
        self.assertIn(self.output.resolve(), refs)
        html_path.write_text(
            "<div class='hero' style=\"background-image:url('wrong.png')\"></div>",
            encoding="utf-8",
        )
        refs = HARNESS.html_local_file_references(
            html_path.read_text(encoding="utf-8"),
            html_path,
        )
        self.assertNotIn(self.output.resolve(), refs)


if __name__ == "__main__":
    unittest.main()
