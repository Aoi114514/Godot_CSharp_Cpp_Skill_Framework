#!/usr/bin/env python3
"""
Automated Architecture, Dependency, Interop, Registry & Naming Guardrail Verifier (v2.1)
for Godot 4.7+ (C# .NET 10 LTS + C++20 P/Invoke) Skill Framework (`Src/` Layout).

Checks enforced:
1.  [GIT-01..06]     Ignore Test/ and Sandbox/ locally; keep Tests/ versionable but hidden from Godot.
2.  [PROFILE-01..03] Check target framework, business architecture and optional source layout.
3.  [ARCH-00..03]    Check legacy module contract names/declarations and internal namespace imports.
4.  [LAYER-01..04]   Check known layer paths, imports and Node inheritance for both source layouts.
5.  [PINVOKE-01..02] Reject `[DllImport]`; restrict `[LibraryImport]` to `Logic/` or `Adapters/Native/`.
6.  [PREFAB-01..02]  Zero runtime `new Node*()` / `new Control()` / `new CSG*3D()` and zero fragile `GetNode("../...")` relative paths in `Src/CSharp/`.
7.  [PERF-01]        Zero `System.Linq` imports in `Logic/` or `Presentation/` gameplay paths (unless explicitly opted out with `GUARDRAIL_ALLOW_LINQ`).
8.  Local naming is left to language tooling; source checks are lexical, not a semantic analyzer.
9.  [CPP-01..03]     `Src/Cpp/.gdignore` present, single `*_api.h` per C++ module, and zero `godot_cpp/` dependencies.
10. [ASSET-01..05]   Asset names, forbidden CSG nodes, SVG checks, local resource paths and taxonomy.
11. [REG-01..02]     Bidirectional sync between disk (`Src/`, `assets/`) and `utility-registry.md`, `module-interface-catalog.md`, & `asset-manifest.md`.
"""

from __future__ import annotations
import re
import subprocess
import sys
from pathlib import Path

FORBIDDEN_GODOT_NODE_CTORS = (
    "Node", "Node2D", "Node3D", "Control", "CanvasItem", "Window", "SubViewport",
    "Sprite2D", "Sprite3D", "AnimatedSprite2D", "AnimatedSprite3D",
    "MeshInstance2D", "MeshInstance3D", "MultiMeshInstance2D", "MultiMeshInstance3D",
    "CSGShape3D", "CSGBox3D", "CSGSphere3D", "CSGCylinder3D", "CSGTorus3D", "CSGPolygon3D", "CSGMesh3D", "CSGCombiner3D",
    "CharacterBody2D", "CharacterBody3D", "RigidBody2D", "RigidBody3D",
    "StaticBody2D", "StaticBody3D", "Area2D", "Area3D",
    "CollisionShape2D", "CollisionShape3D", "CollisionPolygon2D", "CollisionPolygon3D",
    "Label", "RichTextLabel", "Button", "TextureButton", "Panel", "PanelContainer",
    "VBoxContainer", "HBoxContainer", "GridContainer", "MarginContainer", "TextureRect",
    "AudioStreamPlayer", "AudioStreamPlayer2D", "AudioStreamPlayer3D",
    "GPUParticles2D", "GPUParticles3D", "CPUParticles2D", "CPUParticles3D",
    "Camera2D", "Camera3D", "DirectionalLight3D", "OmniLight3D", "SpotLight3D", "AreaLight3D",
    "RayCast2D", "RayCast3D", "Timer", "AnimationPlayer", "AnimationTree",
)

NODE_CTOR_PATTERN = re.compile(
    r"\bnew\s+(?:Godot\.)?(" + "|".join(FORBIDDEN_GODOT_NODE_CTORS) + r")\s*(?:\(|\{)"
)

