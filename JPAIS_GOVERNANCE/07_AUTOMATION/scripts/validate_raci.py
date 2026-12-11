#!/usr/bin/env python3
"""Rule-based RACI Validation Engine (Section 11.1)."""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import yaml

VALID_AUTHORITIES = {"Level 1", "D01", "D02", "D03", "D04", "D05", "D06", "D07", "D08", "D09", "D10"}


def validate_raci(config_path: pathlib.Path) -> dict:
    with config_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    processes = data.get("processes", [])
    failures = []
    observations = []

    if len(processes) != 88:
        observations.append({
            "rule": "PROCESS_COUNT",
            "detail": f"Expected 88 processes, found {len(processes)}",
            "recommendation": "Verify alignment with JPAIS Integrated Business Process Catalogue v1.0.",
        })

    seen_ids = set()
    for p in processes:
        pid = p.get("id", "UNKNOWN")
        if pid in seen_ids:
            failures.append({
                "process_id": pid,
                "rule": "UNIQUE_PROCESS_ID",
                "reason": f"Duplicate process ID {pid}",
                "corrective_action": "Assign a unique Process ID.",
            })
        seen_ids.add(pid)

        # 1. Exactly one Accountable (A)
        a_val = p.get("A")
        if not a_val or isinstance(a_val, list) or "," in str(a_val):
            failures.append({
                "process_id": pid,
                "rule": "SINGLE_ACCOUNTABLE",
                "reason": f"Process {pid} does not have exactly one Accountable (A): {a_val!r}",
                "corrective_action": "Assign exactly one Accountable authority.",
            })
        elif a_val not in VALID_AUTHORITIES:
            failures.append({
                "process_id": pid,
                "rule": "VERIFIED_AUTHORITY",
                "reason": f"Accountable '{a_val}' is not a recognised authority tier/division.",
                "corrective_action": "Map A to Level 1 or D01-D10.",
            })

        # 2. Operational process has at least one R
        r_vals = p.get("R", [])
        if p.get("operational", True) and (not isinstance(r_vals, list) or len(r_vals) == 0):
            failures.append({
                "process_id": pid,
                "rule": "AT_LEAST_ONE_R",
                "reason": f"Operational process {pid} has no Responsible (R) division.",
                "corrective_action": "Assign at least one Responsible division.",
            })

        # 3. Defined owner
        if not p.get("owner") or p.get("owner") not in VALID_AUTHORITIES:
            failures.append({
                "process_id": pid,
                "rule": "DEFINED_OWNER",
                "reason": f"Process {pid} has undefined or invalid owner: {p.get('owner')!r}",
                "corrective_action": "Assign a valid Process Owner (D01-D10).",
            })

        # 4. Escalation route defined
        if not str(p.get("escalation", "")).strip():
            failures.append({
                "process_id": pid,
                "rule": "ESCALATION_ROUTE",
                "reason": f"Process {pid} lacks an escalation pathway.",
                "corrective_action": "Define an escalation pathway.",
            })

        # 5. Oversight independence check (D10 should not execute operational non-J processes)
        if p.get("domain") != "J" and "D10" in r_vals and p.get("domain") != "G":
            observations.append({
                "process_id": pid,
                "rule": "OVERSIGHT_INDEPENDENCE",
                "detail": f"D10 is Responsible (R) in non-oversight process {pid}.",
                "recommendation": "Ensure D10 serves only as C/I/Audit rather than operational executor.",
            })

        # 6. Small-org multi-hatting / conflict note check
        if not p.get("conflict_note"):
            observations.append({
                "process_id": pid,
                "rule": "CONFLICT_NOTE_COVERAGE",
                "detail": f"Process {pid} has no documented compensating control note.",
                "recommendation": "Record small-organisation compensating control.",
            })

    status = "FAIL" if failures else ("PASS WITH OBSERVATIONS" if observations else "PASS")
    return {
        "validator": "validate_raci.py",
        "status": status,
        "total_processes": len(processes),
        "failure_count": len(failures),
        "observation_count": len(observations),
        "failures": failures,
        "observations": observations,
    }


def main(argv: list[str] | None = None) -> int:
    base = pathlib.Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Validate JPAIS RACI Matrix.")
    parser.add_argument("--config", default=str(base / "07_AUTOMATION/config/raci_88.yaml"))
    parser.add_argument("--out", default=str(base / "03_RACI_GOVERNANCE/validation_reports/raci_validation.json"))
    args = parser.parse_args(argv)

    result = validate_raci(pathlib.Path(args.config))
    out_path = pathlib.Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"RACI Validation: {result['status']} (processes={result['total_processes']}, failures={result['failure_count']}, observations={result['observation_count']})")
    return 1 if result["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
