#!/usr/bin/env python3
import argparse
import importlib.util
import json
from pathlib import Path
import re


VALIDATOR = Path("/__HOTEL_POSTER_SUITE__/agent") / "hooks/poster-module-validator.py"
SPEC = importlib.util.spec_from_file_location("poster_module_validator", VALIDATOR)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
SPEC.loader.exec_module(MODULE)


def fail(errors: list[str], message: str) -> None:
    errors.append(message)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--routing", type=Path, required=True)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    routing = json.loads(args.routing.read_text(encoding="utf-8"))
    root = (args.root or args.routing.parent.parent).resolve()
    registry_path = Path(routing["registry"])
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    registry_by_id = {item["id"]: item for item in registry["layouts"]}
    expected_role = routing["asset_role"]
    errors: list[str] = []
    checks = []
    seen_ids: set[str] = set()
    seen_assets: set[Path] = set()
    seen_identities: set[tuple[str, str]] = set()

    for route in routing["routes"]:
        route_id = route["registry_id"]
        asset = (root / route["asset"]).resolve()
        identity = (route["identity_attribute"], route["identity_token"])
        route_errors: list[str] = []

        if route_id in seen_ids:
            route_errors.append(f"duplicate registry_id: {route_id}")
        if asset in seen_assets:
            route_errors.append(f"duplicate asset path: {asset}")
        if identity in seen_identities:
            route_errors.append(f"duplicate identity: {identity[0]}={identity[1]}")
        seen_ids.add(route_id)
        seen_assets.add(asset)
        seen_identities.add(identity)

        if not asset.is_file():
            route_errors.append(f"asset does not exist: {asset}")
        elif any(part in {"catalog", "legacy"} for part in asset.parts):
            route_errors.append(f"catalog/legacy asset is not selectable: {asset}")
        else:
            html = MODULE.read_html(asset)
            role_pattern = rf'<meta[^>]+name=["\']asset-role["\'][^>]+content=["\']{re.escape(expected_role)}["\']'
            if not re.search(role_pattern, html, re.IGNORECASE):
                route_errors.append(f"missing asset-role={expected_role}: {asset.name}")
            if html.count("data-zone1-section-id=") != 1:
                route_errors.append(f"asset must contain exactly one Zone1 section: {asset.name}")
            identity_pattern = rf'{re.escape(identity[0])}=["\']{re.escape(identity[1])}["\']'
            if not re.search(identity_pattern, html):
                route_errors.append(f"identity token missing: {identity[0]}={identity[1]} in {asset.name}")
            actual_slots = set(re.findall(r'data-copy-slot=["\']([^"\']+)["\']', html))
            expected_slots = set(route.get("copy_slots", []))
            if actual_slots != expected_slots:
                route_errors.append(
                    f"copy slots differ for {asset.name}: expected={sorted(expected_slots)} actual={sorted(actual_slots)}"
                )
            for href in re.findall(r'<link[^>]+rel=["\']stylesheet["\'][^>]+href=["\']([^"\']+)["\']', html, re.IGNORECASE):
                if "://" not in href and not (asset.parent / href).is_file():
                    route_errors.append(f"linked stylesheet does not exist: {asset.name} -> {href}")
            route_errors.extend(MODULE.validate_zone1(asset, html))

        registry_item = registry_by_id.get(route_id)
        if not registry_item:
            route_errors.append(f"registry entry missing: {route_id}")
        else:
            if "zone1" not in registry_item.get("modules", []):
                route_errors.append(f"registry entry is not enabled for zone1: {route_id}")
            registered_asset = registry_item.get("assets", {}).get("html")
            if registered_asset != str(asset):
                route_errors.append(
                    f"registry asset mismatch for {route_id}: expected={asset} actual={registered_asset}"
                )
            registry_slots = set(registry_item.get("requiredTextSlots", [])) | set(
                registry_item.get("optionalTextSlots", [])
            )
            if registry_slots != set(route.get("copy_slots", [])):
                route_errors.append(
                    f"registry copy slots differ for {route_id}: expected={sorted(route.get('copy_slots', []))} actual={sorted(registry_slots)}"
                )

        errors.extend(route_errors)
        checks.append({
            "registry_id": route_id,
            "asset": str(asset),
            "identity": {identity[0]: identity[1]},
            "status": "failed" if route_errors else "passed",
            "errors": route_errors,
        })

    marked_assets = {
        path.resolve()
        for path in (root / "assets").glob("*.html")
        if re.search(
            rf'<meta[^>]+name=["\']asset-role["\'][^>]+content=["\']{re.escape(expected_role)}["\']',
            path.read_text(encoding="utf-8"),
            re.IGNORECASE,
        )
    }
    if marked_assets != seen_assets:
        missing = sorted(str(path) for path in marked_assets - seen_assets)
        stale = sorted(str(path) for path in seen_assets - marked_assets)
        if missing:
            fail(errors, f"canonical assets missing from routing index: {missing}")
        if stale:
            fail(errors, f"routing index contains assets without canonical role: {stale}")

    report = {
        "status": "passed" if not errors else "failed",
        "routing": str(args.routing),
        "registry": str(registry_path),
        "checks": checks,
        "errors": errors,
    }
    args.report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if errors:
        for error in errors:
            print(f"[FAIL] {error}")
        return 2
    print(f"[PASS] canonical asset routing: {len(checks)} routes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
