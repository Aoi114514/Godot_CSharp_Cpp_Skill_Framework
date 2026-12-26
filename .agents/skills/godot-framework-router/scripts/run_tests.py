#!/usr/bin/env python3
"""Run the checked-in suites. A successful process with no executed tests fails."""

import argparse
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[4]


def read_counts(report: Path) -> tuple[int, int, int]:
    """Return (executed, passed, failed) from VSTest TRX or CTest JUnit XML."""
    root = ET.parse(report).getroot()
    if report.suffix == ".trx":
        counters = root.find("{*}ResultSummary/{*}Counters")
        if counters is None:
            raise ValueError("missing TRX Counters")
        data = counters.attrib
        return int(data["executed"]), int(data["passed"]), int(data["failed"])

    cases = root.findall("testcase")
    if root.tag != "testsuite" or len(cases) != int(root.attrib["tests"]):
        raise ValueError("invalid CTest report")
    executed = [case for case in cases if case.get("status") not in ("disabled", "notrun")
                and case.find("skipped") is None]
    failed = sum(case.find("failure") is not None or case.find("error") is not None
                 for case in executed)
    return len(executed), len(executed) - failed, failed


def run_suite(name: str, command: list[str], report: Path) -> bool:
    result = subprocess.run(command, cwd=ROOT)
    executed, passed, failed = read_counts(report)
    print(f"[{name}] executed={executed} passed={passed} failed={failed}", flush=True)
    if executed == 0:
        raise ValueError("zero tests executed (missing discovery or all skipped)")
    return result.returncode == 0 and failed == 0 and executed == passed


def select_test_project(requested: str | None) -> Path:
    directory = ROOT / "Tests/CSharpTests"
    candidates = sorted(p for p in directory.glob("*.csproj") if p.is_file() and p.resolve().parent == directory)
    if requested is not None:
        # Accept a filename or a path relative to the repository, not a game project.
        selected = (directory if Path(requested).name == requested else ROOT) / requested
        if selected not in candidates:
            raise ValueError("--test-project must select an existing Tests/CSharpTests/*.csproj")
        return selected
    if not candidates:
        raise ValueError("no test project found in Tests/CSharpTests/*.csproj")
    if len(candidates) > 1:
        names = ", ".join(p.name for p in candidates)
        raise ValueError(f"multiple test projects ({names}); select --test-project FILE")
    return candidates[0]


def run_csharp(reports: Path, project: str | None, test_project: str | None = None) -> bool:
    selected_test = select_test_project(test_project)
    report = reports / "csharp.trx"
    command = ["dotnet", "test", str(selected_test), "--logger", f"trx;LogFileName={report.name}",
               "--results-directory", str(reports)]
    projects = sorted(ROOT.glob("*.csproj"))
    if project:
        selected = (ROOT / project).resolve()
        if selected not in projects or not selected.is_file():
            raise ValueError("--project must name an existing root .csproj")
        command.append(f"-p:GameProject={selected}")
    elif len(projects) > 1:
        raise ValueError("multiple root projects; select --project Game.csproj")
    elif not projects:
        print("[csharp] No root game project; check what the test project references.", flush=True)
    print(f"[csharp] Test project: {selected_test.relative_to(ROOT)}", flush=True)
    return run_suite("csharp", command, report)


def run_cpp(reports: Path, asan: bool) -> bool:
    source = ROOT / "Tests/CppTests"
    build = str(source / "build")
    report = reports / "cpp.xml"
    subprocess.run(["cmake", "-S", str(source), "-B", build,
                    "-DENABLE_ASAN=" + ("ON" if asan else "OFF")], check=True)
    subprocess.run(["cmake", "--build", build, "--config", "Debug"], check=True)
    # CTest truncates JUnit stdout. Keep the full trace for grouped test binaries.
    trace = Path(build) / 'Testing/Temporary/LastTest.log'
    previous = trace.stat() if trace.is_file() else None
    try:
        return run_suite("cpp", ["ctest", "--test-dir", build, "-C", "Debug", "--output-on-failure",
                                 "--no-tests=error", "--output-junit", str(report)], report)
    finally:
        if trace.is_file() and trace.stat() != previous:
            shutil.copyfile(trace, reports / 'cpp.log')
        else:
            print('[cpp] No fresh LastTest.log; internal groups not verified.', file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", choices=("all", "csharp", "cpp"), default="all")
    parser.add_argument("--project", help="Root game .csproj when more than one exists")
    parser.add_argument("--test-project", help="Select a test .csproj directly under Tests/CSharpTests/")
    parser.add_argument("--asan", action="store_true", help="Enable ASan + UBSan for C++ (GCC/Clang)")
    args = parser.parse_args()
    results = ROOT / "Tests/TestResults"
    results.mkdir(parents=True, exist_ok=True)
    # Never consume a stale green report after a failed build or discovery.
    reports = Path(tempfile.mkdtemp(dir=results))
    print(f"Reports: {reports}", flush=True)
    ok = True
    for name in ("csharp", "cpp"):
        if args.suite in (name, "all"):
            try:
                if name == "csharp":
                    passed = run_csharp(reports, args.project, args.test_project)
                else:
                    passed = run_cpp(reports, args.asan)
                if not passed:
                    ok = False
            except (OSError, subprocess.CalledProcessError, ET.ParseError, ValueError, KeyError) as exc:
                print(f"[{name}] FAILED: {exc}", file=sys.stderr)
                ok = False
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
