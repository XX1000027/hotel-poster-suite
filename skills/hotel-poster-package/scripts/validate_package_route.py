#!/usr/bin/env python3
"""Legacy command alias; Package v2 is the only active route validator."""
from __future__ import annotations

import importlib.util
import pathlib


TARGET = pathlib.Path(__file__).with_name("validate_package_route_v2.py")


def main() -> int:
    spec = importlib.util.spec_from_file_location("package_route_validator_v2_alias", TARGET)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {TARGET}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.main()


if __name__ == "__main__":
    raise SystemExit(main())
