#!/usr/bin/env python3
"""
Manages the untracked `Test/` sandbox isolation marker (`Test/.gdignore`)
and optionally scaffolds `Test/CSharpTests/GodotFramework.Tests.csproj` (.NET 10 xUnit)
plus `Test/CppTests/CMakeLists.txt` (C++20 ASan/UBSan).

Modes:
  --mode export : Ensures `Test/.gdignore` exists so Godot completely excludes `Test/` from `.pck` exports.
  --mode editor : Removes `Test/.gdignore` (and scaffolds `Test/{CSharpTests,CppTests,SandboxScenes}`) so Sandbox `.tscn` scenes can run inside Godot Editor.
  --mode status : Prints current `Test/` visibility state.
"""

from __future__ import annotations
import argparse
import re
import sys
from pathlib import Path


def resolve_repo_root() -> Path:
    script_path = Path(__file__).resolve()
    if len(script_path.parents) >= 5 and script_path.parents[3].name == ".agents":
        return script_path.parents[4]
    return Path.cwd()


def detect_assembly_name(repo_root: Path) -> str:
    csprojs = sorted(repo_root.glob("*.csproj"))
    if csprojs:
        return csprojs[0].stem
    profile_path = repo_root / "project-profile.yaml"
    if profile_path.exists():
        match = re.search(
            r'^\s*assembly_name:\s*"?([^"#\n]+?)"?\s*(?:#.*)?$',
            profile_path.read_text(encoding="utf-8", errors="ignore"),
            flags=re.MULTILINE,
        )
        if match:
            return match.group(1).strip()
    return "GodotFramework"


def ensure_test_subdirs(repo_root: Path, test_dir: Path, scaffold_projects: bool) -> None:
    for sub in ("CSharpTests", "CppTests", "SandboxScenes"):
        (test_dir / sub).mkdir(parents=True, exist_ok=True)

    if scaffold_projects:
        tpl_dir = repo_root / ".agents" / "skills" / "godot-framework-router" / "templates"
        test_csproj = test_dir / "CSharpTests" / "GodotFramework.Tests.csproj"
        cs_tpl = tpl_dir / "GodotFramework.Tests.csproj.tpl"
        if not test_csproj.exists() and cs_tpl.exists():
            asm_name = detect_assembly_name(repo_root)
            content = cs_tpl.read_text(encoding="utf-8").replace("__ASSEMBLY_NAME__", asm_name)
            test_csproj.write_text(content, encoding="utf-8")
            print(f"[TEST-ISOLATION] Scaffolded `{test_csproj.relative_to(repo_root)}` (net10.0) -> `{asm_name}.csproj`.")

        cpp_test_cmake = test_dir / "CppTests" / "CMakeLists.txt"
        cpp_tpl = tpl_dir / "CppTestsCMakeLists.txt.tpl"
        if not cpp_test_cmake.exists() and cpp_tpl.exists():
            cpp_test_cmake.write_text(cpp_tpl.read_text(encoding="utf-8"), encoding="utf-8")
            print(f"[TEST-ISOLATION] Scaffolded `{cpp_test_cmake.relative_to(repo_root)}` (C++20 ASan/UBSan).")


def main() -> int:
    parser = argparse.ArgumentParser(description="Toggle Godot .gdignore isolation inside Test/ sandbox.")
    parser.add_argument(
        "--mode",
        choices=("export", "editor", "status"),
        default="status",
        help="Target isolation mode: 'export' (hide from Godot/pck), 'editor' (expose SandboxScenes to Godot), or 'status'.",
    )
    parser.add_argument(
        "--scaffold-tests",
        action="store_true",
        help="Generate `Test/CSharpTests/GodotFramework.Tests.csproj` and `Test/CppTests/CMakeLists.txt` from templates if absent.",
    )
    args = parser.parse_args()

    repo_root = resolve_repo_root()
    test_dir = repo_root / "Test"
    gdignore_file = test_dir / ".gdignore"

    if args.mode == "export":
        ensure_test_subdirs(repo_root, test_dir, args.scaffold_tests)
        gdignore_file.write_text("", encoding="utf-8")
        print("[TEST-ISOLATION] Mode=EXPORT: `Test/.gdignore` active. Godot will exclude `Test/` from imports and `.pck` archives.")
        return 0

    if args.mode == "editor":
        ensure_test_subdirs(repo_root, test_dir, args.scaffold_tests)
        if gdignore_file.exists():
            gdignore_file.unlink()
        print("[TEST-ISOLATION] Mode=EDITOR: `Test/.gdignore` removed. `Test/SandboxScenes/` is now visible inside Godot Editor.")
        return 0

    if not test_dir.exists():
        print("[TEST-ISOLATION] Status: `Test/` directory not yet created locally (untracked by Git).")
    elif gdignore_file.exists():
        print("[TEST-ISOLATION] Status: EXPORT-SAFE (`Test/.gdignore` present; hidden from Godot `.pck`).")
    else:
        print("[TEST-ISOLATION] Status: EDITOR-VISIBLE (`Test/.gdignore` absent; remember to run `--mode export` before packaging).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