NODE_INHERIT_PATTERN = re.compile(
    r":\s*(?:Godot\.)?(?:Node|Node2D|Node3D|Control|CanvasItem|Window|Viewport|SubViewport|"
    r"CharacterBody2D|CharacterBody3D|RigidBody2D|RigidBody3D|StaticBody2D|StaticBody3D|Area2D|Area3D)\b"
)

FRAGILE_GETNODE_PATTERN = re.compile(
    r'\bGetNode(?:OrNull)?\s*(?:<[^>]+>)?\s*\(\s*"\.\.'
)

LEGACY_LAYERS = ("Presentation", "Logic", "Data")
CS_LAYERS = {*LEGACY_LAYERS, "Bootstrap", "Utils", "Foundation", "Runtime", "Simulation",
             "Gameplay", "Adapters", "Infrastructure"}
OUTER = {"Bootstrap", "Presentation", "Adapters"}
CORE_LAYERS = {"Logic", "Data", "Foundation", "Runtime", "Simulation", "Gameplay"}
FORBIDDEN_IMPORTS = {
    "Foundation": CS_LAYERS - {"Foundation"},
    "Utils": CS_LAYERS - {"Utils", "Foundation"},
    "Data": CS_LAYERS - {"Data", "Utils", "Foundation"},
    "Runtime": CS_LAYERS - {"Runtime", "Utils", "Foundation"},
    "Logic": OUTER,
    "Simulation": OUTER | {"Gameplay", "Infrastructure"},
    "Gameplay": OUTER | {"Infrastructure"},
    "Presentation": {"Bootstrap"},
    "Adapters": {"Bootstrap"},
    "Infrastructure": {"Bootstrap"},
}

SOURCE_TOKENS = re.compile(
    r"(?P<comment>/\*.*?\*/|//[^\n]*)"
    r"|'(?:\\.|[^'\\\n])'"
    r'|(?P<literal>""".*?"""|@"(?:""|[^"])*"|"(?:\\.|[^"\\\n])*")',
    flags=re.DOTALL,
)
ISOLATED_RESOURCE = re.compile(r'res://(?:\./)*(?:Test|Tests|Sandbox)(?=/|"|$)', re.IGNORECASE)
LITERAL_PREFIX = re.compile(r"\.\.|godot_cpp/|" + ISOLATED_RESOURCE.pattern, re.IGNORECASE)
NODE_CTOR_ALLOW = re.compile(r"//\s*GUARDRAIL_ALLOW_NODE_CTOR:\s*\S")

SNAKE_CASE_NAME = re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)*")
USING_NS_PATTERN = re.compile(r"\busing\s+(?P<kind>static\s+|\w+\s*=\s*)?(?:global::)?(?P<ns>\w+(?:\.\w+)*)\s*;")
INTEROP_PATTERN = re.compile(r"(?:\[|,)\s*(?:global::)?(?:System\.Runtime\.InteropServices\.)?(DllImport|LibraryImport)(?:Attribute)?\b")
REGISTRY_SRC_PATH = re.compile(r"`(?:res://)?((?:Src|assets)/[^`|]+)`")


def source_lines(path: Path, rel_path: Path):
    """Keep only literal prefixes needed by the rules, never code examples inside strings."""
    text = path.read_text(encoding="utf-8-sig", errors="ignore")
    comments = {}
    line = 1
    offset = 0

    def mask(match: re.Match[str]) -> str:
        nonlocal line, offset
        line += text.count("\n", offset, match.start())
        offset = match.start()
        token = match.group()
        prefix = " "
        if token.startswith("//"):
            comments[line] = token
        elif match.lastgroup == "literal":
            keep = LITERAL_PREFIX.match(token.lstrip('@"'))
            prefix = f'"{keep.group()}"' if keep else '""'
        return prefix + "\n" * token.count("\n")

    length = len(text.splitlines())
    if length > 450:
        print(f"WARNING [SIZE-01] `{rel_path}` has {length} lines (>450); consider splitting it.")
    lines = SOURCE_TOKENS.sub(mask, text).splitlines()
    for number, code in enumerate(lines, 1):
        yield number, code, comments.get(number, "")


