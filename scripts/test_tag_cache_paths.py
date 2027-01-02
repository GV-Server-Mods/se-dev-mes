#!/usr/bin/env python3
"""Verify the published repo, tag cache included, never records paths from this PC."""

import contextlib
import io
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import query_mes_tags

SKILL_ROOT = Path(__file__).resolve().parent.parent
COMMITTED_CACHE = Path(query_mes_tags.CACHE_FILE)
DRIVE_PATH = re.compile(r"\b[A-Za-z]:[\\/]")
# Any account name, so this file need not publish one; <user>, %USERNAME% and $env:... are placeholders.
USER_FOLDER = re.compile(r"[\\/]Users[\\/]+(?![<%$])[\w.-]+", re.IGNORECASE)
PARSER_LINE = '{"MinSpawnDistance", (s, o) => TagParse.TagIntCheck(s, ref MinSpawnDistance) },\n'


def build_from(mes_folder: Path) -> str:
    """Build a cache from a one-tag MES folder and return the JSON written, leaving the real cache alone."""
    (mes_folder / "SpawnProfile.cs").write_text(PARSER_LINE, encoding="utf-8")
    cache_file = mes_folder / "cache.json"
    real_cache_file = query_mes_tags.CACHE_FILE
    query_mes_tags.CACHE_FILE = str(cache_file)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            query_mes_tags.build_cache(str(mes_folder))
    finally:
        query_mes_tags.CACHE_FILE = real_cache_file
    return cache_file.read_text(encoding="utf-8")


def user_folder_lines() -> list[str]:
    """List file:line for every tracked line that names a user folder."""
    listing = subprocess.run(
        ["git", "ls-files", "-z"], cwd=SKILL_ROOT, capture_output=True, encoding="utf-8", check=True,
    )
    found: list[str] = []
    for name in filter(None, listing.stdout.split("\0")):
        text = (SKILL_ROOT / name).read_text(encoding="utf-8", errors="ignore")
        found += [f"{name}:{number}" for number, line in enumerate(text.splitlines(), 1) if USER_FOLDER.search(line)]
    return found


def main() -> None:
    """Check a freshly built cache, the committed one and every tracked file for local paths."""
    leaks = user_folder_lines()
    with tempfile.TemporaryDirectory(prefix="mes-cache-paths-") as folder:
        built = build_from(Path(folder))
        folder_name = Path(folder).name

    checks = {
        "test cache holds the tag": '"MinSpawnDistance"' in built,
        "built cache does not name the source folder": folder_name not in built,
        "built cache has no drive path": not DRIVE_PATH.search(built),
        "committed cache has no drive path": not DRIVE_PATH.search(COMMITTED_CACHE.read_text(encoding="utf-8")),
        "no tracked file names a user folder": not leaks,
    }
    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}: {name}")
    for leak in leaks:
        print(f"  user folder at {leak}")
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == "__main__":
    main()
