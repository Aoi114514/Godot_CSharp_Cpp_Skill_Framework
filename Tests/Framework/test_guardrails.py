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
IGNORE = "/Test/\n/Sandbox/\n.godot/\nexport_credentials.cfg\n"
BOOT = "assets/scenes/boot/app_bootstrap.tscn"
CS = "Src/CSharp/Presentation/Components/Hud/Button.cs"


class GuardrailTests(unittest.TestCase):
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
        self.put("Src/CSharp/Presentation/Components/IUiModule.cs")
        self.verify("[REG-02]", "IUiModule.cs")

    def test_registries_are_bidirectional_even_when_initially_absent(self):
        assets = ["assets/scenes/title.tscn", "assets/models/tree.glb", "assets/svg/ok.svg",
                  "assets/configs/weapons.json", "assets/configs/index.bin", "assets/configs/hp.tres",
                  "assets/textures/hud/atlas.ktx2"]
        for name in assets:
            self.put(name)
        self.put("assets/svg/ok.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"><!-- <text/> --></svg>')
        for name in [BOOT, "assets/textures/a.png.import", "assets/configs/table.uid",
                     "assets/configs/.gitkeep", "assets/materials/shared.tres"]:
            self.put(name)
        out = self.verify(*assets)
        self.assertEqual(out.count("[REG-02]"), len(assets), out)
        self.put(MANIFEST, "| *(Example)* `assets/models/tree.glb` |\n| `res://assets/missing.glb` |")
        self.verify("[REG-01]", "[REG-02]", "assets/models/tree.glb", "assets/missing.glb")
        self.put(MANIFEST, "\n".join(f"| `{name}` |" for name in assets[:-1]) + f"\n| `res://{assets[-1]}` |")
        self.verify()

    def test_ext_resource_paths_and_scene_comments(self):
        self.put(BOOT, '; [node type="CSGBox3D"]\n; [ext_resource path="res://Tests/x"]\n'
                 '[ext_resource type="Script" uid="uid://abc" path="res://Src/CSharp/Boot.cs" id="1"]')
        self.put("assets/materials/hud.tres", '[ext_resource path = "res://assets/font.ttf" type="FontFile"]')
        self.verify("[ASSET-04]", "app_bootstrap.tscn:3", "hud.tres:1", "Boot.cs", "font.ttf")
        self.put("Src/CSharp/Boot.cs")
        self.put("assets/font.ttf")
        self.verify()
        self.put(BOOT, '[node name="Bad" type="CSGBox3D"]\n[ext_resource path="res://../outside"]')
        self.verify("[ASSET-02]", "[ASSET-04]")

    def test_test_and_sandbox_references_even_when_target_exists(self):
        for folder in ("Test", "Tests", "Sandbox"):
            self.put(folder + "/item.tres")
            self.put(BOOT, f'[ext_resource path="res://{folder}/item.tres"]')
            self.put("assets/materials/hud.tres", f'item = "res://{folder}/item.tres"')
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


if __name__ == "__main__":
    unittest.main()
