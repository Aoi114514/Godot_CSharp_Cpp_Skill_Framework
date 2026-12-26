#!/usr/bin/env python3
"""Check the game design index, not the semantics of the documents."""
import json
from pathlib import Path
import sys

from init_project import read_yaml_field, resolve_repo_root


def local_file(root: Path, value: str) -> Path:
    if not isinstance(value, str) or Path(value).is_absolute():
        raise ValueError('Expected a repository-relative document path')
    file = (root / value).resolve()
    if not file.is_relative_to(root) or not file.is_file():
        raise ValueError(f'Missing or external design file: {value}')
    return file


def check(root: Path) -> dict[str, str]:
    profile = (root / 'project-profile.yaml').read_text(encoding='utf-8')
    index = local_file(root, read_yaml_field(profile, 'design_index') or 'docs/game/index.json')
    data = json.loads(index.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict) or not isinstance(data.get('documents'), list):
        raise ValueError('Expected a documents array')
    active = {}
    topics = {'game'}
    files = set()
    for entry in data['documents']:
        if not isinstance(entry, dict):
            raise ValueError('Invalid design entry')
        topic, status = entry.get('topic'), entry.get('status')
        if not isinstance(topic, str) or not topic.strip() or status not in ('active', 'archived'):
            raise ValueError(f'Invalid topic or status: {entry}')
        topic = topic.strip().casefold()
        topics.add(topic)
        file = local_file(root, entry.get('path'))
        if file in files or file == index:
            raise ValueError(f'Duplicate or self-referencing path: {file}')
        files.add(file)
        if status == 'active':
            if topic in active:
                raise ValueError(f'Multiple active documents for {topic}')
            active[topic] = entry['path']
    if topics - active.keys():
        raise ValueError(f'Missing active documents: {sorted(topics - active.keys())}')
    return active


if __name__ == '__main__':
    try:
        for topic, path in check(resolve_repo_root()).items():
            print(f'[ACTIVE] {topic}: {path}')
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(f'[DESIGN] {exc}')
