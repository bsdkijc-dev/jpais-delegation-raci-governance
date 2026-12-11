#!/usr/bin/env python3
"""Rule-based Financial Governance Validation Engine (Section 11.3)."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import yaml


def validate_financial_controls(fin_path: pathlib.Path, raci_path: pathlib.Path) -> dict:
    with fin_path.open("r", encoding="utf-8") as fh:
        fin_data = yaml.safe_load(fh)
    with raci_path.open("r", encoding="utf-8") as fh:
        raci_data = yaml.safe_load(fh)

    failures = []
    observations = []

    safeguards = {s["role"]: s for s in fin_data.get("financial_safeguards", [])}
    required_roles = [
        "Budget Request Preparation",
        "Budget Review",
        "Budget Recommendation",
        "Budget Approval",
        "Expenditure Authorisation",
        "Payment Processing",
        "Payment Verification",
        "Financial Accountability",
    ]
    for role in required_roles:
        if role not in safeguards:
            failures.append({
                "rule": "SEPARATION_OF_DUTIES",
                "reason": f"Missing financial safeguard role: {role}",
                "corrective_action": f"Define distinct responsibility and control rule for {role}.",
            })

    # Check Budget Preparation != Budget Approval in RACI C02 vs C05
    proc_map = {p["id"]: p for p in raci_data.get("processes", [])}
    c02 = proc_map.get("C02", {})
    c05 = proc_map.get("C05", {})
    if c02.get("A") == c05.get("A"):
        failures.append({
            "rule": "PREP_DISTINCT_FROM_APPROVAL",
            "reason": "Budget preparation (C02) and Budget approval (C05) share the same Accountable authority.",
            "corrective_action": "Separate C02 Accountable (D02/Requesting) from C05 Accountable (Level 1).",
        })

    # Check 14 workflow stages
    stages = fin_data.get("workflow_stages", [])
    if len(stages) != 14:
        failures.append({
            "rule": "WORKFLOW_COMPLETENESS",
            "reason": f"Expected 14 financial workflow stages, found {len(stages)}.",
            "corrective_action": "Define all 14 stages from proposal to accountability reporting.",
        })

    # Check THRESHOLD-04 unbudgeted escalation
    thresholds = {t["id"]: t for t in fin_data.get("thresholds", [])}
    t04 = thresholds.get("THRESHOLD-04", {})
    if "Level 1" not in str(t04.get("proposed_level", "")) or not str(t04.get("escalation", "")).strip():
        failures.append({
            "rule": "UNBUDGETED_ESCALATION",
            "reason": "THRESHOLD-04 (Unbudgeted expenditure) does not enforce Level 1 escalation.",
            "corrective_action": "Require mandatory Level 1 escalation for all unbudgeted expenditure.",
        })

    # Check C07 budget amendments and C10 financial accountability
    for req_proc in ("C03", "C06", "C07", "C09", "C10"):
        if req_proc not in proc_map:
            failures.append({
                "rule": "FINANCIAL_RACI_COVERAGE",
                "reason": f"Missing required financial governance process {req_proc}.",
                "corrective_action": f"Add {req_proc} to RACI Matrix.",
            })

    status = "FAIL" if failures else ("PASS WITH OBSERVATIONS" if observations else "PASS")
    return {
        "validator": "validate_financial_controls.py",
        "status": status,
        "safeguards_checked": len(safeguards),
        "stages_checked": len(stages),
        "thresholds_checked": len(thresholds),
        "failure_count": len(failures),
        "observation_count": len(observations),
        "failures": failures,
        "observations": observations,
    }


def main(argv: list[str] | None = None) -> int:
    base = pathlib.Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Validate JPAIS Financial Controls.")
    parser.add_argument("--fin", default=str(base / "07_AUTOMATION/config/financial_governance.yaml"))
    parser.add_argument("--raci", default=str(base / "07_AUTOMATION/config/raci_88.yaml"))
    parser.add_argument("--out", default=str(base / "09_REPORTS/validation/financial_validation.json"))
    args = parser.parse_args(argv)

    result = validate_financial_controls(pathlib.Path(args.fin), pathlib.Path(args.raci))
    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Financial Controls Validation: {result['status']} (stages={result['stages_checked']}, thresholds={result['thresholds_checked']}, failures={result['failure_count']})")
    return 1 if result["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
