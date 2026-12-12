#!/usr/bin/env python3
"""
test_persistent_spelling.py - Checks that the audits follow both spellings of the
persistent condition tags.

- audit_mes_references.ps1 must check a [MES Mission]'s [PersistentEventConditionIds:]
  (the correct spelling MES parses from 2.77.00) and both spellings of an [MES Event]'s
  [PersistentConditionIds:] (the correct one parsed on MES master from 49151fc).
- audit_unknown_tags.py must accept both Event spellings, since the tag cache is built
  from master.

Usage:
  uv run scripts/test_persistent_spelling.py

Exit code: 0 = both audits behave as above, 1 = one doesn't.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent

PROFILES = {
    "TEST_Mission": [
        "[MES Mission]",
        "[PersistentEventConditionIds:TEST_MissingCondition]",
    ],
    "TEST_Event": [
        "[MES Event]",
        "[PersistentConditionIds:TEST_MissingCorrectSpelling]",
    ],
    "TEST_EventOldSpelling": [
        "[MES Event]",
        "[PersistantConditionIds:TEST_MissingOldSpelling]",
    ],
}


def write_mod(data_dir: Path) -> None:
    components = []
    for subtype, lines in PROFILES.items():
        body = "\n".join("        " + line for line in lines)
        components.append(
            '    <EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">\n'
            f"      <Id>\n        <TypeId>Inventory</TypeId>\n        <SubtypeId>{subtype}</SubtypeId>\n      </Id>\n"
            f"      <Description>\n{body}\n      </Description>\n    </EntityComponent>\n"
        )
    sbc = (
        '<?xml version="1.0"?>\n<Definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xmlns:xsd="http://www.w3.org/2001/XMLSchema">\n  <EntityComponents>\n'
        + "".join(components)
        + "  </EntityComponents>\n</Definitions>\n"
    )
    (data_dir / "PersistentSpelling.sbc").write_text(sbc, encoding="utf-8")


def run(cmd: list[str]) -> str:
    result = subprocess.run(cmd, cwd=SKILL_ROOT, capture_output=True, text=True)
    return result.stdout + result.stderr


def main() -> None:
    out_dir = Path(tempfile.mkdtemp(prefix="mes-persistent-"))
    data_dir = out_dir / "Data"
    data_dir.mkdir()
    write_mod(data_dir)

    ps = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
    refs = run(ps + ["scripts/audit_mes_references.ps1", "-Path", str(data_dir), "-SkipPrefabs"])
    unknown = run([sys.executable, "scripts/audit_unknown_tags.py", str(data_dir)])
    shutil.rmtree(out_dir, ignore_errors=True)

    checks = {
        "audit_mes_references reports the Mission's missing condition": "TEST_MissingCondition" in refs,
        "audit_mes_references follows the Event's [PersistentConditionIds:]": "TEST_MissingCorrectSpelling" in refs,
        "audit_mes_references follows the Event's [PersistantConditionIds:]": "TEST_MissingOldSpelling" in refs,
        "audit_unknown_tags accepts both Event spellings": "ConditionIds" not in unknown,
    }
    for label, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}: {label}")
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == "__main__":
    main()
