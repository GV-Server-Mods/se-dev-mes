#!/usr/bin/env python3
"""
test_send_damager.py - Checks that audit_mes_tags.ps1 warns on [SendDamagerEntityId:true],
which never sends the attacker, and stays quiet when it is false or absent.

Usage:
  uv run scripts/test_send_damager.py

Exit code: 0 = the audit behaves as above, 1 = it doesn't.
"""

import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent

PROFILE = """    <EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">
      <Id>
        <TypeId>Inventory</TypeId>
        <SubtypeId>TEST_{name}</SubtypeId>
      </Id>
      <Description>
        [RivalAI Command]
        [CommandCode:Test]
        {tag}
      </Description>
    </EntityComponent>
"""


def warnings(name: str, tag: str) -> int:
    with tempfile.TemporaryDirectory(prefix="mes-damager-") as folder:
        sbc = (
            '<?xml version="1.0"?>\n<Definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
            f"  <EntityComponents>\n{PROFILE.format(name=name, tag=tag)}  </EntityComponents>\n</Definitions>\n"
        )
        (Path(folder) / f"{name}.sbc").write_text(sbc, encoding="utf-8")
        result = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "scripts/audit_mes_tags.ps1", "-Path", folder],
            cwd=SKILL_ROOT, capture_output=True, text=True)
        return (result.stdout + result.stderr).count("never sends the attacker")


def main() -> None:
    checks = {
        "warns once on [SendDamagerEntityId:true]": warnings("On", "[SendDamagerEntityId:true]") == 1,
        "quiet on [SendDamagerEntityId:false]": warnings("Off", "[SendDamagerEntityId:false]") == 0,
        "quiet on [SendTargetEntityId:true]": warnings("Target", "[SendTargetEntityId:true]") == 0,
    }
    for label, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}: {label}")
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == "__main__":
    main()
