#!/usr/bin/env python3
"""
Automated Architecture, Dependency, Interop, Registry & Naming Guardrail Verifier (v2.0)
for Godot 4.7+ (C# .NET 10 LTS + C++20 P/Invoke) Skill Framework (`Src/` Layout).

Checks enforced:
1.  [GIT-01..06]     Ignore Test/ and Sandbox/ locally; keep Tests/ versionable but hidden from Godot.
2.  [PROFILE-01..02] `project-profile.yaml` uses `.NET 10` (`net10.0`) and `primary_architecture` is set once business modules exist.
3.  [ARCH-00..03]    No legacy `Code/` folder; single `I*Module.cs` per module; no cross-module internal submodule namespace imports.
4.  [LAYER-01..03]   Strict unidirectional layer imports (`Bootstrap -> Presentation -> Logic -> Data -> Utils`), zero `Test` imports in `Src/`, and zero `Node` inheritance in `Logic`/`Data`.
5.  [PINVOKE-01..02] Zero legacy `[DllImport]` anywhere; `[LibraryImport]` restricted strictly to `Logic/` (and `Utils/NativeInterop/`).
6.  [PREFAB-01..02]  Zero runtime `new Node*()` / `new Control()` / `new CSG*3D()` and zero fragile `GetNode("../...")` relative paths in `Src/CSharp/`.
7.  [PERF-01]        Zero `System.Linq` imports in `Logic/` or `Presentation/` gameplay paths (unless explicitly opted out with `GUARDRAIL_ALLOW_LINQ`).
8.  [NAME-01..02]    Mandatory `_camelCase` prefix on temporary variables (`for`, `foreach`, `fixed`, `using`) in C# & C++.
9.  [CPP-01..03]     `Src/Cpp/.gdignore` present, single `*_api.h` per C++ module, and zero `godot_cpp/` dependencies.
10. [ASSET-01..04]   Asset names, forbidden CSG nodes, SVG checks, and local external resource paths.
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

DOMAIN_SUBMODULE_IMPORT_PATTERN = re.compile(
    r"^[A-Za-z0-9_]+\.(Presentation|Logic|Data)\.([A-Za-z0-9_]+)\.([A-Za-z0-9_\.]+)$"
)

CS_TEMP_PATTERNS = [
    (
        "for-loop index",
        re.compile(r"\bfor\s*\(\s*(?:int|uint|long|ulong|nuint|nint|var|size_t)\s+([A-Za-z0-9_]+)\s*="),
    ),
    (
        "foreach iterator",
        re.compile(r"\bforeach\s*\(\s*(?:[A-Za-z0-9_<>\[\]\?\.,\s]+?)\s+([A-Za-z0-9_]+)\s+in\b"),
    ),
    (
        "fixed pointer pin",
        re.compile(r"\bfixed\s*\(\s*[A-Za-z0-9_<>\.]+\s*\*\s*([A-Za-z0-9_]+)\s*="),
    ),
    (
        "using transient handle",
        re.compile(r"\busing\s*\(?\s*(?!static\b)(?:var|[A-Za-z0-9_<>\.\?]+)\s+([A-Za-z0-9_]+)\s*="),
    ),
]

SOURCE_TOKENS = re.compile(
    r"(?P<comment>/\*.*?\*/|//[^\n]*)"
    r"|'(?:\\.|[^'\\\n])'"
    r'|(?P<literal>""".*?"""|@"(?:""|[^"])*"|"(?:\\.|[^"\\\n])*")',
    flags=re.DOTALL,
)
ISOLATED_RESOURCE = re.compile(r'res://(?:\./)*(?:Test|Tests|Sandbox)(?=/|"|$)', re.IGNORECASE)
LITERAL_PREFIX = re.compile(r"\.\.|godot_cpp/|" + ISOLATED_RESOURCE.pattern, re.IGNORECASE)
NODE_CTOR_ALLOW = re.compile(r"//\s*GUARDRAIL_ALLOW_NODE_CTOR:\s*\S")

SNAKE_CASE_NAME = re.compile(r"^[a-z0-9_\.\-]+$")
USING_NS_PATTERN = re.compile(r"^\s*(?:global\s+)?using\s+(?:[A-Za-z0-9_]+\s*=\s*)?([A-Za-z0-9_\.]+)\s*;")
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


def check_profile_and_modules(repo_root: Path, errors: list[str]) -> tuple[set[str], set[str]]:
    discovered_module_ifaces: set[str] = set()
    discovered_utils: set[str] = set()
    has_business_modules = False

    profile_path = repo_root / "project-profile.yaml"
    profile_text = ""
    if not profile_path.exists():
        errors.append("[PROFILE-01] Missing `project-profile.yaml` at repository root.")
    else:
        profile_text = profile_path.read_text(encoding="utf-8", errors="ignore")
        tfm_match = re.search(
            r'^\s*dotnet_target:\s*"?([^"#\n]+?)"?\s*(?:#.*)?$',
            profile_text,
            flags=re.MULTILINE,
        )
        tfm_val = tfm_match.group(1).strip() if tfm_match else ""
        if tfm_val != "net10.0":
            errors.append(
                f"[PROFILE-02] `project-profile.yaml` `dotnet_target` should target latest Godot-supported `.NET 10` (`net10.0`), found `{tfm_val}`."
            )

    cs_root = repo_root / "Src" / "CSharp"
    if cs_root.exists():
        for layer_name in ("Presentation", "Logic", "Data"):
            layer_dir = cs_root / layer_name
            if not layer_dir.exists():
                continue
            for mod_dir in sorted(p for p in layer_dir.iterdir() if p.is_dir()):
                cs_files = list(mod_dir.rglob("*.cs"))
                if not cs_files:
                    continue
                top_ifaces = [f for f in mod_dir.glob("I*Module.cs") if f.is_file()]
                if layer_name == "Presentation" and mod_dir.name == "Components" and not top_ifaces:
                    continue
                has_business_modules = True
                if len(top_ifaces) == 0:
                    errors.append(
                        f"[ARCH-01] Module `{mod_dir.relative_to(repo_root)}` has C# code but is missing its unified `I<ModuleName>Module.cs` file."
                    )
                elif len(top_ifaces) > 1:
                    names = [f.name for f in top_ifaces]
                    errors.append(
                        f"[ARCH-02] Module `{mod_dir.relative_to(repo_root)}` has multiple top-level `*Module.cs` interfaces ({names}); consolidate into one."
                    )
                else:
                    discovered_module_ifaces.add(top_ifaces[0].relative_to(repo_root).as_posix())

        cs_utils_dir = cs_root / "Utils"
        if cs_utils_dir.exists():
            for cat_dir in sorted(p for p in cs_utils_dir.iterdir() if p.is_dir()):
                for util_iface in sorted(cat_dir.glob("I*Util.cs")):
                    discovered_utils.add(util_iface.relative_to(repo_root).as_posix())

    cpp_root = repo_root / "Src" / "Cpp"
    if cpp_root.exists():
        if not (cpp_root / ".gdignore").exists():
            errors.append("[CPP-03] Missing `Src/Cpp/.gdignore`. Godot MUST ignore C++ sources and CMake build trees.")

        cpp_excluded = {"build", "out", "Utils", "ThirdParty"}
        for mod_dir in sorted(
            p for p in cpp_root.iterdir()
            if p.is_dir() and p.name not in cpp_excluded and not p.name.startswith("cmake-build")
        ):
            src_files = list(mod_dir.rglob("*.cpp")) + list(mod_dir.rglob("*.h")) + list(mod_dir.rglob("*.hpp"))
            if not src_files:
                continue
            has_business_modules = True
            api_headers = list(mod_dir.glob("*_api.h"))
            if len(api_headers) != 1:
                errors.append(
                    f"[CPP-01] C++ module `{mod_dir.relative_to(repo_root)}` must contain exactly one `<module_name>_api.h` public header (found {len(api_headers)})."
                )
            else:
                discovered_module_ifaces.add(api_headers[0].relative_to(repo_root).as_posix())

        cpp_utils_dir = cpp_root / "Utils"
        if cpp_utils_dir.exists():
            for hdr in sorted(list(cpp_utils_dir.rglob("*.h")) + list(cpp_utils_dir.rglob("*.hpp"))):
                discovered_utils.add(hdr.relative_to(repo_root).as_posix())

    if has_business_modules and profile_text:
        arch_match = re.search(
            r'^\s*primary_architecture:\s*"?([^"#\n]+?)"?\s*(?:#.*)?$',
            profile_text,
            flags=re.MULTILINE,
        )
        arch_val = arch_match.group(1).strip() if arch_match else "UNSET"
        if arch_val.upper() == "UNSET":
            errors.append(
                '[PROFILE-01] Business modules exist under `Src/`, but `project-profile.yaml` still has `primary_architecture: "UNSET"`.'
            )

    return discovered_module_ifaces, discovered_utils


def resolve_owning_module(rel_parts: tuple[str, ...]) -> tuple[str, str]:
    # Src/CSharp/<Layer>/<Module>/...
    if len(rel_parts) >= 4 and rel_parts[0] == "Src" and rel_parts[1] == "CSharp":
        return rel_parts[2], rel_parts[3]
    return "", ""


def check_csharp_code(repo_root: Path, errors: list[str]) -> None:
    cs_root = repo_root / "Src" / "CSharp"
    if not cs_root.exists():
        return

    for cs_file in sorted(cs_root.rglob("*.cs")):
        rel_path = cs_file.relative_to(repo_root)
        posix_rel = rel_path.as_posix()
        cur_layer, cur_module = resolve_owning_module(rel_path.parts)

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

            if re.search(r"\[\s*(?:System\.Runtime\.InteropServices\.)?DllImport\b", clean_line):
                errors.append(
                    f"[PINVOKE-01] `{rel_path}:{line_no}` uses legacy `[DllImport]`. Use .NET 10 source-generated `[LibraryImport]` instead."
                )

            if re.search(r"\[\s*(?:System\.Runtime\.InteropServices\.)?LibraryImport\b", clean_line):
                if any(seg in posix_rel for seg in ("/Presentation/", "/Data/", "/Bootstrap/")):
                    errors.append(
                        f"[PINVOKE-02] `{rel_path}:{line_no}` declares `[LibraryImport]` outside `Src/CSharp/Logic/`. Keep P/Invoke strictly in `Logic/`."
                    )

            for label, pattern in CS_TEMP_PATTERNS:
                for match in pattern.finditer(clean_line):
                    var_name = match.group(1)
                    if not var_name.startswith("_") or (len(var_name) > 1 and var_name[1].isupper()):
                        errors.append(
                            f"[NAME-01] `{rel_path}:{line_no}` temporary {label} `{var_name}` MUST use `_camelCase` (e.g. `_{var_name[0].lower()}{var_name[1:]}`)."
                        )

            using_match = USING_NS_PATTERN.match(clean_line)
            if using_match:
                imported_ns = using_match.group(1)
                if imported_ns == "System.Linq" and cur_layer in ("Presentation", "Logic") and "GUARDRAIL_ALLOW_LINQ" not in comment:
                    errors.append(
                        f"[PERF-01] `{rel_path}:{line_no}` imports `System.Linq` inside `{cur_layer}` layer. Avoid LINQ allocations in gameplay code."
                    )

                if {"Test", "Tests", "Sandbox"}.intersection(imported_ns.split(".")):
                    errors.append(
                        f"[LAYER-03] `{rel_path}:{line_no}` in production `Src/` imports test namespace `{imported_ns}`."
                    )
                if "/Utils/" in posix_rel and any(
                    seg in imported_ns for seg in (".Bootstrap", ".Presentation", ".Logic", ".Data")
                ):
                    errors.append(
                        f"[LAYER-02] `{rel_path}:{line_no}` in `Utils` imports domain/outer namespace `{imported_ns}`."
                    )
                elif "/Data/" in posix_rel and any(
                    seg in imported_ns for seg in (".Bootstrap", ".Presentation", ".Logic")
                ):
                    errors.append(
                        f"[LAYER-02] `{rel_path}:{line_no}` in `Data` layer imports outer layer `{imported_ns}` (violates Bootstrap -> Presentation -> Logic -> Data)."
                    )
                elif "/Logic/" in posix_rel and any(
                    seg in imported_ns for seg in (".Bootstrap", ".Presentation")
                ):
                    errors.append(
                        f"[LAYER-02] `{rel_path}:{line_no}` in `Logic` layer imports outer layer `{imported_ns}`."
                    )
                elif "/Presentation/" in posix_rel and ".Bootstrap" in imported_ns:
                    errors.append(
                        f"[LAYER-02] `{rel_path}:{line_no}` in `Presentation` layer imports `Bootstrap` namespace `{imported_ns}`."
                    )

                submod_match = DOMAIN_SUBMODULE_IMPORT_PATTERN.match(imported_ns)
                if submod_match and cur_layer != "Bootstrap":
                    target_layer, target_mod, target_sub = submod_match.groups()
                    if (target_layer, target_mod) != (cur_layer, cur_module):
                        errors.append(
                            f"[ARCH-03] `{rel_path}:{line_no}` imports internal submodule namespace `{imported_ns}` (`{target_sub}`) of another module. Depend only on `I{target_mod}Module` in `{target_layer}.{target_mod}`!"
                        )

            if "/Logic/" in posix_rel or "/Data/" in posix_rel:
                if NODE_INHERIT_PATTERN.search(clean_line):
                    errors.append(
                        f"[LAYER-01] `{rel_path}:{line_no}` in Logic/Data layer inherits from a Godot SceneTree `Node`. Keep `Node` classes strictly in `Presentation/` (or `Bootstrap/`)."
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

            for_match = re.search(
                r"\bfor\s*\(\s*(?:const\s+)?(?:int|size_t|uint32_t|int32_t|uint64_t|int64_t|auto)\s*[&\*]?\s*([A-Za-z0-9_]+)\s*(?:=|:)",
                clean_line,
            )
            if for_match:
                var_name = for_match.group(1)
                if not var_name.startswith("_") or (len(var_name) > 1 and var_name[1].isupper()):
                    errors.append(
                        f"[NAME-02] `{rel_path}:{line_no}` C++ loop temporary variable `{var_name}` MUST use `_camelCase` (`_{var_name[0].lower()}{var_name[1:]}`)."
                    )


BOOT_SCENE = "assets/scenes/boot/app_bootstrap.tscn"
GODOT_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|[;#][^\n]*')
EXT_PATH = re.compile(r'^\s*\[ext_resource\b[^\]]*?\bpath\s*=\s*"res://([^"]*)"', re.MULTILINE)


def check_resource(repo_root: Path, path: Path, errors: list[str]) -> None:
    rel = path.relative_to(repo_root)
    text = path.read_text(encoding="utf-8-sig", errors="ignore")
    text = GODOT_TOKEN.sub(lambda m: m.group() if m.group().startswith('"') else "", text)
    if path.suffix == ".tscn" and re.search(r'^\s*\[node\b[^\]]*?\btype\s*=\s*"CSG\w*3D"', text, re.MULTILINE):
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
        if path.name in (".gdkeep", ".gitkeep", ".gdignore"):
            continue
        if not SNAKE_CASE_NAME.match(path.name):
            errors.append(
                f"[ASSET-01] `{path.relative_to(repo_root)}` violates lowercase `snake_case` asset naming (`{path.name}`)."
            )

        if not path.is_file() or path.suffix in (".uid", ".import"):
            continue
        rel = path.relative_to(repo_root)
        if path.suffix in (".tscn", ".glb", ".svg") or rel.parts[1] in ("configs", "textures"):
            if rel.as_posix() != BOOT_SCENE:
                required.add(rel.as_posix())
        if path.suffix in (".tscn", ".tres"):
            check_resource(repo_root, path, errors)
        elif path.suffix == ".svg":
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
    refs_dir = repo_root / ".agents" / "skills" / "godot-framework-router" / "references"
    if required_assets is None:
        required_assets = check_assets_taxonomy_and_formats(repo_root, errors)

    registered_paths_by_file: dict[str, set[str]] = {}

    for reg_name in ("utility-registry.md", "module-interface-catalog.md", "asset-manifest.md"):
        reg_file = refs_dir / reg_name
        registered_paths_by_file[reg_name] = set()
        if not reg_file.exists():
            continue
        for line_no, line in enumerate(reg_file.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
            if not line.lstrip().startswith("|"):
                continue
            if "*(Template)*" in line or "*(Example)*" in line:
                continue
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

    print("GUARDRAIL CHECK PASSED (v2.0): 0 violations found across Git, .NET 10 Profile, Src Layers, Modules, P/Invoke, Naming, Prefabs, Assets & Registries.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
