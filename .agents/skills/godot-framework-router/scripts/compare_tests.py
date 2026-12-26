#!/usr/bin/env python3
"""Check that passing tests in a baseline TRX or CTest report still pass by name."""
import argparse
from collections import Counter
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

from run_tests import read_counts


def passing(path: Path) -> Counter[str]:
    executed, passed, failed = read_counts(path)
    if executed < 1 or failed or passed != executed:
        raise ValueError(f'{path}: require a nonempty passing run')
    root = ET.parse(path).getroot()
    if path.suffix == '.trx':
        names = [row.get('testName') for row in root.findall('{*}Results/{*}UnitTestResult')
                 if row.get('outcome') == 'Passed']
    else:
        names = [row.get('name') for row in root.findall('testcase')
                 if row.get('status') not in ('disabled', 'notrun') and row.find('skipped') is None]
    if len(names) != passed or not all(name and name.strip() for name in names):
        raise ValueError(f'{path}: missing names or inconsistent passed count')
    return Counter(names)


def compare(before: Path, after: Path) -> bool:
    if before.samefile(after) or (before.suffix == '.trx') != (after.suffix == '.trx'):
        raise ValueError('Provide separate reports in the same format')
    old, new = passing(before), passing(after)
    missing, added = old - new, new - old
    print(f'[coverage] baseline={old.total()} current={new.total()} '
          f'missing={missing.total()} added={added.total()}')
    for label, diff in [('MISSING', missing), ('ADDED', added)]:
        for name, count in sorted(diff.items()):
            print(f'[{label}] {count} x {name}')
    return not missing


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline', type=Path)
    parser.add_argument('current', type=Path)
    args = parser.parse_args()
    try:
        sys.exit(0 if compare(args.baseline, args.current) else 1)
    except (OSError, KeyError, ET.ParseError, ValueError) as error:
        sys.exit(f'[coverage] NOT VERIFIED: {error}')
