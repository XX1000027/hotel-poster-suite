#!/usr/bin/env python3
"""Validate recorded Rooms review evidence; does not perform visual recognition."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'hotel-poster-full-poster/scripts'))
from poster_asset_harness import rooms_photo_selection_errors

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image_package', type=Path)
    args = parser.parse_args()
    errors = rooms_photo_selection_errors(json.loads(args.image_package.read_text()))
    for error in errors:
        print('[FAIL] ' + error)
    if not errors:
        print('[ok] Rooms selection records match sources and order; visual judgement remains human-reviewed')
    return 2 if errors else 0

if __name__ == '__main__':
    sys.exit(main())