def check_gitignore_and_test_tracking(repo_root: Path, errors: list[str]) -> None:
    gitignore_path = repo_root / ".gitignore"
    if not gitignore_path.exists():
        errors.append("[GIT-01] Missing `.gitignore` at repository root.")
        return

    rules = {line.strip().lstrip("/") for line in gitignore_path.read_text(encoding="utf-8-sig").splitlines()}
    for name in ("Test", "Sandbox"):
        if f"{name}/" not in rules:
            errors.append(f"[GIT-02] `.gitignore` MUST ignore `/{name}/` (local sandbox).")
    if rules.intersection({"Tests", "Tests/", "Tests/*", "Tests/**"}):
        errors.append("[GIT-06] `Tests/` must remain versionable; do not ignore it.")
    if (repo_root / "Tests").is_dir() and not (repo_root / "Tests/.gdignore").is_file():
        errors.append("[GIT-06] Missing permanent `Tests/.gdignore` for the tracked test suite.")
    if ".godot/" not in rules:
        errors.append("[GIT-03] `.gitignore` MUST ignore `.godot/` cache folder.")
    if "export_credentials.cfg" not in rules:
        errors.append("[GIT-05] `.gitignore` MUST ignore `export_credentials.cfg` to protect signing secrets.")

    if (repo_root / ".git").exists():
        try:
            proc = subprocess.run(
                ["git", "ls-files", "--", "Test/", "Sandbox/"],
                cwd=repo_root,
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode:
                errors.append(f"[GIT-04] Cannot verify sandbox tracking: {proc.stderr.strip()}")
                return
            tracked = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
            if tracked:
                errors.append(
                    f"[GIT-04] Local sandbox files are tracked by Git ({len(tracked)} found, e.g. `{tracked[0]}`). Move shared tests to `Tests/`."
                )
        except FileNotFoundError:
            print("WARNING [GIT-04] Git unavailable; skipped sandbox tracking check.")


def profile_value(text: str, key: str, default: str = "") -> str:
    """Read one of the profile's simple, unique scalar keys, without a YAML dependency."""
    match = re.search(rf"^[ \t]*{key}:[ \t]*([^#\r\n]*)", text, re.MULTILINE)
    return match.group(1).strip().strip("\"'") if match else default


def registry_rows(repo_root: Path, name: str):
    path = repo_root / ".agents/skills/godot-framework-router/references" / name
    if path.is_file():
        for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            if line.lstrip().startswith("|") and "*(Template)*" not in line and "*(Example)*" not in line:
                yield number, line


def catalog_entries(repo_root: Path, errors: list[str]) -> set[str]:
    """Only the contract column of an active, same-module row can authorize an alias."""
    entries = set()
    for number, line in registry_rows(repo_root, "module-interface-catalog.md"):
        cells = line.strip().strip("|").split("|")
        if len(cells) < 4:
            continue
        module = cells[1].strip().strip("`")
        for match in REGISTRY_SRC_PATH.finditer(cells[3]):
            rel = match.group(1)
            parts = rel.split("/")
            if parts[:2] == ["Src", "CSharp"] and len(parts) >= 5:
                owner = parts[3]
            elif parts[:2] == ["Src", "Cpp"] and len(parts) >= 4:
                owner = parts[2]
            else:
                continue
            if owner != module:
                errors.append(f"[REG-01] `module-interface-catalog.md:{number}` module `{module}` does not own `{rel}`.")
            else:
                entries.add(rel)
    return entries


def declares_interface(path: Path) -> bool:
    text = SOURCE_TOKENS.sub(" ", path.read_text(encoding="utf-8-sig", errors="ignore"))
    return bool(re.search(rf"\binterface\s+{re.escape(path.stem)}\b", text))


def cpp_api_name(module: str) -> str:
    # Keep acronym runs together: GPUPhysics -> gpu_physics, SpatialSim -> spatial_sim.
    words = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1_\2", module)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", words).lower() + "_api.h"


