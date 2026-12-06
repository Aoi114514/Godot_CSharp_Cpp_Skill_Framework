#!/usr/bin/env python3
"""
Deterministic Day-0 Project Bootstrap & Existing Godot Project Adoption Script (v1.2).

Supports two workflows:
1. Fresh Repository Bootstrap:
   Generates `project.godot`, `<AssemblyName>.sln`, `<AssemblyName>.csproj` (Godot 4.7.2 + .NET 10 LTS),
   `Src/CSharp/Bootstrap/GameBootstrap.cs`, `assets/scenes/boot/app_bootstrap.tscn`, and
   `addons/native_export_helper/` from templates, and updates `project-profile.yaml`.
2. Adopt Existing Godot Project:
   Preserves an existing `project.godot` / `*.csproj` / `*.sln` created via Godot Editor while syncing
   `project-profile.yaml`, `addons/native_export_helper/`, and `Bootstrap` entry scene.

Usage:
  python3 .agents/skills/godot-framework-router/scripts/init_project.py --status
  python3 .agents/skills/godot-framework-router/scripts/init_project.py --name StarfrontTactics --arch ECS --init-git
"""

from __future__ import annotations
import argparse
import re
import subprocess
import sys
import uuid
from pathlib import Path


SUPPORTED_ARCHITECTURES = (
    "ECS",
    "MVP",
    "MVVM",
    "DDD",
    "StateChart",
    "Hybrid-DOD",
)


def resolve_repo_root() -> Path:
    script_path = Path(__file__).resolve()
    if len(script_path.parents) >= 5 and script_path.parents[3].name == ".agents":
        return script_path.parents[4]
    return Path.cwd()


def read_yaml_field(yaml_text: str, key: str) -> str:
    match = re.search(rf'^\s*{re.escape(key)}:\s*"?([^"#\n]+?)"?\s*(?:#.*)?$', yaml_text, flags=re.MULTILINE)
    return match.group(1).strip() if match else ""


def replace_yaml_field(yaml_text: str, key: str, new_value: str) -> str:
    pattern = re.compile(rf'^(\s*{re.escape(key)}:\s*)"?[^"#\n]+?"?(\s*(?:#.*)?)$', flags=re.MULTILINE)
    if pattern.search(yaml_text):
        return pattern.sub(rf'\1"{new_value}"\2', yaml_text, count=1)
    return yaml_text


def print_status(repo_root: Path) -> int:
    profile_path = repo_root / "project-profile.yaml"
    profile_text = profile_path.read_text(encoding="utf-8") if profile_path.exists() else ""
    proj_name = read_yaml_field(profile_text, "project_name") or "UNSET"
    asm_name = read_yaml_field(profile_text, "assembly_name") or "GodotFramework"
    godot_ver = read_yaml_field(profile_text, "godot_version") or "4.7.2"
    dotnet_tfm = read_yaml_field(profile_text, "dotnet_target") or "net10.0"
    arch = read_yaml_field(profile_text, "primary_architecture") or "UNSET"

    csprojs = [p.name for p in repo_root.glob("*.csproj")]
    slns = [p.name for p in repo_root.glob("*.sln")]
    checks = [
        ("Engine Profile (`godot_version` / `dotnet_target`)", dotnet_tfm == "net10.0", f"Godot {godot_ver} / {dotnet_tfm}"),
        ("project-profile.yaml (`project_name`)", proj_name != "UNSET", proj_name),
        ("project-profile.yaml (`primary_architecture`)", arch != "UNSET", arch),
        ("Root `Directory.Build.props`", (repo_root / "Directory.Build.props").exists(), "present"),
        ("Godot `project.godot`", (repo_root / "project.godot").exists(), "present" if (repo_root / "project.godot").exists() else "missing (template mode)"),
        ("Root Solution `*.sln`", bool(slns), ", ".join(slns) if slns else f"missing (will generate {asm_name}.sln)"),
        ("Root C# `*.csproj`", bool(csprojs), ", ".join(csprojs) if csprojs else f"missing (will generate {asm_name}.csproj)"),
        ("C++ `Src/Cpp/CMakeLists.txt`", (repo_root / "Src/Cpp/CMakeLists.txt").exists(), "present"),
        ("C++ `Src/Cpp/.gdignore`", (repo_root / "Src/Cpp/.gdignore").exists(), "present"),
        ("Export Plugin `addons/native_export_helper/plugin.cfg`", (repo_root / "addons/native_export_helper/plugin.cfg").exists(), "present" if (repo_root / "addons/native_export_helper/plugin.cfg").exists() else "not installed yet"),
        ("Bootstrap `Src/CSharp/Bootstrap/GameBootstrap.cs`", (repo_root / "Src/CSharp/Bootstrap/GameBootstrap.cs").exists(), "present" if (repo_root / "Src/CSharp/Bootstrap/GameBootstrap.cs").exists() else "not scaffolded yet"),
        ("Git Repository `.git/`", (repo_root / ".git").exists(), "initialized" if (repo_root / ".git").exists() else "not initialized"),
    ]

    print("[PROJECT-BOOTSTRAP] Status Summary:")
    for label, ok, detail in checks:
        mark = "READY" if ok else "PENDING"
        print(f"  [{mark:7}] {label}: {detail}")
    return 0


