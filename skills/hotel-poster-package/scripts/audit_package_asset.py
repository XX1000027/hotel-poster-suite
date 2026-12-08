#!/usr/bin/env python3
"""Consistency-audit adapter for the package HTML validator."""
from __future__ import annotations
import pathlib
import sys
from validate_package_html import validate

if len(sys.argv) != 3:
    raise SystemExit("usage: audit_package_asset.py <module> <asset>")
violations = validate(pathlib.Path(sys.argv[2]).expanduser())
for violation in violations:
    print(violation)
raise SystemExit(1 if violations else 0)
