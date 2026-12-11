#!/usr/bin/env python3
"""Detect incompatible role combinations and small-organisation multi-hatting conflicts."""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
import yaml

INCOMPATIBLE_PAIRS = [
    ("D03", "D10", "Financial Verification vs. Independent Audit"),
    ("D08", "D10", "Procurement Execution vs. Independent Audit"),
    ("D05", "D10", "Technical/AI Engineering vs. Independent Safety Audit"),
    ("D06", "D10", "Data Stewardship vs. Data Compliance Audit"),
]


def detect_conflicts(raci_path: pathlib.Path, out_dir: pathlib.Path) -> dict:
    with raci_path.open("r", encoding="utf-8") as fh:
        raci_data = yaml.safe_load(fh)

    processes = raci_data.get("processes", [])
    findings = []

    for p in processes:
        pid = p["id"]
        r_set = set(p.get("R", []))
        a_val = p.get("A", "")
        c_set = set(p.get("C", []))

        # Check incompatible roles within same process
        for div1, div2, desc in INCOMPATIBLE_PAIRS:
            if (div1 in r_set and div2 in r_set) or (a_val == div1 and div2 in r_set) or (a_val == div2 and div1 in r_set):
                findings.append({
                    "process_id": pid,
                    "conflict_type": "INCOMPATIBLE_ROLE_IN_PROCESS",
                    "divisions": f"{div1} / {div2}",
                    "description": desc,
                    "compensating_control": p.get("conflict_note", "Require D10 independent review"),
                    "severity": "HIGH",
                })

        # Flag solo-founder / small-org multi-hatting where Level 1 is A and R is D01-D09
        if a_val == "Level 1" and r_set:
            findings.append({
                "process_id": pid,
                "conflict_type": "SMALL_ORG_MULTI_HATTING",
                "divisions": f"{', '.join(sorted(r_set))} -> Level 1",
                "description": "In solo-founder mode, operational executor and Level 1 approver may be the same individual.",
                "compensating_control": p.get("conflict_note", "Dual-stage checklist + immutable audit log"),
                "severity": "OBSERVATION",
            })

    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "role_conflicts_report.json"
    csv_path = out_dir / "role_conflicts_report.csv"
    md_path = out_dir / "role_conflicts_report.md"

    high_count = sum(1 for f in findings if f["severity"] == "HIGH")
    obs_count = sum(1 for f in findings if f["severity"] == "OBSERVATION")
    report = {
        "status": "FAIL" if high_count > 0 else ("PASS WITH OBSERVATIONS" if obs_count > 0 else "PASS"),
        "high_severity_conflicts": high_count,
        "small_org_observations": obs_count,
        "findings": findings,
    }
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["process_id", "conflict_type", "divisions", "description", "compensating_control", "severity"])
        writer.writeheader()
        writer.writerows(findings)

    md_lines = [
        "# JPAIS Role Conflict & Compensating Control Report v1.0",
        "",
        f"Status: `{report['status']}` | High-Severity Conflicts: **{high_count}** | Small-Org Multi-Hatting Observations: **{obs_count}**",
        "",
        "| Process ID | Type | Divisions | Severity | Compensating Control |",
        "| :--- | :--- | :--- | :---: | :--- |",
    ]
    for f in findings:
        md_lines.append(f"| {f['process_id']} | {f['conflict_type']} | {f['divisions']} | {f['severity']} | {f['compensating_control']} |")
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    base = pathlib.Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Detect RACI role conflicts.")
    parser.add_argument("--raci", default=str(base / "07_AUTOMATION/config/raci_88.yaml"))
    parser.add_argument("--out", default=str(base / "06_ACCOUNTABILITY_CONTROLS/conflict_of_interest"))
    args = parser.parse_args(argv)

    rep = detect_conflicts(pathlib.Path(args.raci), pathlib.Path(args.out))
    print(f"Role Conflict Detection: {rep['status']} (high={rep['high_severity_conflicts']}, observations={rep['small_org_observations']})")
    return 1 if rep["status"] == "FAIL" else 0


if __name__ == "__main__":
    sys.exit(main())