def bootstrap_project(
    repo_root: Path,
    project_name: str,
    primary_arch: str,
    assembly_name: str,
    godot_version: str,
    init_git: bool,
) -> int:
    tpl_dir = repo_root / ".agents" / "skills" / "godot-framework-router" / "templates"
    profile_path = repo_root / "project-profile.yaml"
    if not profile_path.exists():
        print("[ERROR] Missing `project-profile.yaml` at repository root.", file=sys.stderr)
        return 1

    profile_text = profile_path.read_text(encoding="utf-8")
    effective_godot_ver = godot_version or read_yaml_field(profile_text, "godot_version") or "4.7.2"
    godot_series = ".".join(effective_godot_ver.split(".")[:2])

    existing_csprojs = sorted(repo_root.glob("*.csproj"))
    if existing_csprojs:
        assembly_name = existing_csprojs[0].stem
        print(f"[ADOPT] Detected existing C# project `{existing_csprojs[0].name}`; adopting assembly `{assembly_name}`.")
    else:
        csproj_tpl = (tpl_dir / "GodotFramework.csproj.tpl").read_text(encoding="utf-8")
        csproj_out = (
            csproj_tpl.replace("__GODOT_SDK_VERSION__", effective_godot_ver)
            .replace("__ROOT_NAMESPACE__", "GodotFramework")
        )
        target_csproj = repo_root / f"{assembly_name}.csproj"
        target_csproj.write_text(csproj_out, encoding="utf-8")
        print(f"[CREATE] Generated `{target_csproj.name}` (Godot.NET.Sdk/{effective_godot_ver}, net10.0).")

    existing_slns = sorted(repo_root.glob("*.sln"))
    if not existing_slns:
        sln_tpl = (tpl_dir / "GodotFramework.sln.tpl").read_text(encoding="utf-8")
        deterministic_guid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"godotframework.{assembly_name}")).upper()
        sln_out = (
            sln_tpl.replace("__ASSEMBLY_NAME__", assembly_name)
            .replace("__PROJECT_GUID__", deterministic_guid)
        )
        target_sln = repo_root / f"{assembly_name}.sln"
        target_sln.write_text(sln_out, encoding="utf-8")
        print(f"[CREATE] Generated `{target_sln.name}`.")
    else:
        print(f"[ADOPT] Preserved existing solution `{existing_slns[0].name}`.")

    # Scaffold addons/native_export_helper/
    addon_dir = repo_root / "addons" / "native_export_helper"
    addon_dir.mkdir(parents=True, exist_ok=True)
    plugin_cfg_path = addon_dir / "plugin.cfg"
    if not plugin_cfg_path.exists():
        plugin_cfg_path.write_text((tpl_dir / "native_export_plugin.cfg.tpl").read_text(encoding="utf-8"), encoding="utf-8")
        print("[CREATE] Generated `addons/native_export_helper/plugin.cfg`.")
    export_cs_path = addon_dir / "NativeLibExportPlugin.cs"
    if not export_cs_path.exists():
        export_cs_path.write_text((tpl_dir / "NativeLibExportPlugin.cs.tpl").read_text(encoding="utf-8"), encoding="utf-8")
        print("[CREATE] Generated `addons/native_export_helper/NativeLibExportPlugin.cs`.")

    # Scaffold Composition Root Bootstrap script & boot scene
    boot_cs_path = repo_root / "Src" / "CSharp" / "Bootstrap" / "GameBootstrap.cs"
    boot_cs_path.parent.mkdir(parents=True, exist_ok=True)
    if not boot_cs_path.exists():
        boot_cs_path.write_text((tpl_dir / "GameBootstrapTemplate.cs.tpl").read_text(encoding="utf-8"), encoding="utf-8")
        print("[CREATE] Generated `Src/CSharp/Bootstrap/GameBootstrap.cs`.")

    boot_scene_rel = "res://assets/scenes/boot/app_bootstrap.tscn"
    boot_scene_path = repo_root / "assets" / "scenes" / "boot" / "app_bootstrap.tscn"
    boot_scene_path.parent.mkdir(parents=True, exist_ok=True)
    if not boot_scene_path.exists():
        boot_scene_content = (
            "[gd_scene load_steps=2 format=3]\n\n"
            '[ext_resource type="Script" path="res://Src/CSharp/Bootstrap/GameBootstrap.cs" id="1_boot_script"]\n\n'
            '[node name="AppBootstrap" type="Node"]\n'
            'script = ExtResource("1_boot_script")\n'
        )
        boot_scene_path.write_text(boot_scene_content, encoding="utf-8")
        print("[CREATE] Generated `assets/scenes/boot/app_bootstrap.tscn`.")

    # Generate or adopt project.godot
    godot_proj_path = repo_root / "project.godot"
    if not godot_proj_path.exists():
        godot_tpl = (tpl_dir / "project.godot.tpl").read_text(encoding="utf-8")
        godot_out = (
            godot_tpl.replace("__PROJECT_NAME__", project_name)
            .replace("__ASSEMBLY_NAME__", assembly_name)
            .replace("__MAIN_SCENE__", boot_scene_rel)
            .replace("__GODOT_SERIES__", godot_series)
        )
        godot_proj_path.write_text(godot_out, encoding="utf-8")
        print(f"[CREATE] Generated `project.godot` (features: {godot_series}, C#).")
    else:
        print("[ADOPT] Preserved existing `project.godot`.")

    # Ensure Src/Cpp/CMakeLists.txt & Src/Cpp/.gdignore exist
    cpp_dir = repo_root / "Src" / "Cpp"
    cpp_dir.mkdir(parents=True, exist_ok=True)
    (cpp_dir / ".gdignore").touch(exist_ok=True)
    cmake_path = cpp_dir / "CMakeLists.txt"
    if not cmake_path.exists():
        cmake_path.write_text((tpl_dir / "CMakeLists.txt.tpl").read_text(encoding="utf-8"), encoding="utf-8")
        print("[CREATE] Generated `Src/Cpp/CMakeLists.txt`.")

    # Update project-profile.yaml
    profile_text = replace_yaml_field(profile_text, "project_name", project_name)
    profile_text = replace_yaml_field(profile_text, "assembly_name", assembly_name)
    profile_text = replace_yaml_field(profile_text, "godot_version", effective_godot_ver)
    profile_text = replace_yaml_field(profile_text, "primary_architecture", primary_arch)
    profile_path.write_text(profile_text, encoding="utf-8")
    print(
        f"[UPDATE] Updated `project-profile.yaml` (project_name={project_name}, "
        f"godot_version={effective_godot_ver}, primary_architecture={primary_arch})."
    )

    if init_git and not (repo_root / ".git").exists():
        subprocess.run(["git", "init", "-b", "main"], cwd=repo_root, check=False)
        subprocess.run(["git", "lfs", "install", "--local"], cwd=repo_root, capture_output=True, check=False)
        print("[GIT] Initialized Git repository on branch `main`.")

    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap or inspect Godot C# (.NET 10) + C++20 project initialization.")
    parser.add_argument("--status", action="store_true", help="Print current bootstrap readiness status.")
    parser.add_argument("--name", type=str, default="", help="Project display name (e.g., StarfrontTactics).")
    parser.add_argument(
        "--arch",
        type=str,
        default="",
        help=f"Primary gameplay architecture ({', '.join(SUPPORTED_ARCHITECTURES)} or custom).",
    )
    parser.add_argument(
        "--assembly",
        type=str,
        default="GodotFramework",
        help="Root C# assembly name when generating a new .csproj/.sln (default: GodotFramework).",
    )
    parser.add_argument(
        "--godot-version",
        type=str,
        default="",
        help="Override Godot.NET.Sdk version (defaults to `godot_version` in project-profile.yaml, i.e., 4.7.2).",
    )
    parser.add_argument("--init-git", action="store_true", help="Run `git init -b main` (and `git lfs install` if available).")
    args = parser.parse_args()

    repo_root = resolve_repo_root()
    if args.status or (not args.name and not args.arch):
        return print_status(repo_root)

    if not args.name or not args.arch:
        print("[ERROR] Both `--name <ProjectName>` and `--arch <PrimaryArch>` are required to bootstrap.", file=sys.stderr)
        return 1

    return bootstrap_project(
        repo_root,
        args.name.strip(),
        args.arch.strip(),
        args.assembly.strip(),
        args.godot_version.strip(),
        args.init_git,
    )


if __name__ == "__main__":
    sys.exit(main())
