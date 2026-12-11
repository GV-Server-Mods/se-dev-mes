#!/usr/bin/env python3
"""Verify audit_mes_references.ps1 warns when [IgnoreGlobalBlockReplacer:true] is only in referenced manipulation profiles."""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent

SPAWN_GROUPS = {
    "TEST_SG_DirectIgnored": [
        "[Modular Encounters SpawnGroup]",
        "[ManipulationProfiles:TEST_Manip_OptOut]",
    ],
    "TEST_SG_GroupIgnored": [
        "[Modular Encounters SpawnGroup]",
        "[ManipulationGroups:TEST_ManipGroup_OptOut]",
    ],
    "TEST_SG_InlineOk": [
        "[Modular Encounters SpawnGroup]",
        "[IgnoreGlobalBlockReplacer:true]",
        "[ManipulationProfiles:TEST_Manip_OptOut]",
    ],
    "TEST_SG_PrefabDataOk": [
        "[Modular Encounters SpawnGroup]",
        "[PrefabData:TEST_PrefabData_OptOut]",
        "[ManipulationProfiles:TEST_Manip_OptOut]",
    ],
}

PROFILES = {
    "TEST_Manip_OptOut": [
        "[MES Manipulation]",
        "[IgnoreGlobalBlockReplacer:true]",
    ],
    "TEST_ManipGroup_OptOut": [
        "[MES Manipulation Group]",
        "[ManipulationProfiles:TEST_Manip_OptOut]",
    ],
    "TEST_PrefabData_OptOut": [
        "[MES Prefab Data]",
        "[ManipulationProfiles:TEST_Manip_OptOut]",
    ],
}


def write_fixture(data_dir: Path) -> None:
    """Write a minimal MES mod fixture covering ignored and valid IgnoreGlobalBlockReplacer placements."""
    spawn_groups_xml = []
    for subtype, lines in SPAWN_GROUPS.items():
        body = "\n".join("        " + line for line in lines)
        spawn_groups_xml.append(
            "    <SpawnGroup>\n"
            f"      <Id>\n        <TypeId>SpawnGroupDefinition</TypeId>\n        <SubtypeId>{subtype}</SubtypeId>\n      </Id>\n"
            f"      <Description>\n{body}\n      </Description>\n"
            "      <Prefabs />\n"
            "    </SpawnGroup>\n"
        )

    components_xml = []
    for subtype, lines in PROFILES.items():
        body = "\n".join("        " + line for line in lines)
        components_xml.append(
            '    <EntityComponent xsi:type="MyObjectBuilder_InventoryComponentDefinition">\n'
            f"      <Id>\n        <TypeId>Inventory</TypeId>\n        <SubtypeId>{subtype}</SubtypeId>\n      </Id>\n"
            f"      <Description>\n{body}\n      </Description>\n    </EntityComponent>\n"
        )

    sbc = (
        '<?xml version="1.0"?>\n'
        '<Definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
        'xmlns:xsd="http://www.w3.org/2001/XMLSchema">\n'
        "  <SpawnGroups>\n"
        + "".join(spawn_groups_xml)
        + "  </SpawnGroups>\n"
        "  <EntityComponents>\n"
        + "".join(components_xml)
        + "  </EntityComponents>\n"
        "</Definitions>\n"
    )
    (data_dir / "IgnoreGlobalBlockReplacer.sbc").write_text(sbc, encoding="utf-8")


def run_audit(data_dir: Path) -> str:
    """Run audit_mes_references.ps1 on the fixture Data directory."""
    cmd = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        "scripts/audit_mes_references.ps1",
        "-Path",
        str(data_dir),
        "-SkipPrefabs",
    ]
    result = subprocess.run(cmd, cwd=SKILL_ROOT, capture_output=True, text=True, check=False)
    return result.stdout + result.stderr


def main() -> None:
    """Create the fixture, run the audit, and assert Pass 4d warnings."""
    out_dir = Path(tempfile.mkdtemp(prefix="mes-ignore-global-"))
    data_dir = out_dir / "Data"
    data_dir.mkdir()
    try:
        write_fixture(data_dir)
        output = run_audit(data_dir)
    finally:
        shutil.rmtree(out_dir, ignore_errors=True)

    checks = {
        "warns on manipulation profile with ignored opt-out": "Ignored IgnoreGlobalBlockReplacer: manipulation profile 'TEST_Manip_OptOut'" in output,
        "lists direct [ManipulationProfiles:] spawn group": "TEST_SG_DirectIgnored" in output,
        "lists [ManipulationGroups:] spawn group": "TEST_SG_GroupIgnored" in output,
        "does not warn when SpawnGroup sets [IgnoreGlobalBlockReplacer:true]": "TEST_SG_InlineOk" not in output,
        "does not warn when PrefabData manipulation sets [IgnoreGlobalBlockReplacer:true]": "TEST_SG_PrefabDataOk" not in output,
    }
    for label, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}: {label}")
    if not all(checks.values()):
        print("\n--- Audit Output ---\n" + output)
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == "__main__":
    main()