def check_profile_and_modules(repo_root: Path, errors: list[str]) -> tuple[set[str], set[str]]:
    discovered_module_ifaces: set[str] = set()
    discovered_utils: set[str] = set()
    has_business_modules = False

    profile_path = repo_root / "project-profile.yaml"
    profile_text = ""
    if not profile_path.is_file():
        errors.append("[PROFILE-01] Missing `project-profile.yaml` at repository root.")
    else:
        profile_text = profile_path.read_text(encoding="utf-8-sig", errors="ignore")
        tfm_val = profile_value(profile_text, "dotnet_target")
        if tfm_val != "net10.0":
            errors.append(
                f"[PROFILE-02] `project-profile.yaml` `dotnet_target` should target latest Godot-supported `.NET 10` (`net10.0`), found `{tfm_val}`."
            )

    registered = catalog_entries(repo_root, errors)
    layout = profile_value(profile_text, "source_layout", "layered")
    if layout not in ("layered", "systems"):
        errors.append(f"[PROFILE-03] `source_layout` must be `layered` or `systems`, found `{layout}`.")
    systems = layout == "systems"
    cs_root = repo_root / "Src" / "CSharp"
    if cs_root.exists():
        has_business_modules = any(any((cs_root / layer).rglob("*.cs")) for layer in ("Simulation", "Gameplay"))
        for layer_name in LEGACY_LAYERS:
            layer_dir = cs_root / layer_name
            if not layer_dir.exists():
                continue
            if systems and layer_name == "Presentation":
                has_business_modules |= any(layer_dir.rglob("*.cs"))
                continue
            for loose in sorted(layer_dir.glob("*.cs")):
                errors.append(f"[ARCH-01] `{loose.relative_to(repo_root)}` must be inside a module directory.")
            for mod_dir in sorted(p for p in layer_dir.iterdir() if p.is_dir()):
                if not any(mod_dir.rglob("*.cs")):
                    continue
                expected = [f"I{mod_dir.name}Module.cs"]
                if layer_name == "Data":
                    expected.insert(0, f"I{mod_dir.name}DataModule.cs")
                top_ifaces = []
                for path in sorted(mod_dir.glob("*.cs")):
                    rel = path.relative_to(repo_root).as_posix()
                    if path.name in expected or rel in registered:
                        if not declares_interface(path):
                            errors.append(f"[ARCH-01] `{rel}` must declare `interface {path.stem}`.")
                        top_ifaces.append(rel)
                    elif re.fullmatch(r"I[A-Z]\w*Module\.cs", path.name) and declares_interface(path):
                        errors.append(f"[ARCH-02] `{rel}` is not the expected `{expected[0]}` or a registered alias.")
                if layer_name == "Presentation" and mod_dir.name == "Components" and not top_ifaces:
                    continue
                has_business_modules = True
                if len(top_ifaces) == 0:
                    errors.append(
                        f"[ARCH-01] Module `{mod_dir.relative_to(repo_root)}` needs `{'` or `'.join(expected)}` or a registered alias."
                    )
                elif len(top_ifaces) > 1:
                    errors.append(
                        f"[ARCH-02] Module `{mod_dir.relative_to(repo_root)}` has multiple public entries ({top_ifaces}); consolidate into one."
                    )
                else:
                    discovered_module_ifaces.add(top_ifaces[0])

        cs_utils_dir = cs_root / "Utils"
        if cs_utils_dir.exists():
            discovered_utils.update(p.relative_to(repo_root).as_posix() for p in cs_utils_dir.rglob("*.cs") if p.is_file())

    cpp_root = repo_root / "Src" / "Cpp"
    if cpp_root.exists():
        if not (cpp_root / ".gdignore").exists():
            errors.append("[CPP-03] Missing `Src/Cpp/.gdignore`. Godot MUST ignore C++ sources and CMake build trees.")

        cpp_excluded = {"build", "out", "Utils", "ThirdParty", "Foundation"}
        for mod_dir in sorted(
            p for p in cpp_root.iterdir()
            if p.is_dir() and p.name not in cpp_excluded and not p.name.startswith("cmake-build")
        ):
            src_files = list(mod_dir.rglob("*.cpp")) + list(mod_dir.rglob("*.h")) + list(mod_dir.rglob("*.hpp"))
            if not src_files:
                continue
            has_business_modules = True
            expected_api = cpp_api_name(mod_dir.name)
            api_headers = [p.relative_to(repo_root).as_posix() for base in (mod_dir, mod_dir / "include")
                           for p in base.glob("*.h") if p.is_file() and p.name.endswith("_api.h")]
            if len(api_headers) != 1 or (Path(api_headers[0]).name != expected_api and api_headers[0] not in registered):
                errors.append(
                    f"[CPP-01] `{mod_dir.relative_to(repo_root)}` needs exactly one `{expected_api}` or registered `*_api.h` alias at its root or in `include/` (found {api_headers})."
                )
            else:
                discovered_module_ifaces.add(api_headers[0])

        cpp_utils_dir = cpp_root / "Utils"
        if cpp_utils_dir.exists():
            for hdr in sorted(list(cpp_utils_dir.rglob("*.h")) + list(cpp_utils_dir.rglob("*.hpp"))):
                discovered_utils.add(hdr.relative_to(repo_root).as_posix())

    if has_business_modules and profile_text:
        arch_val = profile_value(profile_text, "primary_architecture", "UNSET")
        if not arch_val or arch_val.upper() == "UNSET":
            errors.append(
                '[PROFILE-01] Business modules exist under `Src/`, but `project-profile.yaml` still has `primary_architecture: "UNSET"`.'
            )

    return discovered_module_ifaces, discovered_utils


