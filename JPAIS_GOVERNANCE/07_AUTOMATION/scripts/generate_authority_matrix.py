#!/usr/bin/env python3
"""Generate JPAIS Delegation of Authority Matrix (CSV, JSON, Markdown)."""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
import yaml

REQUIRED_FIELDS = [
    "authority_id",
    "category",
    "decision",
    "initiating_function",
    "reviewing_function",
    "recommending_authority",
    "approving_authority",
    "executing_function",
    "oversight_function",
    "delegation_level",
    "financial_implication",
    "approval_condition",
    "escalation_trigger",
    "evidence_required",
    "status",
]


def load_doa_config(config_path: pathlib.Path) -> dict:
    with config_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    if not isinstance(data, dict) or "sections" not in data:
        raise ValueError("Invalid DoA config: missing 'sections' key")
    return data


def flatten_doa_records(data: dict) -> list[dict]:
    records = []
    for sec in data["sections"]:
        sec_name = sec["section_name"]
        for item in sec["items"]:
            for field in REQUIRED_FIELDS:
                if field not in item or not str(item[field]).strip():
                    raise ValueError(f"Missing required field '{field}' in {item.get('authority_id', '?')}")
            rec = {"section": sec_name, **item}
            records.append(rec)
    return records


def export_outputs(records: list[dict], out_dir: pathlib.Path) -> dict[str, str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / "doa_matrix_v1.0.csv"
    json_path = out_dir / "doa_matrix_v1.0.json"
    md_path = out_dir / "doa_matrix_v1.0.md"

    fieldnames = ["section", *REQUIRED_FIELDS]
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)

    with json_path.open("w", encoding="utf-8") as fh:
        json.dump({"version": "1.0", "status": "PROPOSED", "count": len(records), "records": records}, fh, indent=2)

    lines = [
        "# JPAIS Delegation of Authority Matrix v1.0",
        "",
        "Status: `PROPOSED` (Subject to Leadership Approval)",
        "",
    ]
    current_sec = None
    for r in records:
        if r["section"] != current_sec:
            current_sec = r["section"]
            lines.extend([
                f"## {current_sec}",
                "",
                "| Authority ID | Category | Decision / Activity | Initiating | Reviewing | Recommending | Approving | Executing | Oversight | Level | Financial | Status |",
                "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            ])
        lines.append(
            f"| {r['authority_id']} | {r['category']} | {r['decision']} | {r['initiating_function']} | "
            f"{r['reviewing_function']} | {r['recommending_authority']} | {r['approving_authority']} | "
            f"{r['executing_function']} | {r['oversight_function']} | {r['delegation_level']} | "
            f"{r['financial_implication']} | {r['status']} |"
        )
    lines.append("")
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return {"csv": str(csv_path), "json": str(json_path), "md": str(md_path)}


def main(argv: list[str] | None = None) -> int:
    base = pathlib.Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Generate JPAIS DoA Matrix outputs.")
    parser.add_argument("--config", default=str(base / "07_AUTOMATION/config/doa_matrix.yaml"))
    parser.add_argument("--out", default=str(base / "02_DELEGATION_OF_AUTHORITY/authority_matrix"))
    args = parser.parse_args(argv)

    data = load_doa_config(pathlib.Path(args.config))
    records = flatten_doa_records(data)
    outputs = export_outputs(records, pathlib.Path(args.out))
    print(f"Generated DoA Matrix ({len(records)} records): {outputs['csv']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
