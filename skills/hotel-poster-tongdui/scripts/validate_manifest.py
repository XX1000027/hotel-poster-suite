#!/usr/bin/env python3
"""Compatibility alias for the fail-closed Tongdui asset harness.

The old one-argument semantic-only path is intentionally removed because it
could bypass asset parity, Hero prompt validation and preview freshness.
"""
from __future__ import annotations

import subprocess
import sys

harness = "/__HOTEL_POSTER_SUITE__/agent/skills/hotel-poster-tongdui/scripts/tongdui_asset_harness.py"
result = subprocess.run([sys.executable, harness, "validate", *sys.argv[1:]], check=False)
raise SystemExit(result.returncode)
