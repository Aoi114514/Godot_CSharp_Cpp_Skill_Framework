"""Black-box bootstrap regressions. All writes and SDK evaluation use temporary projects."""

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]
SKILL = Path(".agents/skills/godot-framework-router")
SCRIPT = SKILL / "scripts/init_project.py"
PACKAGES = Path(os.environ.get("NUGET_PACKAGES", Path.home() / ".nuget/packages"))
GODOT_SDK = "4.7.2"
HAS_SDK = shutil.which("dotnet") and (PACKAGES / "godot.net.sdk" / GODOT_SDK / "Sdk/Sdk.props").is_file()


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="Godot bootstrap ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        (self.root / SCRIPT.parent).mkdir(parents=True)
        shutil.copyfile(ROOT / SCRIPT, self.root / SCRIPT)
        shutil.copytree(ROOT / SKILL / "templates", self.root / SKILL / "templates")
        shutil.copyfile(ROOT / "Directory.Build.props", self.root / "Directory.Build.props")
        self.profile = self.root / "project-profile.yaml"
        self.profile.write_text(
            'project:\n  project_name: "UNSET" # title\n  assembly_name: "GodotFramework"\n'
            '  root_namespace: "Studio.Game" # game code only\n'
            'engine:\n  godot_version: "4.7.1"\n  dotnet_target: "net10.0"\n'
            'architecture:\n  primary_architecture: "UNSET"\n', encoding="utf-8")
        (self.root / "NuGet.Config").write_text(
            '<configuration><packageSources><clear /></packageSources></configuration>', encoding="utf-8")

    def invoke(self, *args, success=True, no_dotnet=False):
        env = dict(os.environ, PYTHONUTF8="1", DOTNET_NOLOGO="1", DOTNET_CLI_TELEMETRY_OPTOUT="1")
        if no_dotnet:
            env["PATH"] = str(self.root / "empty-bin")
        result = subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.root, env=env,
                                capture_output=True, encoding="utf-8", timeout=90)
        text = result.stdout + result.stderr
        self.assertNotIn("Traceback", text)
        self.assertEqual(result.returncode == 0, success, text)
        return text

    def game(self, properties="", sdk=f"Godot.NET.Sdk/{GODOT_SDK}"):
        project = self.root / "Game.csproj"
        project.write_text(f'<Project Sdk="{sdk}"><PropertyGroup>{properties}</PropertyGroup></Project>',
                           encoding="utf-8")
        return project

    def snapshot(self):
        return {p.relative_to(self.root): p.read_bytes() if p.is_file() else None for p in self.root.rglob("*")}

    def test_status_is_static_by_default_and_adoption_needs_trust(self):
        self.game("<TargetFramework>net8.0</TargetFramework><AssemblyName>Original</AssemblyName>"
                  "<RootNamespace>Studio.Original</RootNamespace>")
        before = self.snapshot()
        status = self.invoke("--status", no_dotnet=True)
        for item in ("dotnet_target=net10.0", "[DECLARED] TargetFramework=net8.0",
                     "[DECLARED] AssemblyName=Original", "[DECLARED] RootNamespace=Studio.Original", "[UNVERIFIED]"):
            self.assertIn(item, status)
        self.assertNotIn("[MSBUILD", status)
        self.assertIn("requires --trust-msbuild", self.invoke("--name", "New", success=False, no_dotnet=True))
        self.assertIn("dotnet", self.invoke("--name", "New", "--trust-msbuild", success=False, no_dotnet=True))
        self.assertEqual(before, self.snapshot())

    def test_legacy_regressions_are_reported_not_moved(self):
        for name in ('Test/CSharpTests/Movement.cs', 'Test/CppTests/physics.cpp', 'Test/CppTests/build/auto.cpp'):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.touch()
        before = self.snapshot()
        self.assertIn('2 legacy source/scene files', self.invoke('--status'))
        self.assertEqual(before, self.snapshot())

    def test_fresh_default_and_configured_settings(self):
        before = self.snapshot()
        self.assertIn("primary_architecture=UNSET", self.invoke("--status", "--name", "Ignored"))
        self.assertEqual(before, self.snapshot())
        self.invoke("--name", 'Game #1: "Demo"', "--assembly", "Game.Main", "--godot-version", GODOT_SDK)
        profile = self.profile.read_text(encoding="utf-8")
        self.assertIn('primary_architecture: "Modular"', profile)
        self.assertIn(r'project_name: "Game #1: \"Demo\"" # title', profile)
        self.assertIn(f'Godot.NET.Sdk/{GODOT_SDK}', (self.root / "Game.Main.csproj").read_text(encoding="utf-8"))
        self.assert_namespace("Game.Main.csproj", "Studio.Game")
        status = self.invoke("--status")
        self.assertIn("run/main_scene=res://assets/scenes/boot/app_bootstrap.tscn", status)
        self.assertIn("native_export_helper enabled", status)

    def assert_namespace(self, project, namespace):
        self.assertIn(f'root_namespace: "{namespace}" # game code only', self.profile.read_text(encoding="utf-8"))
        if project:
            self.assertIn(f"<RootNamespace>{namespace}</RootNamespace>",
                          (self.root / project).read_text(encoding="utf-8"))
        source = (self.root / "Src/CSharp/Bootstrap/GameBootstrap.cs").read_text(encoding="utf-8")
        self.assertIn(f"namespace {namespace}.Bootstrap;", source)
        self.assertIn("using GodotFramework.Utils.PrefabPool;", source)
        self.assertNotIn("__ROOT_NAMESPACE__", source)

    def test_namespace_override_does_not_rename_assembly_or_utils(self):
        self.invoke("--name", "Demo", "--root-namespace", "Studio.Game2.Core")
        self.assert_namespace("GodotFramework.csproj", "Studio.Game2.Core")

    def test_legacy_profile_without_namespace_keeps_framework_default(self):
        profile = self.profile.read_text(encoding="utf-8").replace('  root_namespace: "Studio.Game" # game code only\n', '')
        self.profile.write_text(profile, encoding="utf-8")
        before = self.snapshot()
        self.assertIn("root_namespace=GodotFramework", self.invoke("--status"))
        self.assertEqual(before, self.snapshot())
        self.invoke("--name", "Demo", "--assembly", "Different")
        self.assertIn('  assembly_name: "Different"\n  root_namespace: "GodotFramework"\nengine:',
                      self.profile.read_text(encoding="utf-8"))
        self.assertIn("<RootNamespace>GodotFramework</RootNamespace>",
                      (self.root / "Different.csproj").read_text(encoding="utf-8"))

    def test_invalid_namespaces_never_reach_generated_source(self):
        before = self.snapshot()
        for namespace in ("", "3D.Game", "Studio..Game", "Studio.class", "Game-Name", "Game;", "<Game>", "Studio·Game"):
            with self.subTest(namespace=namespace):
                self.assertIn("RootNamespace", self.invoke("--name", "Demo", "--root-namespace", namespace, success=False))
                self.assertEqual(before, self.snapshot())

    def test_existing_project_settings_and_custom_architecture(self):
        godot = self.root / "project.godot"
        original = ('[application]\nrun/main_scene="uid://existing"\n[dotnet]\nproject/assembly_name="Game"\n'
                    '[editor_plugins]\nenabled=PackedStringArray("res://addons/other/plugin.cfg")\n'
                    '; enabled=PackedStringArray("res://addons/native_export_helper/plugin.cfg")\n')
        godot.write_text(original, encoding="utf-8")
        report = self.invoke("--name", "Custom", "--arch", "Feature slices")
        self.assertIn("run/main_scene=uid://existing", report)
        self.assertIn("native_export_helper not enabled", report)
        self.assertEqual(godot.read_text(encoding="utf-8"), original)
        self.assertTrue((self.root / "Game.csproj").exists())
        self.assertIn('primary_architecture: "Feature slices"', self.profile.read_text(encoding="utf-8"))

    def test_multiple_projects_need_explicit_root_selection(self):
        self.game()
        (self.root / "Aux.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"/>', encoding="utf-8")
        before = self.snapshot()
        for args in (("--status",), ("--name", "G", "--trust-msbuild"), ("--csproj", "../Aux.csproj")):
            self.assertIn("--csproj", self.invoke(*args, success=False))
        self.assertIn("[DECLARED] Game.csproj", self.invoke("--status", "--csproj", "Game.csproj"))
        self.assertEqual(before, self.snapshot())

    @unittest.skipUnless(HAS_SDK, "requires dotnet with cached Godot.NET.Sdk/4.7.2")
    def test_evaluated_overrides_and_real_project_path_win(self):
        project = self.game("<TargetFramework>net8.0</TargetFramework><AssemblyName>Declared</AssemblyName>")
        original = project.read_bytes()
        (self.root / "Directory.Build.targets").write_text(
            "<Project><PropertyGroup><TargetFramework>net10.0</TargetFramework>"
            "<AssemblyName>Effective</AssemblyName><RootNamespace>Imported.Game</RootNamespace>"
            "</PropertyGroup></Project>", encoding="utf-8")
        (self.root / "Aux.csproj").write_text('<Project Sdk="Microsoft.NET.Sdk"/>', encoding="utf-8")
        params = ("--trust-msbuild", "--csproj", project.name)
        before = self.snapshot()
        status = self.invoke("--status", *params)
        self.assertIn("[DECLARED] TargetFramework=net8.0", status)
        self.assertIn("[DECLARED] AssemblyName=Declared", status)
        self.assertIn("[MSBUILD ExportRelease] TargetFramework=net10.0", status)
        self.assertIn("AssemblyName=Effective", status)
        self.assertIn("RootNamespace=Imported.Game", status)
        self.assertIn("--root-namespace conflicts", self.invoke("--name", "Demo", *params,
                                                              "--root-namespace", "Other", success=False))
        self.assertEqual(before, self.snapshot())
        self.invoke("--name", "Demo", "--arch", "StateChart", *params)
        self.assert_namespace(None, "Imported.Game")
        self.assertEqual(project.read_bytes(), original)
        self.assertIn('"Game.csproj"', (self.root / "Game.sln").read_text(encoding="utf-8"))
        self.assertIn('project/assembly_name="Effective"', (self.root / "project.godot").read_text(encoding="utf-8"))
        self.assertIn('godot_version: "4.7.2"', self.profile.read_text(encoding="utf-8"))
        self.assertIn('assembly_name: "Effective"', self.profile.read_text(encoding="utf-8"))
        (self.root / "Game.sln").write_text("preserve", encoding="utf-8")
        before = self.snapshot()
        self.invoke("--name", "Demo", *params, "--root-namespace", "Imported.Game")
        self.assertEqual(before, self.snapshot())

    @unittest.skipUnless(HAS_SDK, "requires dotnet with cached Godot.NET.Sdk/4.7.2")
    def test_explicit_test_includes_block_adoption_before_writes(self):
        self.game()
        for directory in ('Tests', 'Test', 'Sandbox', 'Src/Tests'):
            (self.root / directory).mkdir(parents=True)
            (self.root / directory / 'Probe.cs').touch()
        targets = self.root / 'Directory.Build.targets'
        targets.write_text('''<Project><ItemGroup Condition="'$(Configuration)' == 'ExportRelease'">
            <Compile Include="Src/../Tests/Probe.cs" Link="Src/Hidden.cs" />
            <Compile Include="Test/Probe.cs;Sandbox/Probe.cs" />
            </ItemGroup></Project>''', encoding='utf-8')
        before = self.snapshot()
        for action in (['--status'], ['--name', 'Game']):
            output = self.invoke(*action, '--trust-msbuild', success=False)
            self.assertIn('ExportRelease (3)', output)
            self.assertIn('isolated_sources=0', output)
            self.assertIn('Game Compile includes isolated sources', output)
            self.assertEqual(before, self.snapshot())
        targets.write_text('<Project />', encoding='utf-8')
        self.assertEqual(self.invoke('--status', '--trust-msbuild').count('isolated_sources=0'), 3)

    @unittest.skipUnless(HAS_SDK, "requires dotnet with cached Godot.NET.Sdk/4.7.2")
    def test_incompatible_adoption_does_not_write(self):
        params = ("--trust-msbuild", "--name", "DoNotWrite")
        for props, expected in (
            ("<TargetFramework>net8.0</TargetFramework>", "TargetFramework=net8.0"),
            ("<TargetFrameworks>net10.0;net8.0</TargetFrameworks>", "single TargetFramework"),
            ('''<AssemblyName Condition="'$(Configuration)' == 'ExportRelease'">Different</AssemblyName>''',
             "differs from Debug"),
            ('''<RootNamespace Condition="'$(Configuration)' == 'ExportDebug'">Other.Game</RootNamespace>''',
             "differs from Debug"),
        ):
            with self.subTest(props=props):
                self.game(props)
                before = self.snapshot()
                self.assertIn(expected, self.invoke(*params, success=False))
                self.assertEqual(before, self.snapshot())
        self.game(sdk="Microsoft.NET.Sdk")
        before = self.snapshot()
        self.assertIn("versioned Godot.NET.Sdk", self.invoke(*params, success=False))
        self.assertEqual(before, self.snapshot())
        self.game()
        (self.root / "project.godot").write_text('[dotnet]\nproject/assembly_name="Different"', encoding="utf-8")
        before = self.snapshot()
        self.assertIn("assembly_name=Different conflicts", self.invoke(*params, success=False))
        self.assertEqual(before, self.snapshot())


if __name__ == "__main__":
    unittest.main()
