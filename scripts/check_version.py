#!/usr/bin/env python3
"""Verify that the development package version and documented stable release agree."""

from __future__ import annotations

import re
import subprocess
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    with (ROOT / "pyproject.toml").open("rb") as handle:
        package_version = tomllib.load(handle)["project"]["version"]

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    match = re.search(
        r"## Current Release\s+\*\*(v[0-9]+\.[0-9]+\.[0-9]+)\*\*",
        readme,
    )
    if not match:
        print("README.md: could not find the Current Release version.", file=sys.stderr)
        return 1

    try:
        latest_tag = subprocess.check_output(
            ["git", "describe", "--tags", "--abbrev=0"],
            cwd=ROOT,
            text=True,
            stderr=subprocess.STDOUT,
        ).strip()
    except subprocess.CalledProcessError as exc:
        print(f"Could not determine latest Git tag: {exc.output}", file=sys.stderr)
        return 1

    if match.group(1) != latest_tag:
        print(
            f"README release {match.group(1)} does not match latest Git tag {latest_tag}.",
            file=sys.stderr,
        )
        return 1

    if not re.fullmatch(r"0\.2\.0\.dev[0-9]+", package_version):
        print(
            f"main must use an unreleased 0.2.0.devN version; found {package_version}.",
            file=sys.stderr,
        )
        return 1

    print(f"Version metadata OK: stable={latest_tag}, main={package_version}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
