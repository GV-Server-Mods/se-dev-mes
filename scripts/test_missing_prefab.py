#!/usr/bin/env python3
"""Verify audit_mes_references.ps1 reports spawn groups that name a prefab the game cannot find."""

import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
HEADER = '<?xml version="1.0"?>\n<Definitions xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
CONSEQUENCE = "every prefab after it and all its <Voxels> are dropped"
VANILLA_PREFAB = "P26_HaulerWreck"
SPAWN_GROUP = "TEST_SG"


def spawn_group_xml(prefab_ids: list[str]) -> str:
    """Build one MES spawn group that lists the given prefabs."""
    prefabs = "".join(f'        <Prefab SubtypeId="{prefab_id}"><Speed>0</Speed></Prefab>\n' for prefab_id in prefab_ids)
    return (
        HEADER + "  <SpawnGroups>\n    <SpawnGroup>\n"
        f"      <Id>\n        <TypeId>SpawnGroupDefinition</TypeId>\n        <SubtypeId>{SPAWN_GROUP}</SubtypeId>\n      </Id>\n"
        "      <Description>\n        [Modular Encounters SpawnGroup]\n      </Description>\n"
        f"      <Prefabs>\n{prefabs}      </Prefabs>\n"
        "    </SpawnGroup>\n  </SpawnGroups>\n</Definitions>\n"
    )


def prefab_xml(prefab_id: str) -> str:
    """Build a prefab file that defines one prefab."""
    return (
        HEADER + "  <Prefabs>\n    <Prefab>\n"
        f"      <Id>\n        <TypeId>PrefabDefinition</TypeId>\n        <SubtypeId>{prefab_id}</SubtypeId>\n      </Id>\n"
        "    </Prefab>\n  </Prefabs>\n</Definitions>\n"
    )


def run_audit(prefab_ids: list[str]) -> subprocess.CompletedProcess[str]:
    """Audit a throwaway mod that defines TEST_Ship and whose spawn group lists the given prefabs."""
    with tempfile.TemporaryDirectory(prefix="mes-missing-prefab-") as folder:
        data_dir = Path(folder) / "Data"
        (data_dir / "Prefabs").mkdir(parents=True)
        (data_dir / "SpawnGroups.sbc").write_text(spawn_group_xml(prefab_ids), encoding="utf-8")
        (data_dir / "Prefabs" / "TEST_Ship.sbc").write_text(prefab_xml("TEST_Ship"), encoding="utf-8")
        return subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
             "scripts/audit_mes_references.ps1", "-Path", str(data_dir)],
            cwd=SKILL_ROOT, capture_output=True, text=True, check=False,
        )


def main() -> None:
    """Audit missing, wrong-case, spawn-group-named and valid prefab lists, and check what each one reports."""
    missing = run_audit(["TEST_Ship", "TEST_Typo"])
    wrong_case = run_audit(["TEST_ship"])
    same_name = run_audit([SPAWN_GROUP])
    valid = run_audit(["TEST_Ship", VANILLA_PREFAB])

    checks = {
        "missing prefab is an error": "Missing Reference (SpawnGroupPrefab): 'TEST_Typo'" in missing.stdout,
        "missing prefab names what the game drops": CONSEQUENCE in missing.stdout,
        "missing prefab fails the audit": missing.returncode != 0,
        "wrong-case prefab is an error": "The prefab is named 'TEST_Ship' (case matters)" in wrong_case.stdout,
        "wrong-case prefab fails the audit": wrong_case.returncode != 0,
        "spawn group's own name does not hide a missing prefab": "(SpawnGroupPrefab): 'TEST_SG'" in same_name.stdout,
        "defined and vanilla prefabs pass": valid.returncode == 0 and "SpawnGroupPrefab" not in valid.stdout,
    }
    for label, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}: {label}")
    if not all(checks.values()):
        print("\n--- Audit Output ---\n" + missing.stdout + wrong_case.stdout + same_name.stdout + valid.stdout + valid.stderr)
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == "__main__":
    main()
