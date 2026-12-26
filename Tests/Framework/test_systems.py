import json
from pathlib import Path
import sys
import unittest

ROUTER = Path(__file__).resolve().parents[2] / '.agents/skills/godot-framework-router'
sys.path.insert(0, str(ROUTER / 'scripts'))
import check_systems


class SystemContracts(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((ROUTER / 'templates/systems.example.json').read_text(encoding='utf-8'))
        self.damage, self.publish = self.plan['systems']

    def reject(self, reason):
        with self.assertRaisesRegex(ValueError, reason):
            check_systems.check(self.plan)

    def test_previous_tick_is_not_same_tick(self):
        self.assertEqual(check_systems.check(self.plan), ['damage_resolution', 'health_publication'])
        self.damage['reads'].append('HealthState')
        self.reject('read before publish')

    def test_previous_needs_initial_and_producer(self):
        self.damage['previous'] = ['MissingState']
        self.reject('unknown previous')
        del self.damage['initial']
        self.reject('initial')

    def test_double_write_and_external_write(self):
        for name in ('DamageCommands', 'HealthState'):
            self.publish['writes'] = [name]
            self.reject('multiple writers')

    def test_order_and_identity(self):
        self.plan['phases'].reverse()
        self.reject('out-of-order')
        self.publish['id'] = self.damage['id']
        self.reject('duplicate system')

    def test_fail_closed_on_invalid_queue(self):
        q = self.plan['queues'][0]
        for field, value in [('capacity', 0), ('capacity', True), ('overflow', 'ignore'),
                             ('metric', ''), ('data', 'Undeclared')]:
            with self.subTest(field=field, value=value):
                self.plan['queues'] = [{**q, field: value}]
                with self.assertRaises(ValueError):
                    check_systems.check(self.plan)

    def test_repeated_json_keys(self):
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            json.loads('{"writes": ["x"], "writes": []}', object_pairs_hook=check_systems.unique_keys)
