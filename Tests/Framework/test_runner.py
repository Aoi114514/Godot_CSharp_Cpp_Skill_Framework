"""Regression tests for test discovery and sandbox visibility (stdlib only)."""

from io import StringIO
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = Path(__file__).resolve().parents[2] / ".agents/skills/godot-framework-router/scripts"
sys.path.insert(0, str(SCRIPTS))
import compare_tests
import run_tests
import toggle_test_gdignore as toggle
sys.path.pop(0)


class RunnerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        capture = patch.object(sys, "stdout", StringIO())
        capture.start()
        self.addCleanup(capture.stop)

    def report(self, name, text):
        report = self.root / name
        report.write_text(text, encoding="utf-8")
        return report

    def test_empty_or_skipped_suites_fail_even_after_successful_process(self):
        trx = self.report("empty.trx", '<TestRun xmlns="urn:trx"><ResultSummary>'
                          '<Counters total="1" executed="0" passed="0" failed="0"/>'
                          '</ResultSummary></TestRun>')
        junit = self.report("skipped.xml", '<testsuite tests="2"><testcase status="disabled"/>'
                            '<testcase status="notrun"><skipped/></testcase></testsuite>')
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0)):
            for report in (trx, junit):
                with self.subTest(report=report), self.assertRaisesRegex(ValueError, "zero tests"):
                    run_tests.run_suite("empty", [], report)

    def test_report_counts_and_exit_status_are_both_required(self):
        trx = self.report("passed.trx", '<TestRun xmlns="urn:trx"><ResultSummary>'
                          '<Counters total="3" executed="2" passed="2" failed="0"/>'
                          '</ResultSummary></TestRun>')
        junit = self.report("failed.xml", '<testsuite tests="3"><testcase/><testcase><failure/></testcase>'
                            '<testcase><skipped/></testcase></testsuite>')
        self.assertEqual(run_tests.read_counts(trx), (2, 2, 0))
        self.assertEqual(run_tests.read_counts(junit), (2, 1, 1))
        with patch.object(subprocess, "run", return_value=subprocess.CompletedProcess([], 0)) as run:
            self.assertFalse(run_tests.run_suite("cpp", [], junit))
            run.return_value = subprocess.CompletedProcess([], 1)
            self.assertFalse(run_tests.run_suite("csharp", [], trx))

    def test_multiple_projects_require_explicit_root_selection(self):
        (self.root / "Tests/CSharpTests").mkdir(parents=True)
        self.report("Tests/CSharpTests/My Tests.csproj", "<Project />")
        (self.root / "Other.csproj").touch()
        game = self.root / "My Game.csproj"
        game.touch()
        with patch.object(run_tests, "ROOT", self.root), patch.object(run_tests, "run_suite") as run:
            with self.assertRaisesRegex(ValueError, "multiple root projects"):
                run_tests.run_csharp(self.root, None)
            run_tests.run_csharp(self.root, game.name)
            self.assertIn(f"-p:GameProject={game}", run.call_args.args[1])

    def test_test_project_selection_is_independent_of_game_project(self):
        game = self.report("Game.csproj", "<Project />")
        directory = self.root / "Tests/CSharpTests"
        directory.mkdir(parents=True)
        with patch.object(run_tests, "ROOT", self.root), patch.object(run_tests, "run_suite") as run:
            with self.assertRaisesRegex(ValueError, "no test project"):
                run_tests.run_csharp(self.root, game.name)
            custom = self.report("Tests/CSharpTests/Studio Tests.csproj", "<Project />")
            run_tests.run_csharp(self.root, None)
            self.assertEqual(run.call_args.args[1][2], str(custom))
            self.report("Tests/CSharpTests/GodotFramework.Tests.csproj", "<Project />")
            run.reset_mock()
            for selection in (None, game.name, "../../Game.csproj", str(game), "Missing.csproj"):
                with self.subTest(selection=selection), self.assertRaisesRegex(ValueError, "--test-project"):
                    run_tests.run_csharp(self.root, game.name, selection)
            run.assert_not_called()
            for selection in (custom.name, str(custom.relative_to(self.root))):
                run_tests.run_csharp(self.root, game.name, selection)
                self.assertEqual(run.call_args.args[1][2], str(custom))
                self.assertIn(f"-p:GameProject={game}", run.call_args.args[1])

    def test_compare_detects_replaced_and_skipped_cases_even_at_equal_counts(self):
        def trx(name, cases):
            rows = ''.join(f'<UnitTestResult outcome="Passed" testName="{case}"/>' for case in cases)
            return self.report(name, f'<TestRun xmlns="urn:trx"><Results>{rows}</Results>'
                               f'<ResultSummary><Counters executed="{len(cases)}" passed="{len(cases)}" '
                               'failed="0"/></ResultSummary></TestRun>')
        old = trx('old.trx', ['Jump', 'Move', 'Move'])
        self.assertFalse(compare_tests.compare(old, trx('new.trx', ['Move', 'Jump', 'Turn'])))
        self.assertTrue(compare_tests.compare(old, trx('new.trx', ['Move', 'Jump', 'Turn', 'Move'])))
        with self.assertRaises(ValueError):
            compare_tests.compare(old, old)
        baseline = self.report('old.xml', '<testsuite tests="1"><testcase name="world"/></testsuite>')
        current = self.report('new.xml', '<testsuite tests="2"><testcase name="world"><skipped/></testcase>'
                              '<testcase name="utility"/></testsuite>')
        self.assertFalse(compare_tests.compare(baseline, current))
        with self.assertRaises(ValueError):
            compare_tests.compare(baseline, trx('empty.trx', []))
        with self.assertRaises(ValueError):
            compare_tests.compare(old, trx('empty.trx', []))

    def test_cpp_keeps_fresh_log_on_failure_but_never_reuses_old_trace(self):
        log = self.root / 'Tests/CppTests/build/Testing/Temporary/LastTest.log'
        log.parent.mkdir(parents=True)
        log.write_text('stale')
        with patch.object(run_tests, 'ROOT', self.root), patch.object(subprocess, 'run'), \
                patch.object(run_tests, 'run_suite', return_value=False) as run, patch.object(sys, 'stderr', StringIO()):
            self.assertFalse(run_tests.run_cpp(self.root, False))
            self.assertFalse((self.root / 'cpp.log').exists())
            def fail(*args):
                log.write_text('new diagnostic')
                raise ValueError('no XML')
            run.side_effect = fail
            with self.assertRaisesRegex(ValueError, 'no XML'):
                run_tests.run_cpp(self.root, False)
            self.assertEqual((self.root / 'cpp.log').read_text(), 'new diagnostic')

    @unittest.skipUnless(shutil.which("dotnet"), "requires the .NET SDK")
    def test_default_game_items_exclude_sandboxes_but_keep_runtime_plugins(self):
        shutil.copy(run_tests.ROOT / "Directory.Build.props", self.root)
        self.report("Renamed.csproj", '<Project Sdk="Microsoft.NET.Sdk" />')
        for name in ("Tests", "Sandbox", "Test", "addons/runtime"):
            (self.root / name).mkdir(parents=True)
            self.report(f"{name}/Probe.cs", "// sentinel")
        for config in ("Debug", "ExportDebug", "ExportRelease"):
            with self.subTest(config=config):
                output = subprocess.check_output(["dotnet", "msbuild", "Renamed.csproj", "-getItem:Compile",
                                                  f"-p:Configuration={config}"], cwd=self.root)
                compiled = json.loads(output)["Items"]["Compile"]
                self.assertEqual([Path(item["Identity"]).as_posix() for item in compiled],
                                 ["addons/runtime/Probe.cs"])

    def test_editor_never_exposes_tests_or_rewrites_legacy_files(self):
        for name in ("Tests", "Test"):
            (self.root / name).mkdir()
            self.report(f"{name}/.gdignore", "keep")
        original = self.report("Test/local.cs", "user work")
        with patch.object(toggle, "ROOT", self.root):
            toggle.set_mode("export")
            marker = self.root / "Sandbox/.gdignore"
            self.assertTrue(marker.exists())
            toggle.set_mode("editor")
            self.assertFalse(marker.exists())
            self.assertEqual(original.read_text(), "user work")
            for name in ("Tests", "Test"):
                self.assertEqual((self.root / name / ".gdignore").read_text(), "keep")
            self.report("Sandbox/.gdignore", "user content")
            with self.assertRaises(ValueError):
                toggle.set_mode("editor")
            self.assertEqual(marker.read_text(), "user content")


if __name__ == "__main__":
    unittest.main()