def project_import(namespace: str, root: str) -> list[str]:
    # Framework utilities retain their own namespace when adopted by another project.
    for prefix in (root, "GodotFramework"):
        if prefix and namespace.startswith(prefix + "."):
            return namespace[len(prefix) + 1:].split(".")
    # Older profiles may have no namespace. Never mistake e.g. System.Data for project Data.
    parts = namespace.split(".")
    if not root and parts[0] not in ("System", "Microsoft", "Godot"):
        for i in range(1, len(parts)):
            if parts[i] in CS_LAYERS:
                return parts[i:]
    return []


def check_csharp_code(repo_root: Path, errors: list[str]) -> None:
    cs_root = repo_root / "Src" / "CSharp"
    if not cs_root.exists():
        return

    profile = repo_root / "project-profile.yaml"
    text = profile.read_text(encoding="utf-8-sig", errors="ignore") if profile.is_file() else ""
    root = profile_value(text, "root_namespace")
    systems = profile_value(text, "source_layout") == "systems"
    for cs_file in sorted(cs_root.rglob("*.cs")):
        rel_path = cs_file.relative_to(repo_root)
        dirs = rel_path.parts[2:-1]
        cur_layer = dirs[0] if dirs else ""
        cur_module = dirs[1] if len(dirs) > 1 else ""
        if cur_layer not in CS_LAYERS:
            errors.append(f"[LAYER-04] `{rel_path}` must be under a known C# layer: {', '.join(sorted(CS_LAYERS))}.")

        for line_no, clean_line, comment in source_lines(cs_file, rel_path):
            ctors = list(NODE_CTOR_PATTERN.finditer(clean_line))
            if len(ctors) == 1 and NODE_CTOR_ALLOW.match(comment):
                ctors.clear()
            for ctor_match in ctors:
                node_type = ctor_match.group(1)
                errors.append(
                    f"[PREFAB-01] `{rel_path}:{line_no}` instantiates `new {node_type}(...)` in code. Author a `.tscn` prefab instead!"
                )

            if FRAGILE_GETNODE_PATTERN.search(clean_line):
                errors.append(
                    f"[PREFAB-02] `{rel_path}:{line_no}` uses fragile relative `GetNode(\"../...\")` path. Bind dependencies via `[Export]` instead!"
                )

            if ISOLATED_RESOURCE.search(clean_line):
                errors.append(f"[LAYER-03] `{rel_path}:{line_no}` references a test or sandbox resource.")

            for attr in INTEROP_PATTERN.finditer(clean_line):
                if attr.group(1) == "DllImport":
                    errors.append(
                        f"[PINVOKE-01] `{rel_path}:{line_no}` uses legacy `[DllImport]`. Use .NET 10 source-generated `[LibraryImport]` instead."
                    )
                elif cur_layer != "Logic" and dirs[:2] != ("Adapters", "Native"):
                    errors.append(
                        f"[PINVOKE-02] `{rel_path}:{line_no}` declares `[LibraryImport]` outside `Logic/` or `Adapters/Native/`."
                    )

            for using_match in USING_NS_PATTERN.finditer(clean_line):
                imported_ns = using_match.group("ns")
                if imported_ns == "System.Linq" and cur_layer in ("Presentation", "Logic") and "GUARDRAIL_ALLOW_LINQ" not in comment:
                    errors.append(
                        f"[PERF-01] `{rel_path}:{line_no}` imports `System.Linq` inside `{cur_layer}` layer. Avoid LINQ allocations in gameplay code."
                    )

                if {"Test", "Tests", "Sandbox"}.intersection(imported_ns.split(".")):
                    errors.append(
                        f"[LAYER-03] `{rel_path}:{line_no}` in production `Src/` imports test namespace `{imported_ns}`."
                    )
                target = project_import(imported_ns, root)
                if cur_layer == "Foundation" and imported_ns.split(".", 1)[0] == "Godot":
                    errors.append(f"[LAYER-02] `{rel_path}:{line_no}` imports `{imported_ns}`; keep `Foundation` engine-independent.")
                if not target:
                    continue
                target_layer = target[0]
                engine_utility = (target_layer == "Utils" and len(target) > 1 and target[1] in ("PrefabPool", "GodotCache"))
                if target_layer in FORBIDDEN_IMPORTS.get(cur_layer, ()) or (cur_layer in CORE_LAYERS and engine_utility):
                    errors.append(
                        f"[LAYER-02] `{rel_path}:{line_no}` in `{cur_layer}` imports disallowed namespace `{imported_ns}`."
                    )

                # A type alias/static import may have one extra segment naming the public type.
                is_type = using_match.group("kind") and len(target) == 3 and target[-1] != "Internal"
                if (target_layer in LEGACY_LAYERS and not (systems and target_layer == "Presentation")
                        and len(target) >= 3 and not is_type and cur_layer != "Bootstrap"
                        and (target_layer, target[1]) != (cur_layer, cur_module)):
                    errors.append(
                        f"[ARCH-03] `{rel_path}:{line_no}` imports internal namespace `{imported_ns}` of another module. Use the public contracts of `{target_layer}.{target[1]}`."
                    )

            if cur_layer in CORE_LAYERS and NODE_INHERIT_PATTERN.search(clean_line):
                errors.append(
                    f"[LAYER-01] `{rel_path}:{line_no}` in `{cur_layer}` inherits from a Godot SceneTree `Node`. Use a presentation or engine adapter."
                )


