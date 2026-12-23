#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PYPROJECT = ROOT / "pyproject.toml"
INIT_FILE = ROOT / "src" / "pytest_embedded_arduino_cli" / "__init__.py"
CHANGELOG = ROOT / "CHANGELOG.md"


def bump_version(current: str, part: str) -> str:
    major, minor, patch = map(int, current.split("."))
    if part == "major":
        return f"{major + 1}.0.0"
    if part == "minor":
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def current_version() -> str:
    match = re.search(r'(?m)^version = "(\d+\.\d+\.\d+)"$', PYPROJECT.read_text(encoding="utf-8"))
    if match is None:
        raise RuntimeError("Failed to read version from pyproject.toml")
    return match.group(1)


def update_pyproject(version: str) -> None:
    text = PYPROJECT.read_text(encoding="utf-8")
    updated = re.sub(
        r'(?m)^version = "[^"]+"$',
        f'version = "{version}"',
        text,
        count=1,
    )
    if updated == text:
        raise RuntimeError("Failed to update version in pyproject.toml")
    PYPROJECT.write_text(updated, encoding="utf-8")


def update_init(version: str) -> None:
    text = INIT_FILE.read_text(encoding="utf-8")
    updated = re.sub(
        r'(?m)^__version__ = "[^"]+"$',
        f'__version__ = "{version}"',
        text,
        count=1,
    )
    if updated == text:
        raise RuntimeError("Failed to update __version__ in __init__.py")
    INIT_FILE.write_text(updated, encoding="utf-8")


def update_changelog(version: str) -> None:
    lines = CHANGELOG.read_text(encoding="utf-8").splitlines()
    try:
        unreleased_idx = lines.index("## Unreleased")
    except ValueError as exc:
        raise RuntimeError("CHANGELOG.md must contain '## Unreleased'") from exc

    tail_start = len(lines)
    for i in range(unreleased_idx + 1, len(lines)):
        if lines[i].startswith("## "):
            tail_start = i
            break

    unreleased_block = lines[unreleased_idx + 1 : tail_start]
    unreleased_items = [line for line in unreleased_block if line.strip()]

    new_lines: list[str] = []
    new_lines.extend(lines[: unreleased_idx + 1])
    new_lines.append("")
    new_lines.append(f"## {version}")
    if unreleased_items:
        new_lines.extend(unreleased_items)
    else:
        new_lines.append("- (EN) No user-facing changes recorded.")
        new_lines.append("- (JA) ユーザー向け変更の記録はありません。")
    if tail_start < len(lines):
        new_lines.append("")
        new_lines.extend(lines[tail_start:])

    CHANGELOG.write_text("\n".join(new_lines).rstrip() + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare release version and changelog.")
    target = parser.add_mutually_exclusive_group(required=True)
    target.add_argument("--bump", choices=("patch", "minor", "major"), help="Raise this part of the current version")
    target.add_argument("--version", help="Release version (e.g. 0.1.0)")
    args = parser.parse_args()

    version = bump_version(current_version(), args.bump) if args.bump else args.version.strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit("Version must be semantic format: X.Y.Z")

    update_pyproject(version)
    update_init(version)
    update_changelog(version)
    print(f"Prepared release: {version}")


if __name__ == "__main__":
    main()
