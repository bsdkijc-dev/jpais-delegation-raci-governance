# JPAIS Delegation of Authority & RACI Governance Package v1.0

**Agent ID:** JPAIS-GAA02 | **Version:** 1.0 | **Status:** `PROPOSED` (Subject to JPAIS Leadership Approval)
**Operating Principle:** Human-in-Command, Evidence-Based Governance, Separation of Duties, Zero-Additional-Cost-First.

## Directory Structure

- `01_ORGANISATION_CHARTER/` — Provisional Functional Model (`D01–D10`) & charter alignment notes
- `02_DELEGATION_OF_AUTHORITY/` — Framework, 10-section DoA Matrix (`CSV`, `JSON`, `MD`), `THRESHOLD-01..05` placeholders, Reserved Matters (`RM-01..RM-10`)
- `03_RACI_GOVERNANCE/` — 88-process RACI Master (`A01–J10`), per-domain CSVs, and validation reports
- `04_DECISION_RIGHTS/` — Decision Rights Matrix & Decision Boundary Register
- `05_ESCALATION/` — 11 Interdepartmental Escalation Scenarios (`ESC-01..ESC-11`)
- `06_ACCOUNTABILITY_CONTROLS/` — Governance Control Register (`CTL-01..CTL-11`) & Role Conflict Report
- `07_AUTOMATION/` — YAML configs, JSON schemas, SQLite DB (`jpais_governance.db`), 10 Python scripts, and `pytest` suite
- `08_WORKFLOWS/` — Mermaid diagrams for the 14-stage financial workflow and escalation pathways
- `09_REPORTS/` — Consolidated validation reports, Information Gap Register, and 7-Phase Implementation Roadmap

## Installation & Execution (Zero-Additional-Cost Local Python)

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pyyaml openpyxl pytest pypdfium2 python-docx
python3 07_AUTOMATION/scripts/run_all_validations.py
python3 07_AUTOMATION/scripts/export_governance_workbook.py
```
