#!/usr/bin/env python3
"""Verify the tag cache, which is published, never records where the MES source sits on this PC."""

import contextlib
import io
import re
import sys
import tempfile
from pathlib import Path

import query_mes_tags

COMMITTED_CACHE = Path(query_mes_tags.CACHE_FILE)
DRIVE_PATH = re.compile(r"\b[A-Za-z]:[\\/]")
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


def main() -> None:
    """Check a freshly built cache and the committed one for local paths."""
    with tempfile.TemporaryDirectory(prefix="mes-cache-paths-") as folder:
        built = build_from(Path(folder))
        folder_name = Path(folder).name

    checks = {
        "test cache holds the tag": '"MinSpawnDistance"' in built,
        "built cache does not name the source folder": folder_name not in built,
        "built cache has no drive path": not DRIVE_PATH.search(built),
        "committed cache has no drive path": not DRIVE_PATH.search(COMMITTED_CACHE.read_text(encoding="utf-8")),
    }
    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}: {name}")
    sys.exit(0 if all(checks.values()) else 1)


if __name__ == "__main__":
    main()
