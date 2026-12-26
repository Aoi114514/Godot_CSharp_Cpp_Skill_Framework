#!/usr/bin/env python3
"""Toggle local Godot scene visibility without exposing versioned Tests/."""

import argparse
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[4]


def set_mode(mode: str) -> None:
    sandbox = ROOT / "Sandbox"
    legacy = ROOT / "Test"
    tests = ROOT / "Tests"
    if mode == "status":
        for folder in (tests, sandbox, legacy):
            state = "hidden" if (folder / ".gdignore").is_file() else "visible"
            print(f"{folder.name}/: {state if folder.is_dir() else 'absent'}")
        return

    if not (tests / ".gdignore").is_file():
        raise ValueError("restore the tracked Tests/.gdignore before toggling local scenes")
    for folder in (sandbox, legacy):
        if folder.resolve() != folder or (folder / ".gdignore").is_symlink():
            raise ValueError(f"refusing linked sandbox or marker: {folder}")

    sandbox.mkdir(exist_ok=True)
    marker = sandbox / ".gdignore"
    if mode == "editor":
        (sandbox / "SandboxScenes").mkdir(exist_ok=True)
        if marker.exists():
            if not marker.is_file() or marker.stat().st_size:
                raise ValueError("Sandbox/.gdignore is not an empty marker; inspect it manually")
            marker.unlink()
        print("Sandbox/ visible in Godot; run --mode export before packaging.")
        return

    for folder in (sandbox, legacy):
        if folder.is_dir():
            (folder / ".gdignore").touch(exist_ok=True)
            print(f"{folder.name}/.gdignore active")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("export", "editor", "status"), default="status")
    parser.add_argument("--scaffold-tests", action="store_true", help="Deprecated; Tests/ is now tracked.")
    args = parser.parse_args()
    if args.scaffold_tests:
        print("--scaffold-tests is obsolete; run scripts/run_tests.py against versioned Tests/.")
    try:
        set_mode(args.mode)
    except (ValueError, OSError) as exc:
        print(f"[TEST-ISOLATION] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
