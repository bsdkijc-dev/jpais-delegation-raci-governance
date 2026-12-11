#!/usr/bin/env python3
"""Generate JPAIS 88-Process RACI Matrix (CSV, JSON, Markdown, and domain sheets)."""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
import yaml

DIVISIONS = ["D01", "D02", "D03", "D04", "D05", "D06", "D07", "D08", "D09", "D10"]


def load_raci_config(config_path: pathlib.Path) -> dict:
    with config_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict) or "processes" not in data:
        raise ValueError("Invalid RACI config: missing 'processes'")
    return data


def build_raci_rows(data: dict) -> list[dict]:
    rows = []
    for p in data["processes"]:
        row = {
            "process_id": p["id"],
            "domain": p["domain"],
            "process_name": p["name"],
            "process_owner": p["owner"],
            "responsible_R": ", ".join(p.get("R", [])),
            "accountable_A": p.get("A", ""),
            "consulted_C": ", ".join(p.get("C", [])),
            "informed_I": ", ".join(p.get("I", [])),
            "approval_gate": p.get("gate", ""),
            "required_evidence": p.get("evidence", ""),
            "escalation_pathway": p.get("escalation", ""),
            "conflict_compensating_control": p.get("conflict_note", ""),
        }
        for d in DIVISIONS:
            roles = []
            if d in p.get("R", []):
                roles.append("R")
            if p.get("A") == d:
                roles.append("A")
            if d in p.get("C", []):
                roles.append("C")
            if d in p.get("I", []):
                roles.append("I")
            row[d] = "/".join(roles) if roles else "-"
        rows.append(row)
    return rows


def export_raci(data: dict, rows: list[dict], master_dir: pathlib.Path, domain_dir: pathlib.Path) -> dict[str, str]:
    master_dir.mkdir(parents=True, exist_ok=True)
    domain_dir.mkdir(parents=True, exist_ok=True)

    csv_path = master_dir / "raci_master_v1.0.csv"
    json_path = master_dir / "raci_master_v1.0.json"
    md_path = master_dir / "raci_master_v1.0.md"

    fieldnames = [
        "process_id", "domain", "process_name", "process_owner",
        "responsible_R", "accountable_A", "consulted_C", "informed_I",
        *DIVISIONS,
        "approval_gate", "required_evidence", "escalation_pathway", "conflict_compensating_control",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    with json_path.open("w", encoding="utf-8") as fh:
        json.dump({
            "version": "1.0",
            "status": data.get("status", "PROPOSED"),
            "process_count": len(rows),
            "processes": rows,
        }, fh, indent=2)

    md_lines = [
        "# JPAIS Responsibility Assignment Matrix (RACI) v1.0",
        "",
        f"Status: `{data.get('status', 'PROPOSED')}` | Total Processes: **{len(rows)}**",
        "",
        f"> Note: {data.get('catalogue_note', '')}",
        "",
        "| ID | Domain | Process Name | Owner | R | A | C | I | Approval Gate | Escalation |",
        "| :--- | :---: | :--- | :---: | :--- | :---: | :--- | :--- | :--- | :--- |",
    ]
    for r in rows:
        md_lines.append(
            f"| {r['process_id']} | {r['domain']} | {r['process_name']} | {r['process_owner']} | "
            f"{r['responsible_R']} | {r['accountable_A']} | {r['consulted_C']} | {r['informed_I']} | "
            f"{r['approval_gate']} | {r['escalation_pathway']} |"
        )
    md_path.write_text("\n".join(md_lines) + "\n", encoding="utf-8")

    # Export per-domain CSVs
    by_domain: dict[str, list[dict]] = {}
    for r in rows:
        by_domain.setdefault(r["domain"], []).append(r)
    for dom, dom_rows in by_domain.items():
        dom_csv = domain_dir / f"raci_domain_{dom}.csv"
        with dom_csv.open("w", encoding="utf-8", newline="") as fh:
            writer = csv.DictWriter(fh, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(dom_rows)

    return {"csv": str(csv_path), "json": str(json_path), "md": str(md_path)}


def main(argv: list[str] | None = None) -> int:
    base = pathlib.Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Generate JPAIS 88-Process RACI Matrix.")
    parser.add_argument("--config", default=str(base / "07_AUTOMATION/config/raci_88.yaml"))
    parser.add_argument("--master-dir", default=str(base / "03_RACI_GOVERNANCE/raci_master"))
    parser.add_argument("--domain-dir", default=str(base / "03_RACI_GOVERNANCE/process_assignments"))
    args = parser.parse_args(argv)

    data = load_raci_config(pathlib.Path(args.config))
    rows = build_raci_rows(data)
    outputs = export_raci(data, rows, pathlib.Path(args.master_dir), pathlib.Path(args.domain_dir))
    print(f"Generated RACI Matrix ({len(rows)} processes): {outputs['csv']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
