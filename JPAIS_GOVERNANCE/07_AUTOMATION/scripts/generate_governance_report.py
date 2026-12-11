#!/usr/bin/env python3
"""Generate consolidated JPAIS Governance Validation Report and populate SQLite DB."""

from __future__ import annotations

import argparse
import json
import pathlib
import sqlite3
import sys
import yaml


def populate_sqlite(base: pathlib.Path, db_path: pathlib.Path) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(str(db_path))
    cur = conn.cursor()
    cur.executescript("""
        CREATE TABLE divisions (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            mandate TEXT NOT NULL,
            status TEXT NOT NULL
        );
        CREATE TABLE raci_processes (
            process_id TEXT PRIMARY KEY,
            domain TEXT NOT NULL,
            process_name TEXT NOT NULL,
            owner TEXT NOT NULL,
            responsible_r TEXT NOT NULL,
            accountable_a TEXT NOT NULL,
            approval_gate TEXT NOT NULL,
            escalation_pathway TEXT NOT NULL
        );
        CREATE TABLE doa_decisions (
            authority_id TEXT PRIMARY KEY,
            section TEXT NOT NULL,
            category TEXT NOT NULL,
            decision TEXT NOT NULL,
            approving_authority TEXT NOT NULL,
            delegation_level TEXT NOT NULL,
            status TEXT NOT NULL
        );
        CREATE TABLE controls (
            control_id TEXT PRIMARY KEY,
            process_id TEXT NOT NULL,
            governance_risk TEXT NOT NULL,
            control_owner TEXT NOT NULL,
            review_authority TEXT NOT NULL,
            residual_risk TEXT NOT NULL,
            approval_status TEXT NOT NULL
        );
    """)

    div_data = yaml.safe_load((base / "07_AUTOMATION/config/divisions.yaml").read_text(encoding="utf-8"))
    for d in div_data.get("divisions", []):
        cur.execute("INSERT INTO divisions VALUES (?, ?, ?, ?)", (d["id"], d["name"], d["mandate"], "PROPOSED"))

    raci_data = yaml.safe_load((base / "07_AUTOMATION/config/raci_88.yaml").read_text(encoding="utf-8"))
    for p in raci_data.get("processes", []):
        cur.execute(
            "INSERT INTO raci_processes VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (p["id"], p["domain"], p["name"], p["owner"], ", ".join(p["R"]), p["A"], p["gate"], p["escalation"]),
        )

    doa_data = yaml.safe_load((base / "07_AUTOMATION/config/doa_matrix.yaml").read_text(encoding="utf-8"))
    for sec in doa_data.get("sections", []):
        for item in sec.get("items", []):
            cur.execute(
                "INSERT INTO doa_decisions VALUES (?, ?, ?, ?, ?, ?, ?)",
                (item["authority_id"], sec["section_name"], item["category"], item["decision"], item["approving_authority"], item["delegation_level"], item["status"]),
            )

    ctl_data = yaml.safe_load((base / "07_AUTOMATION/config/control_register.yaml").read_text(encoding="utf-8"))
    for c in ctl_data.get("controls", []):
        cur.execute(
            "INSERT INTO controls VALUES (?, ?, ?, ?, ?, ?, ?)",
            (c["control_id"], c["process_id"], c["governance_risk"], c["control_owner"], c["review_authority"], c["residual_risk"], c["approval_status"]),
        )

    conn.commit()
    conn.close()


def generate_report(base: pathlib.Path) -> int:
    raci_val = json.loads((base / "03_RACI_GOVERNANCE/validation_reports/raci_validation.json").read_text(encoding="utf-8"))
    del_val = json.loads((base / "09_REPORTS/validation/delegation_validation.json").read_text(encoding="utf-8"))
    fin_val = json.loads((base / "09_REPORTS/validation/financial_validation.json").read_text(encoding="utf-8"))
    coi_val = json.loads((base / "06_ACCOUNTABILITY_CONTROLS/conflict_of_interest/role_conflicts_report.json").read_text(encoding="utf-8"))

    db_path = base / "07_AUTOMATION/jpais_governance.db"
    populate_sqlite(base, db_path)

    statuses = [raci_val["status"], del_val["status"], fin_val["status"], coi_val["status"]]
    overall = "FAIL" if "FAIL" in statuses else ("PASS WITH OBSERVATIONS" if "PASS WITH OBSERVATIONS" in statuses else "PASS")

    summary = {
        "overall_status": overall,
        "sqlite_database": str(db_path),
        "validators": {
            "raci": raci_val["status"],
            "delegation": del_val["status"],
            "financial_controls": fin_val["status"],
            "role_conflicts": coi_val["status"],
        },
        "metrics": {
            "total_raci_processes": raci_val["total_processes"],
            "doa_decisions": del_val["doa_items_checked"],
            "financial_stages": fin_val["stages_checked"],
            "thresholds": fin_val["thresholds_checked"],
            "high_severity_conflicts": coi_val["high_severity_conflicts"],
            "small_org_observations": coi_val["small_org_observations"],
        },
    }

    out_dir = base / "09_REPORTS/validation"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "consolidated_validation.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md = [
        "# JPAIS Delegation & RACI Validation Report v1.0",
        "",
        f"Overall Validation Result: **{overall}**",
        "",
        "| Validation Module | Status | Key Metric |",
        "| :--- | :---: | :--- |",
        f"| RACI Matrix (`validate_raci.py`) | {raci_val['status']} | {raci_val['total_processes']} processes, {raci_val['failure_count']} failures |",
        f"| Delegation of Authority (`validate_delegation.py`) | {del_val['status']} | {del_val['categories_checked']} categories, {del_val['doa_items_checked']} DoA items, {del_val['failure_count']} failures |",
        f"| Financial Controls (`validate_financial_controls.py`) | {fin_val['status']} | {fin_val['stages_checked']} stages, {fin_val['thresholds_checked']} thresholds, {fin_val['failure_count']} failures |",
        f"| Role Conflicts (`detect_role_conflicts.py`) | {coi_val['status']} | {coi_val['high_severity_conflicts']} high conflicts, {coi_val['small_org_observations']} small-org observations |",
        "",
        "## Observations",
        "- Small-organisation / solo-founder multi-hatting applies where Level 1 Leadership also executes functional roles; mitigated via dual-stage verification checklists and immutable audit logs.",
        "- All financial thresholds (`THRESHOLD-01` to `THRESHOLD-05`) remain symbolic placeholders (`TO BE DETERMINED BY JPAIS LEADERSHIP`).",
    ]
    (out_dir / "validation_summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Consolidated Governance Report: {overall} (SQLite DB: {db_path})")
    return 1 if overall == "FAIL" else 0


def main(argv: list[str] | None = None) -> int:
    base = pathlib.Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Generate consolidated governance report.")
    parser.add_argument("--base", default=str(base))
    args = parser.parse_args(argv)
    return generate_report(pathlib.Path(args.base))


if __name__ == "__main__":
    sys.exit(main())
