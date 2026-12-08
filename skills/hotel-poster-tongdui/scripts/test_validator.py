#!/usr/bin/env python3
"""Forward tests for the tongdui semantic validator."""
from __future__ import annotations

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time


SOURCE = pathlib.Path("/__HOTEL_POSTER_SUITE__/home/Downloads/余杭精品民宿2店通兑-full-poster")
VALIDATOR = pathlib.Path("/__HOTEL_POSTER_SUITE__/agent/hooks/tongdui-validator.py")


def run(html: pathlib.Path, expected: int) -> None:
    result = subprocess.run(
        [sys.executable, str(VALIDATOR), str(html)],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    actual = 0 if result.returncode == 0 else 1
    if actual != expected:
        raise AssertionError(result.stdout)


with tempfile.TemporaryDirectory(prefix="tongdui-validator-") as tmp:
    case = pathlib.Path(tmp) / "通兑-case"
    shutil.copytree(SOURCE, case)
    html = case / "index.html"
    manifest_path = case / "tongdui-manifest.json"
    preview = case / "preview.png"

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["version"] = "1.1"
    manifest["asset_plan"] = str(case / "asset-plan.json")
    manifest["image_package"] = str(case / "image-package.json")
    manifest["content_contract"] = str(case / "content-contract.json")
    manifest["hero_prompt"] = {
        "prompt": str(case / "hero-prompt.md"),
        "contract": str(case / "hero-prompt-contract.json"),
        "report": str(case / "hero-prompt-validation.json"),
    }
    manifest["visual_qa"]["status"] = "passed"
    manifest["visual_qa"]["preview_path"] = str(preview)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    time.sleep(0.01)
    preview.touch()
    # The historical fixture intentionally has the old translucent 22px address.
    run(html, expected=1)
    fixed_html = html.read_text(encoding="utf-8").replace(
        '.hero__addr{color:rgba(255,255,255,.88);font:500 22px/1 var(--text);white-space:nowrap}',
        '.hero__addr{color:#fff;font:400 28px/1 "PingFang SC",sans-serif;opacity:1;text-shadow:none;filter:none;white-space:nowrap}',
    )
    html.write_text(fixed_html, encoding="utf-8")
    time.sleep(0.01)
    preview.touch()
    run(html, expected=0)

    broken = json.loads(manifest_path.read_text(encoding="utf-8"))
    broken["render_order"] = ["hero", "package", "group:daohe", "group:danzhuyuan", "notice"]
    manifest_path.write_text(json.dumps(broken, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    run(html, expected=1)

    manifest_path.unlink()
    run(html, expected=1)

print("[ok] tongdui semantic validator forward tests")
