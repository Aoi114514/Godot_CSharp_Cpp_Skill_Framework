"""Exercise the standalone verifier only against disposable projects."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROUTER = Path(".agents/skills/godot-framework-router")
CHECK = ROUTER / "scripts/verify_guardrails.py"
MANIFEST = ROUTER / "references/asset-manifest.md"
CATALOG = ROUTER / "references/module-interface-catalog.md"
UTILS = ROUTER / "references/utility-registry.md"
IGNORE = "/Test/\n/Sandbox/\n.godot/\nexport_credentials.cfg\n"
BOOT = "assets/scenes/boot/app_bootstrap.tscn"
CS = "Src/CSharp/Presentation/Components/Hud/Button.cs"


class DisposableProject(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / CHECK.parent).mkdir(parents=True)
        shutil.copyfile(Path(__file__).resolve().parents[2] / CHECK, self.root / CHECK)
        self.put("project-profile.yaml", 'dotnet_target: "net10.0"\nprimary_architecture: "UNSET"\n')
        self.put(".gitignore", IGNORE)
        self.put("Tests/.gdignore")

    def put(self, name, content=""):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def verify(self, *expected):
        proc = subprocess.run([sys.executable, "-B", str(self.root / CHECK)], cwd=self.root,
                              capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(proc.returncode, 1 if expected else 0, proc.stdout + proc.stderr)
        for fragment in expected:
            self.assertIn(fragment, proc.stdout)
        return proc.stdout


class GuardrailTests(DisposableProject):
    def test_comments_and_literal_examples_are_not_calls(self):
        self.put(CS, r'''// 启动期快速失败校验，杜绝脆弱的 GetNode("../../") 路径查找
/* new Node();
GetNodeOrNull<Label>("../x"); */
var a = @"GetNode(""../x"")";
var b = """GetNode("../x")""";
var c = "res://assets/x"; // GetNode("../x")
''')
        self.put("Src/Cpp/.gdignore")
        self.put("Src/Cpp/lib.cpp", '// #include <godot_cpp/node.h>\n/* #include "godot_cpp/node.h" */')
        self.verify()
        self.put(CS, '/* first\nline */ GetNodeOrNull<Label>("../x");')
        self.put("Src/Cpp/lib.cpp", '#include "godot_cpp/node.h"')
        self.verify("[PREFAB-02]", "Button.cs:2", "[CPP-02]")

    def test_ctor_exception_requires_one_call_and_reason_only(self):
        self.put(CS, 'new Godot.Node(); // GUARDRAIL_ALLOW_NODE_CTOR: editor adapter')
        self.verify()
        self.put(CS, '''new Node(); // GUARDRAIL_ALLOW_NODE_CTOR
new Button(); // GUARDRAIL_ALLOW_NODE_CTOR:
new Button(); var tag = "// GUARDRAIL_ALLOW_NODE_CTOR: no";
new Label(); new Control(); // GUARDRAIL_ALLOW_NODE_CTOR: too many
GetNode("../x"); new Label(); // GUARDRAIL_ALLOW_NODE_CTOR: editor
[DllImport("lib")] void F() { new Node(); } // GUARDRAIL_ALLOW_NODE_CTOR: editor
''')
        out = self.verify("[PREFAB-02]", "[PINVOKE-01]")
        self.assertEqual(out.count("[PREFAB-01]"), 5, out)

    def test_component_exception_does_not_cover_business_modules(self):
        self.put(CS, "class Button {}")
        self.verify()
        self.put("Src/CSharp/Logic/Components/Item.cs")
        self.put("Src/CSharp/Presentation/Hud/Components/Item.cs")
        out = self.verify("[ARCH-01]", "[PROFILE-01]")
        self.assertEqual(out.count("[ARCH-01]"), 2, out)
        self.put("Src/CSharp/Presentation/Components/IComponentsModule.cs", "public interface IComponentsModule {}")
        self.verify("[REG-02]", "IComponentsModule.cs")

    def test_registries_are_bidirectional_even_when_initially_absent(self):
        assets = ["assets/scenes/ui/title.tscn", "assets/models/forest/tree.glb", "assets/svg/hud/ok.svg",
                  "assets/configs/core/weapons.json", "assets/configs/core/index.bin", "assets/configs/core/hp.tres",
                  "assets/textures/hud/atlas.ktx2"]
        for name in assets:
            self.put(name)
        self.put("assets/svg/hud/ok.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><!-- <text/> --></svg>')
        for name in [BOOT, "assets/textures/a.png.import", "assets/configs/table.uid",
                     "assets/configs/.gitkeep", "assets/materials/ui/shared.tres"]:
            self.put(name)
        out = self.verify(*assets)
        self.assertEqual(out.count("[REG-02]"), len(assets), out)
        self.put(MANIFEST, "| *(Example)* `assets/models/forest/tree.glb` |\n| `res://assets/missing.glb` |")
        self.verify("[REG-01]", "[REG-02]", "assets/models/forest/tree.glb", "assets/missing.glb")
        self.put(MANIFEST, "\n".join(f"| `{name}` |" for name in assets[:-1]) + f"\n| `res://{assets[-1]}` |")
        self.verify()

    def test_ext_resource_paths_and_scene_comments(self):
        self.put(BOOT, '; [node type="CSGBox3D"]\n; [ext_resource path="res://Tests/x"]\n'
                 '[ext_resource type="Script" uid="uid://abc" path="res://Src/CSharp/Bootstrap/Boot.cs" id="1"]')
        self.put("assets/materials/ui/hud.tres", '[ext_resource path = "res://assets/fonts/ui/font.ttf" type="FontFile"]')
        self.verify("[ASSET-04]", "app_bootstrap.tscn:3", "hud.tres:1", "Boot.cs", "font.ttf")
        self.put("Src/CSharp/Bootstrap/Boot.cs")
        self.put("assets/fonts/ui/font.ttf")
        self.verify()
        self.put(BOOT, '[node name="Bad" type="CSGBox3D"]\n[ext_resource path="res://../outside"]')
        self.verify("[ASSET-02]", "[ASSET-04]")

    def test_test_and_sandbox_references_even_when_target_exists(self):
        for folder in ("Test", "Tests", "Sandbox"):
            self.put(folder + "/item.tres")
            self.put(BOOT, f'[ext_resource path="res://{folder}/item.tres"]')
            self.put("assets/materials/ui/hud.tres", f'item = "res://{folder}/item.tres"')
            self.put(CS, f'using Game.{folder};\nvar x = "res://{folder}/item.tres";')
            out = self.verify("[LAYER-03]")
            self.assertEqual(out.count("[LAYER-03]"), 4, out)

    def test_git_rules_and_permanent_marker(self):
        self.put(".gitignore", IGNORE.replace("/Sandbox/", "# /Sandbox/") + "/Tests/\n")
        (self.root / "Tests/.gdignore").unlink()
        self.verify("[GIT-02]", "[GIT-06]", "Tests/.gdignore", "versionable")

    @unittest.skipUnless(shutil.which("git"), "needs Git")
    def test_git_tracks_shared_tests_but_not_local_sandboxes(self):
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        subprocess.run(["git", "add", "Tests/.gdignore"], cwd=self.root, check=True)
        self.verify()
        for folder in ("Test", "Sandbox"):
            self.put(folder + "/local.txt")
        subprocess.run(["git", "add", "-f", "Test", "Sandbox"], cwd=self.root, check=True)
        self.verify("[GIT-04]", "2 found")

    def test_size_is_a_warning_only(self):
        self.put(CS, "// comment\n" * 450)
        self.assertNotIn("[SIZE-01]", self.verify())
        self.put(CS, "// comment\n" * 451)
        self.assertIn("[SIZE-01]", self.verify())


class ContractTests(DisposableProject):
    def setUp(self):
        super().setUp()
        self.profile = ('project:\n  root_namespace: "Studio.Game" # multi-segment\n'
                        'engine:\n  dotnet_target: net10.0\narchitecture:\n  primary_architecture: Modular\n')
        self.put("project-profile.yaml", self.profile)

    def test_loop_locals_and_inventory_implementation_are_not_interfaces(self):
        contract = "Src/CSharp/Logic/Inventory/IInventoryModule.cs"
        self.put(contract, "public interface IInventoryModule {}")
        self.put(CATALOG, f"| Logic | `Inventory` | - | `{contract}` | - |")
        self.put("Src/CSharp/Logic/Inventory/InventoryModule.cs", '''class InventoryModule {
    void Run() {
        for (int i = 0; i < 2; i++) {}
        foreach (var item in entries) {}
        using var lease = Rent();
        fixed (int* ptr = numbers) {}
    }
}''')
        self.put("Src/Cpp/.gdignore")
        self.put("Src/Cpp/Foundation/sort.cpp", "void Run() { for (int i = 0; i < 5; i++) {} }")
        self.verify()
        self.put(contract, '// interface IInventoryModule {}\nclass IInventoryModule { string sample = "interface IInventoryModule"; }')
        self.verify("[ARCH-01]", "interface IInventoryModule")

    def test_data_supports_both_spellings_but_not_two_entries(self):
        old = "Src/CSharp/Data/Combat/ICombatModule.cs"
        new = "Src/CSharp/Data/Combat/ICombatDataModule.cs"
        for name in (old, new):
            self.put(name, f"public interface {Path(name).stem} {{}}")
            self.put(CATALOG, f"| Data | Combat | - | `{name}` | - |")
            self.verify()
            (self.root / name).unlink()
        self.put(old, "public interface ICombatModule {}")
        self.put(new, "public interface ICombatDataModule {}")
        self.verify("[ARCH-02]")

    def test_alias_needs_matching_module_and_declaration(self):
        alias = "Src/CSharp/Logic/Combat/IWeatherModule.cs"
        self.put(alias, "public interface IWeatherModule {}")
        self.verify("[ARCH-01]", "ICombatModule.cs")
        self.put(CATALOG, f"| Logic | Weather | - | `{alias}` | - |")
        self.verify("[ARCH-01]", "[REG-01]")
        self.put(CATALOG, f"| *(Example)* Logic | Combat | - | `{alias}` | - |")
        self.verify("[ARCH-01]")
        self.put(CATALOG, f"| Logic | Combat | - | `{alias}` | - |")
        self.verify()
        self.put(alias, "public class IWeatherModule {}")
        self.verify("[ARCH-01]")

    def test_cpp_header_name_location_and_alias(self):
        self.put("Src/Cpp/.gdignore")
        native = "Src/Cpp/GPUPhysics/include/gpu_physics_api.h"
        alias = "Src/Cpp/SpatialSim/wrong_api.h"
        self.put(native, 'extern "C" int step();')
        self.put(alias, 'extern "C" int simulate();')
        row = f"| Logic (C++) | GPUPhysics | - | `{native}` | - |\n"
        self.put(CATALOG, row)
        self.verify("[CPP-01]", "spatial_sim_api.h")
        self.put(CATALOG, row + f"| Logic (C++) | SpatialSim | - | `{alias}` | - |")
        self.verify()
        self.put("Src/Cpp/SpatialSim/include/spatial_sim_api.h")
        self.verify("[CPP-01]", "exactly one")

    def test_utility_paths_and_exact_project_root(self):
        utility = "Src/CSharp/Utils/Math/Spatial/GridIndex.cs"
        self.put(utility, "using System.Data; using Studio.Game.Database; using Vendor.Game.Data;")
        self.put("Src/CSharp/Utils/Timer.cs")
        out = self.verify("[REG-02]", utility, "Timer.cs")
        self.assertNotIn("[LAYER-02]", out)
        self.put(UTILS, f"| `{utility}` | `Src/CSharp/Utils/Timer.cs` |")
        self.verify()
        self.put(utility, "using System.Data; using Studio.Game.Data.World;")
        self.verify("[LAYER-02]", "Studio.Game.Data.World")

    def test_multisegment_submodule_imports_and_local_subdirectories(self):
        path = "Src/CSharp/Logic/Combat/ICombatModule.cs"
        self.put(CATALOG, f"| Logic | Combat | - | `{path}` | - |")
        self.put(path, "using Studio.Game.Logic.Combat.Internal;\npublic interface ICombatModule {}")
        detail = "Src/CSharp/Logic/Combat/Data/Solver.cs"
        self.put(detail, "using Studio.Game.Logic.Movement; using Other.Logic.Movement.Internal;")
        self.verify()
        self.put(detail, "global using global::Studio.Game.Logic.Movement.Internal;")
        self.verify("[ARCH-03]", "Studio.Game.Logic.Movement.Internal")

    def test_known_system_layers_and_reverse_imports(self):
        for layer in ("Foundation", "Runtime", "Gameplay", "Simulation", "Adapters", "Infrastructure"):
            self.put(f"Src/CSharp/{layer}/World/Step.cs")
        self.verify()
        self.put("Src/CSharp/Presentation/Rendering/Voxel.cs")
        self.verify("[ARCH-01]", "IRenderingModule.cs")
        self.put("project-profile.yaml", self.profile + "  source_layout: 'systems'\n")
        self.verify()
        self.put("Src/CSharp/Simulation/World/Step.cs", '''using Ui = global::Studio.Game.Presentation.Rendering;
using static Studio.Game.Adapters.Native.Bridge;
class View : Godot.Node3D {}''')
        self.put("Src/CSharp/Simulaton/World/Step.cs")
        out = self.verify("[LAYER-01]", "[LAYER-04]", "Simulaton")
        self.assertEqual(out.count("[LAYER-02]"), 2, out)

    def test_layout_is_optional_but_cannot_be_misspelled_or_blank(self):
        self.put("Src/CSharp/Foundation/Math.cs", "using System.Data;")
        self.verify()
        self.put("project-profile.yaml", self.profile + '  source_layout: "layered"\n')
        self.verify()
        for layout in ("system", "", "unlayered"):
            self.put("project-profile.yaml", self.profile + f"  source_layout: {layout}\n")
            self.verify("[PROFILE-03]", "source_layout")
        (self.root / "project-profile.yaml").unlink()
        self.verify("[PROFILE-01]", "Missing `project-profile.yaml`")

    def test_foundation_and_core_layers_reject_engine_utilities(self):
        layers = ("Logic", "Data", "Simulation", "Runtime", "Gameplay")
        rows = []
        for layer in ("Logic", "Data"):
            contract = f"Src/CSharp/{layer}/World/IWorldModule.cs"
            self.put(contract, "public interface IWorldModule {}")
            rows.append(f"| {layer} | World | - | `{contract}` | - |")
        self.put(CATALOG, "\n".join(rows))
        for layer in layers:
            self.put(f"Src/CSharp/{layer}/World/State.cs", "using GodotFramework.Utils.MemoryPool;")
        engine_imports = "using GodotFramework.Utils.PrefabPool; using Cache = global::GodotFramework.Utils.GodotCache;"
        self.put(CS, engine_imports)
        self.put("Src/CSharp/Adapters/Godot/Ui.cs", engine_imports)
        self.put("Src/CSharp/Foundation/Math.cs", "using System; using GodotExtensions;")
        self.verify()
        for layer in layers:
            self.put(f"Src/CSharp/{layer}/World/State.cs", engine_imports)
        self.put("Src/CSharp/Foundation/Math.cs", "using Godot; global using G = Godot.Collections;")
        out = self.verify("PrefabPool", "GodotCache", "Godot.Collections")
        self.assertEqual(out.count("[LAYER-02]"), 2 * len(layers) + 2, out)

    def test_pinvoke_is_an_allowlist_on_actual_layer_paths(self):
        attr = '[global::System.Runtime.InteropServices.LibraryImportAttribute("game")]'
        contract = "Src/CSharp/Logic/Input/IInputModule.cs"
        self.put(contract, "public interface IInputModule {}")
        self.put(CATALOG, f"| Logic | Input | - | `{contract}` | - |")
        self.put("Src/CSharp/Logic/Input/Data/Bridge.cs", attr)
        self.put("Src/CSharp/Adapters/Native/Interop/Bridge.cs", attr)
        self.verify()
        self.put("Src/CSharp/Adapters/NativeOther/Bridge.cs", attr)
        self.put("Src/CSharp/Simulation/Logic/Bridge.cs", '[LibraryImport("game")]')
        self.put("Src/CSharp/Adapters/Native/Interop/Bridge.cs", '[DllImportAttribute("game")]')
        out = self.verify("[PINVOKE-01]", "NativeOther")
        self.assertEqual(out.count("[PINVOKE-02]"), 2, out)

    def test_asset_taxonomy_and_limited_naming_exemptions(self):
        for path in ("textures/hud/Icon-A.png.import", "textures/hud/Old-Icon.uid", "native/linux_x64/libPlugin-2.so.1",
                     "external/Kenney UI/Pack-1.png", "third_party/Kit-2/LICENSE.txt", "animations/player/walk_01.tres"):
            self.put("assets/" + path)
        self.verify()
        for path in ("wrong/ui/logo.png", "ui_panel.tres", "materials/no_purpose.tres", "materials/ui/x__y.tres",
                     "materials/ui/health-bar.tres", "materials/ui/_fill.tres", "materials/ui/bar.TRES"):
            self.put("assets/" + path)
        self.put("assets/external/Pack-1/Intro.tscn", '[ext_resource path="res://missing"]')
        out = self.verify("[ASSET-04]", "[REG-02]", "Intro.tscn")
        self.assertEqual(out.count("[ASSET-01]"), 4, out)
        self.assertEqual(out.count("[ASSET-05]"), 3, out)


if __name__ == "__main__":
    unittest.main()
