"""Unified task runner for ETL, SQLite import, SQL analysis, testing, and deployment."""

import argparse
import importlib
import py_compile
import subprocess
import sys
from pathlib import Path
from typing import List

from import_to_sqlite import import_csvs_to_sqlite
from main import main as run_etl_main
from run_sql_analysis import run_sql_analysis
from src.config import PROCESSED_DATA_DIR, PROJECT_ROOT, RAW_DATA_DIR


def run_etl() -> int:
    """Run the end-to-end Python ETL pipeline."""
    run_etl_main()
    return 0


def run_db_import() -> int:
    """Import processed CSV datasets into the local SQLite database."""
    import_csvs_to_sqlite()
    return 0


def run_sql() -> int:
    """Run analytical SQL queries against the SQLite database."""
    run_sql_analysis()
    return 0


def run_tests(extra_args: List[str] | None = None) -> int:
    """Execute the automated pytest test suite."""
    cmd = [sys.executable, "-m", "pytest", "tests/", "-v"]
    if extra_args:
        cmd.extend(extra_args)
    return subprocess.call(cmd, cwd=PROJECT_ROOT)


def run_dashboard(port: int = 8501, headless: bool = False) -> int:
    """Launch the interactive Streamlit dashboard."""
    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(PROJECT_ROOT / "app.py"),
        f"--server.port={port}",
    ]
    if headless:
        cmd.extend(["--server.headless=true", "--server.address=0.0.0.0"])
    return subprocess.call(cmd, cwd=PROJECT_ROOT)


def run_check() -> int:
    """Validate packages, case-sensitive paths, script compilation, and tests."""
    print("=== Deployment Readiness Check ===")

    required_packages = ("pandas", "numpy", "streamlit", "pytest")
    for pkg in required_packages:
        mod = importlib.import_module(pkg)
        version = getattr(mod, "__version__", "installed")
        print(f"[OK] Package {pkg}: {version}")

    for raw_name in ("students.csv", "marks.csv", "attendance.csv"):
        raw_path = RAW_DATA_DIR / raw_name
        if not raw_path.exists():
            print(f"[FAIL] Missing raw dataset: {raw_path}")
            return 1
    print(f"[OK] Raw datasets found in {RAW_DATA_DIR}")

    for proc_name in (
        "final_student_report.csv",
        "subject_marks_report.csv",
        "subject_summary.csv",
        "class_kpis.csv",
    ):
        proc_path = PROCESSED_DATA_DIR / proc_name
        if not proc_path.exists():
            print(f"[FAIL] Missing processed dataset: {proc_path}")
            return 1
    print(f"[OK] Processed datasets found in {PROCESSED_DATA_DIR}")

    for py_file in (
        "app.py",
        "main.py",
        "import_to_sqlite.py",
        "run_sql_analysis.py",
        "manage.py",
    ):
        py_compile.compile(str(PROJECT_ROOT / py_file), doraise=True)
    print("[OK] All entry-point Python scripts compile cleanly")

    exit_code = run_tests()
    if exit_code != 0:
        print("[FAIL] Automated tests failed")
        return exit_code

    print("\n[PASS] Project is deployment-ready!")
    return 0


def run_all() -> int:
    """Run ETL, SQLite import, SQL analysis, and automated tests in sequence."""
    steps = [
        ("ETL Pipeline", run_etl),
        ("SQLite Import", run_db_import),
        ("SQL Analysis", run_sql),
        ("Automated Tests", run_tests),
    ]
    for label, action in steps:
        print(f"\n>>> Running {label}...")
        code = action()
        if code != 0:
            print(f"[ERROR] {label} failed with exit code {code}")
            return code
    print("\n>>> All project tasks completed successfully!")
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser for project management tasks."""
    parser = argparse.ArgumentParser(
        description="Manage Student Performance & Attendance Dashboard tasks."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("etl", help="Run the Python ETL pipeline (main.py)")
    subparsers.add_parser("db", help="Import processed CSVs into SQLite")
    subparsers.add_parser("sql", help="Run SQL analytical queries")
    subparsers.add_parser("test", help="Run automated pytest suite")
    subparsers.add_parser("check", help="Verify deployment readiness")
    subparsers.add_parser("all", help="Run ETL, DB import, SQL analysis, and tests")

    dash_parser = subparsers.add_parser("dashboard", help="Start Streamlit dashboard")
    dash_parser.add_argument("--port", type=int, default=8501, help="Server port (default: 8501)")
    dash_parser.add_argument(
        "--headless",
        action="store_true",
        help="Run in headless server mode on 0.0.0.0",
    )
    return parser


def main(argv: List[str] | None = None) -> int:
    """Dispatch CLI subcommands."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "etl":
        return run_etl()
    if args.command == "db":
        return run_db_import()
    if args.command == "sql":
        return run_sql()
    if args.command == "test":
        return run_tests()
    if args.command == "check":
        return run_check()
    if args.command == "all":
        return run_all()
    if args.command == "dashboard":
        return run_dashboard(port=args.port, headless=args.headless)

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
