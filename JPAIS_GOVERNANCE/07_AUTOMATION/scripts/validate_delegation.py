#!/usr/bin/env python3
"""Rule-based Delegation of Authority Validation Engine (Section 11.2)."""

from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys
import yaml

CURRENCY_RE = re.compile(r"(\$|IDR\s*\d|Rp\.?\s*\d|USD\s*\d)", re.I)


def validate_delegation(auth_path: pathlib.Path, doa_path: pathlib.Path, fin_path: pathlib.Path) -> dict:
    with auth_path.open("r", encoding="utf-8") as fh:
        auth_data = yaml.safe_load(fh)
    with doa_path.open("r", encoding="utf-8") as fh:
        doa_data = yaml.safe_load(fh)
    with fin_path.open("r", encoding="utf-8") as fh:
        fin_data = yaml.safe_load(fh)

    failures = []
    observations = []

    categories = auth_data.get("authority_categories", [])
    required_cat_fields = [
        "delegator", "authority_holder", "delegated_authority", "scope_of_delegation",
        "preconditions", "approval_requirements", "prohibited_actions",
        "reporting_obligations", "delegation_duration", "revocation_conditions",
        "escalation_conditions", "required_evidence",
    ]
    for cat in categories:
        code = cat.get("code", "?")
        for field in required_cat_fields:
            if not str(cat.get(field, "")).strip():
                failures.append({
                    "target": f"Category {code}",
                    "rule": "COMPLETE_DELEGATION_RULE",
                    "reason": f"Missing '{field}' in Authority Category {code}.",
                    "corrective_action": f"Populate '{field}' for Category {code}.",
                })

    if "non_exceedance" not in str(auth_data.get("principle_of_non_exceedance", "")).lower() and "never exceed" not in str(auth_data.get("principle_of_non_exceedance", "")).lower():
        failures.append({
            "target": "Global Principle",
            "rule": "NON_EXCEEDANCE_PRINCIPLE",
            "reason": "Delegation non-exceedance principle not explicitly recorded.",
            "corrective_action": "Add explicit rule that delegated authority cannot exceed delegator's authority.",
        })

    reserved = auth_data.get("reserved_matters", {})
    if len(reserved.get("items", [])) < 10:
        observations.append({
            "target": "Reserved Matters",
            "rule": "RESERVED_MATTERS_COVERAGE",
            "detail": "Fewer than 10 reserved matters listed.",
            "recommendation": "Verify all leadership-reserved decisions are covered.",
        })
    if "LEADERSHIP APPROVAL" not in str(reserved.get("status", "")).upper():
        failures.append({
            "target": "Reserved Matters",
            "rule": "RESERVED_STATUS",
            "reason": "Reserved matters not marked as subject to leadership approval.",
            "corrective_action": "Mark reserved matters as SUBJECT TO LEADERSHIP APPROVAL.",
        })

    # Check no fabricated monetary thresholds
    for t in fin_data.get("thresholds", []):
        val_str = str(t.get("monetary_value", ""))
        if CURRENCY_RE.search(val_str):
            failures.append({
                "target": t.get("id", "?"),
                "rule": "NO_FABRICATED_THRESHOLDS",
                "reason": f"Threshold {t.get('id')} contains fabricated monetary figure: {val_str}",
                "corrective_action": "Replace with TO BE DETERMINED AND APPROVED BY JPAIS LEADERSHIP.",
            })

    # Check DoA matrix records
    doa_count = 0
    for sec in doa_data.get("sections", []):
        for item in sec.get("items", []):
            doa_count += 1
            if not str(item.get("evidence_required", "")).strip():
                failures.append({
                    "target": item.get("authority_id", "?"),
                    "rule": "APPROVAL_EVIDENCE",
                    "reason": "Missing evidence_required in DoA Matrix.",
                    "corrective_action": "Specify required documentary evidence.",
                })

    status = "FAIL" if failures else ("PASS WITH OBSERVATIONS" if observations else "PASS")
    return {
        "validator": "validate_delegation.py",
        "status": status,
        "categories_checked": len(categories),
        "doa_items_checked": doa_count,
        "failure_count": len(failures),
        "observation_count": len(observations),
        "failures": failures,
        "observations": observations,
    }


def main(argv: list[str] | None = None) -> int:
    base = pathlib.Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Validate JPAIS Delegation of Authority.")
    parser.add_argument("--auth", default=str(base / "07_AUTOMATION/config/authority_categories.yaml"))
    parser.add_argument("--doa", default=str(base / "07_AUTOMATION/config/doa_matrix.yaml"))
    parser.add_argument("--fin", default=str(base / "07_AUTOMATION/config/financial_governance.yaml"))
    parser.add_argument("--out", default=str(base / "09_REPORTS/validation/delegation_validation.json"))
    args = parser.parse_args(argv)

    result = validate_delegation(pathlib.Path(args.auth), pathlib.Path(args.doa), pathlib.Path(args.fin))
    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Delegation Validation: {result['status']} (categories={result['categories_checked']}, doa={result['doa_items_checked']}, failures={result['failure_count']})")
    return 1 if result["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
