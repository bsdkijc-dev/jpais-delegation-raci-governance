#!/usr/bin/env python3
"""Generate JPAIS Interdepartmental Escalation Register (CSV, JSON, Markdown)."""

from __future__ import annotations

import argparse
import csv
import json
import pathlib
import sys
import yaml


def generate_escalation(config_path: pathlib.Path, out_dir: pathlib.Path) -> int:
    with config_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    scenarios = data.get("escalation_scenarios", [])
    out_dir.mkdir(parents=True, exist_ok=True)

    csv_path = out_dir / "escalation_register_v1.0.csv"
    json_path = out_dir / "escalation_register_v1.0.json"
    md_path = out_dir / "escalation_register_v1.0.md"

    fields = [
        "id", "scenario", "trigger", "initial_responsible", "immediate_containment",
        "required_notification", "reviewing_authority", "decision_authority",
        "corrective_action", "closure_criteria", "documentation_required",
    ]
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(scenarios)

    json_path.write_text(json.dumps({"version": "1.0", "status": "PROPOSED", "count": len(scenarios), "scenarios": scenarios}, indent=2), encoding="utf-8")

    lines = [
        "# JPAIS Interdepartmental Escalation Register v1.0",
        "",
        f"Status: `{data.get('status', 'PROPOSED')}` | Scenarios: **{len(scenarios)}**",
        "",
        f"> {data.get('statutory_deadline_note', '')}",
        "",
        "| ID | Scenario | Trigger | Initial Responsible | Decision Authority | Closure Criteria |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]
    for s in scenarios:
        lines.append(f"| {s['id']} | {s['scenario']} | {s['trigger']} | {s['initial_responsible']} | {s['decision_authority']} | {s['closure_criteria']} |")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Generated Escalation Register ({len(scenarios)} scenarios): {csv_path}")
    return 0


def main(argv: list[str] | None = None) -> int:
    base = pathlib.Path(__file__).resolve().parents[2]
    parser = argparse.ArgumentParser(description="Generate Escalation Register.")
    parser.add_argument("--config", default=str(base / "07_AUTOMATION/config/escalation_protocols.yaml"))
    parser.add_argument("--out", default=str(base / "05_ESCALATION/escalation_matrix"))
    args = parser.parse_args(argv)
    return generate_escalation(pathlib.Path(args.config), pathlib.Path(args.out))


if __name__ == "__main__":
    sys.exit(main())
