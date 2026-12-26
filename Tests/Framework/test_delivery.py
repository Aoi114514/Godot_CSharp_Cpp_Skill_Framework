"""Negative controls for design authority, engine output, and on-demand routing."""
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
ROUTER = ROOT / '.agents/skills/godot-framework-router'
sys.path.insert(0, str(ROUTER / 'scripts'))
import check_design
import smoke_scene


class DeliveryTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name).resolve()
        (self.root / 'project-profile.yaml').write_text('development:\n  design_index: "index.json"\n')
        for name in ('current.md', 'old.md'):
            (self.root / name).touch()

    def design(self, *entries):
        documents = [dict(topic=topic, status=status, path=name) for topic, status, name in entries]
        (self.root / 'index.json').write_text(json.dumps(dict(documents=documents)))
        return check_design.check(self.root)

    def test_only_current_is_returned(self):
        self.assertEqual(self.design(('game', 'active', 'current.md'), ('game', 'archived', 'old.md')),
                         {'game': 'current.md'})

    def test_no_two_writers_or_orphaned_archive(self):
        with self.assertRaisesRegex(ValueError, 'Multiple active'):
            self.design(('game', 'active', 'current.md'), ('Game', 'active', 'old.md'))
        with self.assertRaisesRegex(ValueError, 'Missing active'):
            self.design(('game', 'active', 'current.md'), ('combat', 'archived', 'old.md'))

    def test_missing_external_or_duplicate_design(self):
        for target in ('missing.md', '../missing.md', 'index.json', str(self.root / 'old.md'), './current.md'):
            with self.subTest(target=target), self.assertRaises(ValueError):
                self.design(('game', 'active', 'current.md'), ('game', 'archived', target))

    @patch.object(smoke_scene.subprocess, 'run')
    def test_clean_exit_requires_positive_marker_and_no_engine_errors(self, run):
        for code, output in [(0, ''), (1, 'OK'), (0, 'ERROR: missing script\nOK'),
                             (0, '\x1b[31mSCRIPT ERROR: bad script\nOK'), (0, 'NOT OK')]:
            run.return_value = subprocess.CompletedProcess([], code, output)
            with self.subTest(output=output), self.assertRaises(ValueError), patch('builtins.print'):
                smoke_scene.run([], 1, 'OK')
        run.return_value = subprocess.CompletedProcess([], 0, 'Scene: main\nOK\n')
        with patch('builtins.print'):
            smoke_scene.run([], 1, 'OK')

    @patch.object(smoke_scene.subprocess, 'run')
    def test_late_import_error_is_in_diagnostic(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, 'Scanning\n' * 900 + 'ERROR: plugin missing\n')
        with patch('builtins.print') as log, self.assertRaises(ValueError):
            smoke_scene.run([], 1)
        self.assertIn('ERROR: plugin missing', log.call_args.args[0])

    def test_router_targets_and_eval_routes_exist(self):
        router = (ROUTER / 'SKILL.md').read_text(encoding='utf-8')
        paths = re.findall(r'`((?:scripts|subskills|templates|references)/[^`]+\.[a-z]+)`', router)
        self.assertIn('scripts/smoke_scene.py', paths)
        for path in paths:
            self.assertTrue((ROUTER / path).is_file(), path)
        routes = {p.split('/')[1][:2] for p in paths if p.startswith('subskills/')}
        cases = json.loads((ROOT / 'Tests/Evals/cases.json').read_text(encoding='utf-8'))
        self.assertTrue(cases)
        self.assertEqual(len(cases), len({case['id'] for case in cases}))
        for case in cases:
            self.assertTrue(set(case['routes']) <= routes, case['id'])
            self.assertTrue(case['prompt'] and case['must'] and case['never'])