def check_cpp_code(repo_root: Path, errors: list[str]) -> None:
    cpp_root = repo_root / "Src" / "Cpp"
    if not cpp_root.exists():
        return

    cpp_files = sorted(
        p for p in (list(cpp_root.rglob("*.cpp")) + list(cpp_root.rglob("*.h")) + list(cpp_root.rglob("*.hpp")))
        if "ThirdParty" not in p.parts and "build" not in p.parts and not any(part.startswith("cmake-build") for part in p.parts)
    )
    for cpp_file in cpp_files:
        rel_path = cpp_file.relative_to(repo_root)

        for line_no, clean_line, _ in source_lines(cpp_file, rel_path):
            if re.match(r'^\s*#\s*include\s*[<"]godot_cpp/', clean_line):
                errors.append(
                    f'[CPP-02] `{rel_path}:{line_no}` includes `godot_cpp/`. Scheme 2 requires pure standard C++ via `extern "C"` P/Invoke.'
                )


BOOT_SCENE = "assets/scenes/boot/app_bootstrap.tscn"
ASSET_TYPES = {"scenes", "configs", "materials", "fonts", "models", "textures", "svg", "shaders",
               "audio", "native", "animations"}
PACKAGE_TYPES = {"third_party", "external"}
NATIVE_LIBRARY = re.compile(r".+\.(?:dll|dylib|so(?:\.\d+)*)", re.IGNORECASE)
GODOT_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|[;#][^\n]*')
EXT_PATH = re.compile(r'^\s*\[ext_resource\b[^\]]*?\bpath\s*=\s*"res://([^"]*)"', re.MULTILINE)


def check_resource(repo_root: Path, path: Path, errors: list[str]) -> None:
    rel = path.relative_to(repo_root)
    text = path.read_text(encoding="utf-8-sig", errors="ignore")
    text = GODOT_TOKEN.sub(lambda m: m.group() if m.group().startswith('"') else "", text)
    if path.suffix.lower() == ".tscn" and re.search(r'^\s*\[node\b[^\]]*?\btype\s*=\s*"CSG\w*3D"', text, re.MULTILINE):
        errors.append(f"[ASSET-02] `{rel}` contains forbidden `CSG*3D` nodes. Export complex meshes as `.glb`!")
    if ISOLATED_RESOURCE.search(text):
        errors.append(f"[LAYER-03] `{rel}` references a Test/, Tests/ or Sandbox/ resource.")
    for match in EXT_PATH.finditer(text):
        target = match.group(1)
        if (any(part in ("", ".", "..") for part in target.split("/"))
                or "\\" in target or ":" in target or not (repo_root / target).is_file()
                or not (repo_root / target).resolve().is_relative_to(repo_root.resolve())):
            line = text.count("\n", 0, match.start(1)) + 1
            errors.append(f"[ASSET-04] `{rel}:{line}` invalid or missing external resource `res://{target}`.")


def check_assets_taxonomy_and_formats(repo_root: Path, errors: list[str]) -> set[str]:
    required = set()
    assets_root = repo_root / "assets"

    for path in sorted(assets_root.rglob("*")):
        if path.name in (".gdkeep", ".gitkeep", ".gdignore") or path.name.endswith((".uid", ".import")):
            continue
        rel = path.relative_to(repo_root)
        category = rel.parts[1]
        file = path.is_file()
        package = category in PACKAGE_TYPES
        if len(rel.parts) == 2 and category not in ASSET_TYPES and not package:
            errors.append(f"[ASSET-05] `{rel}` is not a known asset category; use `assets/<type>/<purpose>/<file>`.")
        elif file and len(rel.parts) < 4:
            errors.append(f"[ASSET-05] `{rel}` needs a purpose directory under `assets/<type>/`.")
        library = category == "native" and file and NATIVE_LIBRARY.fullmatch(path.name)
        name = path.stem if file else path.name
        if not package and not library and (not SNAKE_CASE_NAME.fullmatch(name) or
                                            (file and path.suffix and not re.fullmatch(r"\.[a-z0-9]+", path.suffix))):
            errors.append(
                f"[ASSET-01] `{rel}` violates lowercase `snake_case` asset naming (`{path.name}`)."
            )

        if not file:
            continue
        suffix = path.suffix.lower()
        if suffix in (".tscn", ".glb", ".svg") or category in ("configs", "textures"):
            if rel.as_posix() != BOOT_SCENE:
                required.add(rel.as_posix())
        if suffix in (".tscn", ".tres"):
            check_resource(repo_root, path, errors)
        elif suffix == ".svg":
            svg_text = re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8", errors="ignore"), flags=re.DOTALL)
            if "viewBox=" not in svg_text or "xmlns=" not in svg_text:
                errors.append(f"[ASSET-03] `{rel}` MUST declare explicit `xmlns` and `viewBox` attributes for Godot ThorVG.")
            for forbidden_tag in ("<text", "<script", "<style"):
                if forbidden_tag in svg_text.lower():
                    errors.append(f"[ASSET-03] `{rel}` contains forbidden `{forbidden_tag}>` element (unsupported/unsafe in Godot ThorVG).")
    return required


def check_registries_sync(
    repo_root: Path,
    discovered_module_ifaces: set[str],
    discovered_utils: set[str],
    errors: list[str],
    required_assets: set[str] | None = None,
) -> None:
    if required_assets is None:
        required_assets = check_assets_taxonomy_and_formats(repo_root, errors)

    registered_paths_by_file: dict[str, set[str]] = {}

    for reg_name in ("utility-registry.md", "module-interface-catalog.md", "asset-manifest.md"):
        registered_paths_by_file[reg_name] = set()
        for line_no, line in registry_rows(repo_root, reg_name):
            for match in REGISTRY_SRC_PATH.finditer(line):
                rel_target = match.group(1)
                if "..." in rel_target:
                    continue
                registered_paths_by_file[reg_name].add(rel_target)
                if not (repo_root / rel_target).is_file():
                    errors.append(
                        f"[REG-01] `{reg_name}:{line_no}` registers `{rel_target}`, but that file does not exist on disk!"
                    )

    for asset in sorted(required_assets - registered_paths_by_file["asset-manifest.md"]):
        errors.append(f"[REG-02] Asset `{asset}` is missing from `references/asset-manifest.md`.")

    for util_path in sorted(discovered_utils):
        if util_path not in registered_paths_by_file.get("utility-registry.md", set()):
            errors.append(
                f"[REG-02] Utility `{util_path}` exists on disk under `Src/*/Utils/` but is missing from `references/utility-registry.md`."
            )

    for mod_iface in sorted(discovered_module_ifaces):
        if mod_iface not in registered_paths_by_file.get("module-interface-catalog.md", set()):
            errors.append(
                f"[REG-02] Module interface `{mod_iface}` exists on disk under `Src/` but is missing from `references/module-interface-catalog.md`."
            )


def main() -> int:
    script_path = Path(__file__).resolve()
    if len(script_path.parents) >= 5 and script_path.parents[3].name == ".agents":
        repo_root = script_path.parents[4]
    else:
        repo_root = Path.cwd()

    if (repo_root / "Code").exists():
        print("GUARDRAIL CHECK FAILED (1 violation(s)):\n  - [ARCH-00] Legacy `Code/` directory detected; migrate all source files into `Src/`.")
        return 1

    errors: list[str] = []
    check_gitignore_and_test_tracking(repo_root, errors)
    discovered_module_ifaces, discovered_utils = check_profile_and_modules(repo_root, errors)
    check_csharp_code(repo_root, errors)
    check_cpp_code(repo_root, errors)
    required_assets = check_assets_taxonomy_and_formats(repo_root, errors)
    check_registries_sync(repo_root, discovered_module_ifaces, discovered_utils, errors, required_assets)

    if errors:
        print(f"GUARDRAIL CHECK FAILED ({len(errors)} violation(s)):")
        for err in errors:
            print(f"  - {err}")
        return 1

    print("GUARDRAIL CHECK PASSED (v2.1): 0 violations found across Git, .NET 10 Profile, Src Layers, Modules, P/Invoke, Naming, Prefabs, Assets & Registries.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
