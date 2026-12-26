#!/usr/bin/env python3
"""Inspect, generate or adopt a Godot C# game. Never retarget an existing project."""

from __future__ import annotations
import argparse
import json
import re
import subprocess
import sys
import unicodedata
import uuid
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path


BOOT_SCENE = "res://assets/scenes/boot/app_bootstrap.tscn"
PLUGIN = "res://addons/native_export_helper/plugin.cfg"
SDK_PROPERTY = "PackageVersion_Godot_NET_Sdk"
MSBUILD_PROPERTIES = ("TargetFramework", "TargetFrameworks", "AssemblyName", "RootNamespace",
                      "UsingGodotNETSdk", SDK_PROPERTY)
# These segments are written verbatim into C# source; contextual keywords are legal.
CSHARP_KEYWORDS = frozenset("""
    abstract as base bool break byte case catch char checked class const continue decimal default delegate
    do double else enum event explicit extern false finally fixed float for foreach goto if implicit in int
    interface internal is lock long namespace new null object operator out override params private protected
    public readonly ref return sbyte sealed short sizeof stackalloc static string struct switch this throw
    true try typeof uint ulong unchecked unsafe ushort using virtual void volatile while
    __arglist __makeref __reftype __refvalue
""".split())
SUPPORTED_ARCHITECTURES = (
    "Modular",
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


def profile_field(key: str) -> re.Pattern[str]:
    # Only the simple scalar fields in the framework profile; keep inline comments intact.
    return re.compile(rf'^([ \t]*{re.escape(key)}:[ \t]*)("(?:\\.|[^"\\\n])*"|[^"#\n]*?)([ \t]*(?:#.*)?)$', re.M)


def read_yaml_field(yaml_text: str, key: str) -> str:
    match = profile_field(key).search(yaml_text)
    value = match.group(2) if match else ""
    return json.loads(value) if value.startswith('"') else value.strip("'")


def replace_yaml_field(yaml_text: str, key: str, new_value: str) -> str:
    value = json.dumps(new_value, ensure_ascii=False)
    text, count = profile_field(key).subn(lambda m: m[1] + value + m[3], yaml_text)
    if count != 1:
        raise ValueError(f"Expected one `{key}` field in project-profile.yaml.")
    return text


def valid_namespace_segment(part: str) -> bool:
    # Allow C# letters and underscore, then digits, connectors and combining marks.
    # Avoid escaped identifiers and invisible formatting characters in generated source.
    letters = ("Lu", "Ll", "Lt", "Lm", "Lo", "Nl")
    return (bool(part) and part not in CSHARP_KEYWORDS
            and (part[0] == "_" or unicodedata.category(part[0]) in letters)
            and all(unicodedata.category(ch) in letters + ("Nd", "Pc", "Mn", "Mc") for ch in part[1:]))


def select_project(root: Path, requested: str) -> Path | None:
    projects = sorted(p for p in root.glob("*.csproj") if p.is_file())
    if requested:
        if root / requested not in projects:
            raise ValueError("--csproj must select an existing root *.csproj.")
        return root / requested
    if len(projects) > 1:
        names = ", ".join(p.name for p in projects)
        raise ValueError(f"Multiple root projects ({names}); select one with --csproj FILE.")
    return projects[0] if projects else None


def report_godot_settings(path: Path) -> str:
    """Read only the relevant ProjectSettings entries, not arbitrary Godot Variants."""
    if not path.is_file():
        print("[PENDING] project.godot missing (template mode).")
        return ""
    section = ""
    settings = {}
    for raw in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if line.startswith("["):
            section = line[1:].partition("]")[0]
        elif line and not line.startswith((";", "#")) and "=" in line:
            key, value = line.split("=", 1)
            settings[f"{section}/{key.strip()}"] = value.strip()

    def string_setting(key: str) -> str:
        match = re.match(r'"([^"\n]*)"', settings.get(key, ""))
        return match[1] if match else ""

    scene = string_setting("application/run/main_scene")
    assembly = string_setting("dotnet/project/assembly_name")
    enabled = settings.get("editor_plugins/enabled", "").partition(";")[0]
    print(f"[project.godot] project/assembly_name={assembly or '(unset)'}; run/main_scene={scene or '(unset)'}")
    if scene != BOOT_SCENE:
        print("[REVIEW] Bootstrap is not the configured path. Check UID targets or wire startup manually.")
    if f'"{PLUGIN}"' in enabled:
        print("[project.godot] native_export_helper enabled in [editor_plugins].")
    else:
        print("[REVIEW] native_export_helper not enabled in [editor_plugins]; enable manually if needed.")
    return assembly


def evaluate(project: Path, configuration: str) -> tuple[dict[str, str], list[str]]:
    result = subprocess.run(
        ["dotnet", "msbuild", str(project), "-nologo", f"-p:Configuration={configuration}",
         "-getProperty:" + ",".join(MSBUILD_PROPERTIES), "-getItem:Compile"],
        cwd=project.parent, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
    )
    if result.returncode:
        raise ValueError(f"MSBuild evaluation failed ({configuration}): {(result.stderr or result.stdout).strip()}")
    try:
        data = json.loads(result.stdout)
        properties = data["Properties"]
        if not all(isinstance(properties[key], str) for key in MSBUILD_PROPERTIES):
            raise ValueError
        items = data["Items"]["Compile"]
        if not isinstance(items, list):
            raise ValueError
        leaks = []
        for item in items:
            identity = item["Identity"]
            if not isinstance(identity, str) or not identity:
                raise ValueError
            # Use physical source paths, not the virtual IDE 'Link' metadata.
            source = (project.parent / identity.replace('\\', '/')).resolve()
            if source.is_relative_to(project.parent):
                parts = source.relative_to(project.parent).parts
                if parts and parts[0].casefold() in {'tests', 'test', 'sandbox'}:
                    leaks.append(identity)
        print(f"[COMPILE {configuration}] items={len(items)} isolated_sources={len(leaks)}")
        return properties, leaks
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError(f"Invalid MSBuild property/item output ({configuration}); need MSBuild 17.8+.") from exc


@dataclass(frozen=True)
class GameProject:
    path: Path
    assembly: str
    root_namespace: str
    sdk: str


def inspect_project(root: Path, profile: str, args: argparse.Namespace) -> GameProject | None:
    """Shared preflight. Return None for untrusted static inspection, never for adoption."""
    target = read_yaml_field(profile, "dotnet_target")
    sdk = read_yaml_field(profile, "godot_version")
    assembly = read_yaml_field(profile, "assembly_name")
    # Older profiles without the key used the framework namespace. Explicitly blank is invalid.
    namespace = read_yaml_field(profile, "root_namespace") if profile_field("root_namespace").search(profile) else "GodotFramework"
    print(f"[PROFILE] godot_version={sdk}; dotnet_target={target}; assembly_name={assembly}; root_namespace={namespace}")
    configured = report_godot_settings(root / "project.godot")
    project = select_project(root, args.csproj)
    if project:
        xml = ET.parse(project).getroot()
        print(f"[DECLARED] {project.name}: Sdk={xml.get('Sdk', '(not on Project)')}")
        for key in ("TargetFramework", "TargetFrameworks", "AssemblyName", "RootNamespace"):
            values = [n.text or "(empty)" for n in xml.findall(f".//{{*}}PropertyGroup/{{*}}{key}")]
            print(f"[DECLARED] {key}={', '.join(values) if values else '(not declared here)'}")
        if not args.trust_msbuild:
            print("[UNVERIFIED] MSBuild effective properties unknown. Only use --trust-msbuild with trusted code.")
            return None

        contaminated = []
        for config in ("Debug", "ExportDebug", "ExportRelease"):
            props, leaks = evaluate(project, config)
            if leaks:
                contaminated.append(f"{config} ({len(leaks)}): {', '.join(leaks[:3])}")
            tfm, tfms = props["TargetFramework"], props["TargetFrameworks"]
            name, ns, version = props["AssemblyName"], props["RootNamespace"], props[SDK_PROPERTY]
            print(f"[MSBUILD {config}] TargetFramework={tfm}; TargetFrameworks={tfms}; "
                  f"AssemblyName={name}; RootNamespace={ns}; Godot.NET.Sdk={version}")
            if props["UsingGodotNETSdk"].lower() != "true" or not version:
                raise ValueError(f"{project.name} does not evaluate as a versioned Godot.NET.Sdk project.")
            if tfm != "net10.0" or tfms:
                raise ValueError(f"{config}: require single TargetFramework=net10.0; no automatic retargeting.")
            if config == "Debug":
                if (assembly, namespace, sdk) != (name, ns, version):
                    print("[REVIEW] Profile differs; adoption will record evaluated AssemblyName, RootNamespace and Godot.NET.Sdk.")
                assembly, namespace, sdk = name, ns, version
            elif (assembly, namespace, sdk) != (name, ns, version):
                raise ValueError(f"{config}: AssemblyName, RootNamespace or Godot.NET.Sdk differs from Debug.")
        if contaminated:
            raise ValueError("Game Compile includes isolated sources: " + "; ".join(contaminated) +
                             ". Review DefaultItemExcludes and explicit Compile includes; do not delete tests.")
        if args.godot_version and sdk != args.godot_version:
            raise ValueError(f"--godot-version conflicts with evaluated Godot.NET.Sdk/{sdk}.")
        if args.assembly and assembly != args.assembly:
            raise ValueError(f"--assembly conflicts with evaluated AssemblyName={assembly}.")
        if args.root_namespace is not None and namespace != args.root_namespace:
            raise ValueError(f"--root-namespace conflicts with evaluated RootNamespace={namespace}.")
    else:
        print("[PENDING] No root *.csproj; no evaluated properties.")
        sdk = args.godot_version or sdk
        assembly = args.assembly or configured or assembly
        if args.root_namespace is not None:
            namespace = args.root_namespace
    if target != "net10.0":
        raise ValueError("The framework requires dotnet_target=net10.0; review project-profile.yaml.")
    if configured and configured != assembly:
        raise ValueError(f"project.godot assembly_name={configured} conflicts with AssemblyName={assembly}.")
    if not assembly or assembly in (".", "..") or re.search(r'[\\/:*?"<>|\x00-\x1f]', assembly):
        raise ValueError("Unsafe or missing assembly name.")
    if not all(valid_namespace_segment(part) for part in namespace.split(".")):
        raise ValueError("Expected RootNamespace with unescaped, dot-separated C# identifiers (e.g. Studio.Game).")
    if not re.fullmatch(r"4\.\d+\.\d+(?:-[\w.-]+)?", sdk):
        raise ValueError("Expected a Godot.NET.Sdk 4.x.y version.")
    return GameProject(project or root / f"{assembly}.csproj", assembly, namespace, sdk)


def print_status(root: Path, profile: str) -> None:
    legacy = root / 'Test'
    if legacy.is_dir():
        sources = [p for p in legacy.rglob('*') if p.suffix in ('.cs', '.cpp', '.gd', '.tscn')
                   and not {'bin', 'obj', 'build', '.godot'}.intersection(p.relative_to(legacy).parts)]
        if sources:
            print(f'[REVIEW] {len(sources)} legacy source/scene files under Test/; '
                  'review and port regressions to Tests/ manually. No files moved.')
    for key in ("project_name", "primary_architecture"):
        print(f"[PROFILE] {key}={read_yaml_field(profile, key) or 'UNSET'}")
    for item in ("Directory.Build.props", "Src/Cpp/CMakeLists.txt", "Src/Cpp/.gdignore", ".git",
                 PLUGIN.removeprefix("res://"), "addons/native_export_helper/NativeLibExportPlugin.cs",
                 "Src/CSharp/Bootstrap/GameBootstrap.cs", BOOT_SCENE.removeprefix("res://")):
        print(f"[{'PRESENT' if (root / item).exists() else 'PENDING'}] {item}")
    print("[SOLUTION]", ", ".join(p.name for p in solutions(root)) or "(none)")


def solutions(root: Path) -> list[Path]:
    return sorted([*root.glob("*.sln"), *root.glob("*.slnx")])


def bootstrap_project(root: Path, profile: str, game: GameProject, args: argparse.Namespace) -> None:
    arch = args.arch or read_yaml_field(profile, "primary_architecture")
    if not arch or arch == "UNSET":
        arch = "Modular"
    updated = profile
    if not profile_field("root_namespace").search(profile):
        # Add the missing key at the same indentation as the existing project identity.
        updated = re.sub(r"^([ \t]*)assembly_name:.*$", r'\g<0>\n\1root_namespace: ""', profile, flags=re.M)
    for key, value in (("project_name", args.name), ("primary_architecture", arch),
                       ("assembly_name", game.assembly), ("root_namespace", game.root_namespace),
                       ("godot_version", game.sdk)):
        updated = replace_yaml_field(updated, key, value)

    # Render missing outputs before writing. Existing project files are never opened for writing.
    templates = root / ".agents/skills/godot-framework-router/templates"
    outputs = {}

    def render(relative: str, template: str, **values: str) -> None:
        path = root / relative
        if path.is_file():
            print(f"[KEEP] {relative}")
            return
        text = (templates / template).read_text(encoding="utf-8")
        outputs[path] = re.sub(r"__([A-Z_]+)__", lambda m: values[m[1]], text) if values else text

    render(game.path.name, "GodotFramework.csproj.tpl", GODOT_SDK_VERSION=game.sdk, ROOT_NAMESPACE=game.root_namespace)
    if not solutions(root):
        # A project file can have a different name from its output assembly.
        guid = uuid.uuid5(uuid.NAMESPACE_DNS, f"godotframework.{game.path.stem}")
        render(f"{game.path.stem}.sln", "GodotFramework.sln.tpl",
               ASSEMBLY_NAME=game.path.stem, PROJECT_GUID=str(guid).upper())
    render("project.godot", "project.godot.tpl", PROJECT_NAME=json.dumps(args.name, ensure_ascii=False)[1:-1],
           ASSEMBLY_NAME=game.assembly, MAIN_SCENE=BOOT_SCENE, GODOT_SERIES=".".join(game.sdk.split(".")[:2]))
    render(PLUGIN.removeprefix("res://"), "native_export_plugin.cfg.tpl")
    render("addons/native_export_helper/NativeLibExportPlugin.cs", "NativeLibExportPlugin.cs.tpl")
    render("Src/CSharp/Bootstrap/GameBootstrap.cs", "GameBootstrapTemplate.cs.tpl", ROOT_NAMESPACE=game.root_namespace)
    render("Src/Cpp/CMakeLists.txt", "CMakeLists.txt.tpl")
    if not (root / "Src/Cpp/.gdignore").is_file():
        outputs[root / "Src/Cpp/.gdignore"] = ""
    scene = root / BOOT_SCENE.removeprefix("res://")
    if not scene.is_file():
        outputs[scene] = (
            "[gd_scene load_steps=2 format=3]\n\n"
            '[ext_resource type="Script" path="res://Src/CSharp/Bootstrap/GameBootstrap.cs" id="1_boot_script"]\n\n'
            '[node name="AppBootstrap" type="Node"]\n'
            'script = ExtResource("1_boot_script")\n'
        )

    for path in outputs:
        if path.exists() or not path.resolve().is_relative_to(root):
            raise ValueError(f"Unsafe destination: {path}")
    for path, text in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("x", encoding="utf-8") as stream:
            stream.write(text)
        print(f"[CREATE] {path.relative_to(root)}")
    if updated != profile:
        (root / "project-profile.yaml").write_text(updated, encoding="utf-8")
        print(f"[UPDATE] project-profile.yaml: {args.name}, {arch}, {game.assembly}, "
              f"RootNamespace={game.root_namespace}, Godot.NET.Sdk/{game.sdk}")

    if args.init_git and not (root / ".git").exists():
        subprocess.run(["git", "init", "-b", "main"], cwd=root, check=True)
        subprocess.run(["git", "lfs", "install", "--local"], cwd=root, capture_output=True, check=False)


def main() -> int:
    parser = argparse.ArgumentParser(description="Bootstrap or inspect Godot C# (.NET 10) + C++20 project initialization.")
    parser.add_argument("--status", action="store_true", help="Print current bootstrap readiness status.")
    parser.add_argument("--csproj", default="", help="Select one existing root game project (e.g. MyGame.csproj).")
    parser.add_argument("--trust-msbuild", action="store_true",
                        help="Allow evaluating trusted projects and imports; required to adopt an existing .csproj.")
    parser.add_argument("--name", type=str, default="", help="Project display name (e.g., StarfrontTactics).")
    parser.add_argument(
        "--arch",
        type=str,
        default="",
        help=f"Gameplay architecture ({', '.join(SUPPORTED_ARCHITECTURES)} or custom; profile or Modular by default).",
    )
    parser.add_argument(
        "--assembly",
        type=str,
        default="",
        help="New assembly name, or expected effective AssemblyName when adopting.",
    )
    parser.add_argument("--root-namespace",
                        help="New C# namespace (e.g. Studio.Game), or expected effective RootNamespace when adopting.")
    parser.add_argument(
        "--godot-version",
        type=str,
        default="",
        help="New Godot.NET.Sdk version, or expected SDK when adopting.",
    )
    parser.add_argument("--init-git", action="store_true", help="Run `git init -b main` (and `git lfs install` if available).")
    args = parser.parse_args()

    root = resolve_repo_root()
    status = args.status or not (args.name or args.arch or args.init_git)
    args.name, args.arch = args.name.strip(), args.arch.strip()
    if not status and not args.name:
        parser.error("--name is required to bootstrap.")
    try:
        profile_path = root / "project-profile.yaml"
        if not status and profile_path.is_symlink():
            raise ValueError("Refusing to update a symlinked project-profile.yaml.")
        profile = profile_path.read_text(encoding="utf-8")
        if status:
            print_status(root, profile)
        game = inspect_project(root, profile, args)
        if not status:
            if not game:
                raise ValueError("Adopting an existing project requires --trust-msbuild.")
            bootstrap_project(root, profile, game, args)
    except (OSError, ValueError, ET.ParseError, subprocess.SubprocessError) as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
