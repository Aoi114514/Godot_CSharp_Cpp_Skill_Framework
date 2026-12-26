#!/usr/bin/env python3
"""Smoke a trusted Godot .NET project. Build before use. Never substitutes for playtesting."""
import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[4]
ERROR = re.compile(r'(?im)^\s*(?:(?:SCRIPT|SHADER|USER) )?ERROR:|Unhandled exception|failed to load addon|WARNING: Addon .*failed to load')


def run(command, timeout, marker=None):
    result = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            encoding='utf-8', errors='replace', timeout=timeout)
    output = re.sub(r'\x1b\[[0-9;]*m', '', result.stdout)
    error = ERROR.search(output)
    if result.returncode or error or (marker and marker not in output.splitlines()):
        # A long editor import can put the actual error well after progress messages.
        start = max(0, error.start() - 300) if error else max(0, len(output) - 4000)
        print(output[start:start + 4000], file=sys.stderr)
        raise ValueError(f'engine error, missing completion marker or abnormal exit ({result.returncode})')
    print(output.strip())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--godot', help='Path to the matching Godot .NET executable')
    parser.add_argument('--scene', help='res:// path, otherwise use project main scene')
    parser.add_argument('--import-first', action='store_true', help='Run editor import first (may write project files)')
    parser.add_argument('--language', help='Optional Godot language override, e.g. en')
    parser.add_argument('--timeout', type=int, default=90, help='Time limit per invocation in seconds')
    args = parser.parse_args()
    if not (ROOT / 'project.godot').is_file() or args.timeout < 1:
        parser.error('Need project.godot and positive timeout')
    exe = args.godot or shutil.which('godot-mono') or shutil.which('godot')
    if not exe:
        parser.error('Godot .NET unavailable; pass --godot PATH')
    if args.scene:
        scene = (ROOT / args.scene.removeprefix('res://')).resolve()
        if not (args.scene.startswith('res://') and scene.is_relative_to(ROOT) and scene.is_file()
                and scene.suffix in ('.tscn', '.scn')):
            parser.error('Expected an existing project scene: res://...tscn or res://...scn')
    try:
        version = subprocess.check_output([exe, '--version'], text=True, timeout=args.timeout).strip()
        if not version.startswith('4.') or 'mono' not in version.lower():
            raise ValueError(f'Expected Godot 4 .NET (mono), got {version}')
        base = [exe, '--headless', '--path', str(ROOT)]
        if args.language:
            base.extend(['--language', args.language])
        if args.import_first:
            run(base + ['--import'], args.timeout)
        probe = Path(__file__).with_name('scene_probe.gd')
        run(base + ['--script', str(probe), '--', args.scene or ''], args.timeout, 'FRAMEWORK_SCENE_OK')
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        print(f'[scene] NOT VERIFIED: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
