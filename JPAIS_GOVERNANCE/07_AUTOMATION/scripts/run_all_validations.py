#!/usr/bin/env python3
"""Run all JPAIS Governance generators, validators, and unit tests."""

from __future__ import annotations

import pathlib
import subprocess
import sys


def main() -> int:
    scripts_dir = pathlib.Path(__file__).resolve().parent
    base_dir = scripts_dir.parents[1]
    tests_dir = base_dir / "07_AUTOMATION/tests"

    steps = [
        ["python3", str(scripts_dir / "generate_authority_matrix.py")],
        ["python3", str(scripts_dir / "generate_raci_matrix.py")],
        ["python3", str(scripts_dir / "generate_escalation_register.py")],
        ["python3", str(scripts_dir / "validate_raci.py")],
        ["python3", str(scripts_dir / "validate_delegation.py")],
        ["python3", str(scripts_dir / "validate_financial_controls.py")],
        ["python3", str(scripts_dir / "detect_role_conflicts.py")],
        ["python3", str(scripts_dir / "generate_governance_report.py")],
        ["pytest", "-q", str(tests_dir)],
    ]

    for cmd in steps:
        print(f"==> Running: {' '.join(cmd)}")
        res = subprocess.run(cmd, check=False)
        if res.returncode != 0:
            print(f"FAILED at: {' '.join(cmd)}", file=sys.stderr)
            return res.returncode

    print("ALL GOVERNANCE VALIDATIONS & TESTS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
