#!/usr/bin/env python3
"""Validate a declared simulation schedule, not executable runtime behavior."""
import argparse
import json
from pathlib import Path


def text(value, label):
    if not isinstance(value, str) or not value.strip() or value != value.strip():
        raise ValueError(f'{label}: expected nonempty, trimmed text')
    return value


def array(value, label):
    if not isinstance(value, list):
        raise ValueError(f'{label}: expected an array')
    return value


def names(value, label):
    result = [text(item, label) for item in array(value, label)]
    if len(set(result)) != len(result):
        raise ValueError(f'{label}: duplicate entry')
    return result


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f'duplicate JSON key: {key}')
        obj[key] = value
    return obj


def check(plan):
    if not isinstance(plan, dict):
        raise ValueError('Expected a system plan object')
    phases = names(plan.get('phases'), 'phases')
    available = set(names(plan.get('external', []), 'external'))
    systems = array(plan.get('systems'), 'systems')
    if not systems or not phases:
        raise ValueError('Declare at least one system and phase')
    order = []
    last_phase = -1
    previous = set()
    consumed = set()
    for system in systems:
        if not isinstance(system, dict):
            raise ValueError('Expected a system object')
        sid = text(system.get('id'), 'system id')
        if sid in order:
            raise ValueError(f'duplicate system: {sid}')
        order.append(sid)
        for key in ('owner', 'lifetime', 'failure', 'phase'):
            text(system.get(key), f'{sid}.{key}')
        if not names(system.get('verify'), f'{sid}.verify'):
            raise ValueError(f'{sid}: missing verification')
        phase = system['phase']
        if phase not in phases or phases.index(phase) < last_phase:
            raise ValueError(f'{sid}: unknown or out-of-order phase {phase}')
        last_phase = phases.index(phase)
        reads = set(names(system.get('reads'), f'{sid}.reads'))
        writes = set(names(system.get('writes'), f'{sid}.writes'))
        prior = set(names(system.get('previous', []), f'{sid}.previous'))
        if prior:
            text(system.get('initial'), f'{sid}.initial')
        if writes & available:
            raise ValueError(f'{sid}: multiple writers or external overwrite: {sorted(writes & available)}')
        if reads - available:
            raise ValueError(f'{sid}: read before publish: {sorted(reads - available)}')
        available.update(writes)
        previous.update(prior)
        consumed.update(reads | prior)
    if previous - available:
        raise ValueError(f'unknown previous data: {sorted(previous - available)}')

    queues = set()
    for queue in array(plan.get('queues', []), 'queues'):
        if not isinstance(queue, dict):
            raise ValueError('Expected a queue object')
        key = text(queue.get('data'), 'queue.data')
        if key not in consumed or key in queues:
            raise ValueError(f'{key}: unconsumed or duplicate queue')
        queues.add(key)
        if type(queue.get('capacity')) is not int or queue['capacity'] <= 0:
            raise ValueError(f'{key}: expected positive integer capacity')
        if queue.get('overflow') not in ('reject', 'coalesce', 'drop_low_priority', 'backpressure'):
            raise ValueError(f'{key}: undefined overflow policy')
        text(queue.get('metric'), f'{key}.metric')
    return order


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path', nargs='?', type=Path,
                        default=Path(__file__).resolve().parents[4] / 'docs/game/systems.json')
    args = parser.parse_args()
    try:
        plan = json.loads(args.path.read_text(encoding='utf-8-sig'), object_pairs_hook=unique_keys)
        print('[DECLARED ORDER]', ' -> '.join(check(plan)))
    except (ValueError, OSError) as exc:
        parser.exit(1, f'[SYSTEMS] {exc}\n')
