#!/usr/bin/env python3
"""
MacGyver MCP Test Runner
=========================

Runs all tests: unit, integration, and regression tests.

Usage:
    python tests/run_tests.py                    # Run all tests
    python tests/run_tests.py --unit             # Run only unit tests
    python tests/run_tests.py --integration      # Run only integration tests
    python tests/run_tests.py --regression       # Run only regression tests
    python tests/run_tests.py --quick            # Run quick tests (no integration)

Environment Variables:
    MCP_URL         - MacGyver MCP server URL (default: http://localhost:8200/mcp)
    ADMIN_TOKEN     - Admin API token
    DEV_TOKEN_1     - Developer API token
    VIEWER_TOKEN    - Viewer API token
"""

import subprocess
import sys
import os
from pathlib import Path
import argparse


class Colors:
    """ANSI color codes"""
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    BOLD = '\033[1m'
    END = '\033[0m'


def print_header(text: str):
    """Print section header"""
    print(f"\n{Colors.BOLD}{Colors.CYAN}{'='*80}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.CYAN}{text}{Colors.END}")
    print(f"{Colors.BOLD}{Colors.CYAN}{'='*80}{Colors.END}\n")


def run_test_file(test_path: Path, description: str) -> bool:
    """Run a single test file"""
    print(f"{Colors.BOLD}{description}{Colors.END}")
    print(f"  File: {test_path.name}")

    try:
        result = subprocess.run(
            [sys.executable, str(test_path)],
            capture_output=True,
            text=True,
            timeout=60
        )

        # Print output
        if result.stdout:
            print(result.stdout)
        if result.stderr:
            print(f"{Colors.YELLOW}{result.stderr}{Colors.END}")

        if result.returncode == 0:
            print(f"{Colors.GREEN}✅ PASSED{Colors.END}\n")
            return True
        else:
            print(f"{Colors.RED}❌ FAILED (exit code: {result.returncode}){Colors.END}\n")
            return False

    except subprocess.TimeoutExpired:
        print(f"{Colors.RED}❌ TIMEOUT (>60s){Colors.END}\n")
        return False
    except Exception as e:
        print(f"{Colors.RED}❌ EXCEPTION: {e}{Colors.END}\n")
        return False


def run_regression_tests() -> tuple[int, int]:
    """Run regression tests"""
    print_header("REGRESSION TESTS")

    tests_dir = Path(__file__).parent / "regression"
    test_files = sorted(tests_dir.glob("test_*.py"))

    if not test_files:
        print(f"{Colors.YELLOW}⚠️  No regression tests found{Colors.END}")
        return 0, 0

    passed = 0
    total = len(test_files)

    for test_file in test_files:
        if run_test_file(test_file, test_file.stem.replace("_", " ").title()):
            passed += 1

    return passed, total


def run_integration_tests() -> tuple[int, int]:
    """Run integration tests"""
    print_header("INTEGRATION TESTS")

    tests_dir = Path(__file__).parent / "integration"
    test_files = sorted(tests_dir.glob("test_*.py"))

    if not test_files:
        print(f"{Colors.YELLOW}⚠️  No integration tests found{Colors.END}")
        return 0, 0

    passed = 0
    total = len(test_files)

    for test_file in test_files:
        if run_test_file(test_file, test_file.stem.replace("_", " ").title()):
            passed += 1

    return passed, total


def run_unit_tests() -> tuple[int, int]:
    """Run unit tests"""
    print_header("UNIT TESTS")

    tests_dir = Path(__file__).parent / "unit"
    test_files = sorted(tests_dir.glob("test_*.py"))

    if not test_files:
        print(f"{Colors.YELLOW}⚠️  No unit tests found{Colors.END}")
        return 0, 0

    passed = 0
    total = len(test_files)

    for test_file in test_files:
        if run_test_file(test_file, test_file.stem.replace("_", " ").title()):
            passed += 1

    return passed, total


def print_summary(results: dict):
    """Print test summary"""
    print_header("TEST SUMMARY")

    total_passed = 0
    total_tests = 0

    for category, (passed, total) in results.items():
        total_passed += passed
        total_tests += total

        if total == 0:
            status = f"{Colors.YELLOW}SKIPPED{Colors.END}"
        elif passed == total:
            status = f"{Colors.GREEN}PASSED{Colors.END}"
        else:
            status = f"{Colors.RED}FAILED{Colors.END}"

        print(f"{category:20s}: {passed:2d}/{total:2d} {status}")

    print(f"\n{'TOTAL':20s}: {total_passed:2d}/{total_tests:2d}")

    if total_tests == 0:
        print(f"\n{Colors.YELLOW}⚠️  No tests found{Colors.END}")
        return True
    elif total_passed == total_tests:
        print(f"\n{Colors.GREEN}✅ All tests passed!{Colors.END}")
        return True
    else:
        print(f"\n{Colors.RED}❌ {total_tests - total_passed} test(s) failed{Colors.END}")
        return False


def main():
    """Main test runner"""
    parser = argparse.ArgumentParser(description="MacGyver MCP Test Runner")
    parser.add_argument("--unit", action="store_true", help="Run only unit tests")
    parser.add_argument("--integration", action="store_true", help="Run only integration tests")
    parser.add_argument("--regression", action="store_true", help="Run only regression tests")
    parser.add_argument("--quick", action="store_true", help="Run quick tests (unit + regression)")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")

    args = parser.parse_args()

    # Determine which tests to run
    run_all = not (args.unit or args.integration or args.regression or args.quick)

    print_header("MacGyver MCP - Test Suite")
    print(f"Environment: {os.getenv('MCP_URL', 'http://localhost:8200/mcp')}")

    results = {}

    # Run tests based on flags
    if args.unit or args.quick or run_all:
        passed, total = run_unit_tests()
        results["Unit Tests"] = (passed, total)

    if args.integration or run_all:
        passed, total = run_integration_tests()
        results["Integration Tests"] = (passed, total)

    if args.regression or args.quick or run_all:
        passed, total = run_regression_tests()
        results["Regression Tests"] = (passed, total)

    # Print summary
    success = print_summary(results)

    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
