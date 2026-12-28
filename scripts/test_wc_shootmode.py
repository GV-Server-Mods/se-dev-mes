#!/usr/bin/env python3
"""
test_wc_shootmode.py - Checks that wc_shootmode.py reads a switch missing from saved WeaponCore settings
as the value WeaponCore loads for it, and writes an explicit 0 to turn such a switch off.

Usage:
  uv run scripts/test_wc_shootmode.py

Exit code: 0 = pass, 1 = fail.
"""

import sys

from wc_shootmode import NEUTRALS_FIELD, build, get_flag, set_flag

GRIDS_FIELD = 14
OVERRIDES = build([[9, 0, 0], [26, 0, 0], [27, 0, 0]])


def failures() -> list[str]:
    grids_off = set_flag(OVERRIDES, GRIDS_FIELD, 0)
    neutrals_on = set_flag(OVERRIDES, NEUTRALS_FIELD, 1)
    checks = {
        "a missing target switch reads as on": get_flag(OVERRIDES, GRIDS_FIELD) == (1, None),
        "a saved 0 reads as off": get_flag(OVERRIDES, 9) == (0, None),
        "missing Neutrals reads as off": get_flag(OVERRIDES, NEUTRALS_FIELD) == (0, None),
        "turning on what is on by default changes nothing": set_flag(OVERRIDES, GRIDS_FIELD, 1) is None,
        "turning a default-on switch off writes 0": grids_off is not None and get_flag(grids_off, GRIDS_FIELD) == (0, None),
        "Neutrals can be turned on": neutrals_on is not None and get_flag(neutrals_on, NEUTRALS_FIELD) == (1, None),
    }
    return [name for name, passed in checks.items() if not passed]


def main() -> int:
    failed = failures()
    for name in failed:
        print(f"FAIL: {name}")
    if not failed:
        print("OK")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
