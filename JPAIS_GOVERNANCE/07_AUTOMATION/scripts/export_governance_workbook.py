#!/usr/bin/env python3
"""Export JPAIS Governance Master Workbook (.xlsx) with formulas, KPI cards, and chart."""

from __future__ import annotations

import argparse
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import openpyxl
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import range_boundaries
import pypdfium2 as pdfium
import yaml

PRIMARY = "1E3A5F"
ACCENT = "2B5B84"
ALT_ROW = "F4F6F9"
BORDER_CLR = "CBD5E1"
PASS_FILL = "D1E7DD"
WARN_FILL = "FFF3CD"


def style_merged_range(ws, cell_range: str, font=None, fill=None, alignment=None) -> None:
    min_col, min_row, max_col, max_row = range_boundaries(cell_range)
    for row in ws.iter_rows(min_row=min_row, max_row=max_row, min_col=min_col, max_col=max_col):
        for cell in row:
            if font:
                cell.font = font
            if fill:
                cell.fill = fill
            if alignment:
                cell.alignment = alignment


def add_table_sheet(wb: openpyxl.Workbook, title: str, banner_title: str, headers: list[str], rows: list[list], center_cols: set[int] | None = None, wrap_cols: set[int] | None = None) -> openpyxl.worksheet.worksheet.Worksheet:
    ws = wb.create_sheet(title=title)
    ws.views.sheetView[0].showGridLines = True
    ws.page_setup.orientation = "landscape"
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    max_col = len(headers)
    last_col_letter = get_column_letter(max_col)
    ws.merge_cells(f"A1:{last_col_letter}1")
    ws["A1"].value = banner_title
    style_merged_range(
        ws, f"A1:{last_col_letter}1",
        font=Font(name="Calibri", size=14, bold=True, color="FFFFFF"),
        fill=PatternFill("solid", fgColor=PRIMARY),
        alignment=Alignment(horizontal="left", vertical="center", indent=1),
    )
    ws.row_dimensions[1].height = 28

    header_fill = PatternFill("solid", fgColor=ACCENT)
    header_font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    thin = Border(
        left=Side(style="thin", color=BORDER_CLR),
        right=Side(style="thin", color=BORDER_CLR),
        top=Side(style="thin", color=BORDER_CLR),
        bottom=Side(style="thin", color=BORDER_CLR),
    )
    alt_fill = PatternFill("solid", fgColor=ALT_ROW)
    center_cols = center_cols or set()
    wrap_cols = wrap_cols or set()

    for c_idx, h in enumerate(headers, start=1):
        c = ws.cell(row=2, column=c_idx, value=h)
        c.fill = header_fill
        c.font = header_font
        c.border = thin
        c.alignment = Alignment(horizontal="center" if c_idx in center_cols else "left", vertical="center", wrap_text=True)
    ws.row_dimensions[2].height = 24
    ws.freeze_panes = "A3"

    for r_offset, row_vals in enumerate(rows, start=3):
        for c_idx, val in enumerate(row_vals, start=1):
            c = ws.cell(row=r_offset, column=c_idx, value=val)
            c.font = Font(name="Calibri", size=10, color="1F2933")
            c.border = thin
            if r_offset % 2 == 0:
                c.fill = alt_fill
            horiz = "center" if c_idx in center_cols else ("right" if isinstance(val, (int, float)) else "left")
            c.alignment = Alignment(horizontal=horiz, vertical="top", wrap_text=(c_idx in wrap_cols or len(str(val or "")) > 28))

    # Auto-fit column widths (skipping merged row 1)
    col_widths = {}
    for col_idx in range(1, max_col + 1):
        col_letter = get_column_letter(col_idx)
        max_len = len(str(headers[col_idx - 1]))
        for r_idx in range(3, len(rows) + 3):
            v = str(ws.cell(row=r_idx, column=col_idx).value or "")
            if not v.startswith("="):
                max_len = max(max_len, min(len(v), 42))
        w = min(max(max_len + 4, 11), 42)
        col_widths[col_idx] = w
        ws.column_dimensions[col_letter].width = w

    # Set dynamic row heights so wrapped text is never vertically clipped
    import math
    for r_idx in range(3, len(rows) + 3):
        max_lines = 1
        for col_idx in range(1, max_col + 1):
            v = str(ws.cell(row=r_idx, column=col_idx).value or "")
            if v:
                eff_w = max(col_widths[col_idx] - 3, 8)
                lines = sum(max(1, math.ceil(len(part) / eff_w)) for part in v.splitlines())
                max_lines = max(max_lines, lines)
        ws.row_dimensions[r_idx].height = max(20, max_lines * 14 + 8)
    return ws


def build_workbook(base: pathlib.Path, out_path: pathlib.Path) -> pathlib.Path:
    divs = yaml.safe_load((base / "07_AUTOMATION/config/divisions.yaml").read_text(encoding="utf-8"))["divisions"]
    doa_secs = yaml.safe_load((base / "07_AUTOMATION/config/doa_matrix.yaml").read_text(encoding="utf-8"))["sections"]
    raci_cfg = yaml.safe_load((base / "07_AUTOMATION/config/raci_88.yaml").read_text(encoding="utf-8"))
    fin_cfg = yaml.safe_load((base / "07_AUTOMATION/config/financial_governance.yaml").read_text(encoding="utf-8"))
    dr_cfg = yaml.safe_load((base / "07_AUTOMATION/config/decision_rights.yaml").read_text(encoding="utf-8"))
    esc_cfg = yaml.safe_load((base / "07_AUTOMATION/config/escalation_protocols.yaml").read_text(encoding="utf-8"))
    ctl_cfg = yaml.safe_load((base / "07_AUTOMATION/config/control_register.yaml").read_text(encoding="utf-8"))
    gap_cfg = yaml.safe_load((base / "07_AUTOMATION/config/information_gaps.yaml").read_text(encoding="utf-8"))

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Executive_Dashboard"
    ws.views.sheetView[0].showGridLines = True
    ws.page_setup.orientation = "landscape"
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    # Title banner A1:J1
    ws.merge_cells("A1:J1")
    ws["A1"].value = "JPAIS DELEGATION OF AUTHORITY & RACI GOVERNANCE MASTER WORKBOOK v1.0"
    style_merged_range(
        ws, "A1:J1",
        font=Font(name="Calibri", size=16, bold=True, color="FFFFFF"),
        fill=PatternFill("solid", fgColor=PRIMARY),
        alignment=Alignment(horizontal="left", vertical="center", indent=1),
    )
    ws.row_dimensions[1].height = 32

    ws.merge_cells("A2:J2")
    ws["A2"].value = "Status: PROPOSED (Subject to JPAIS Leadership Approval) | Zero-Additional-Cost-First | Human-in-Command"
    style_merged_range(
        ws, "A2:J2",
        font=Font(name="Calibri", size=10, italic=True, color="1F2933"),
        fill=PatternFill("solid", fgColor=ALT_ROW),
        alignment=Alignment(horizontal="left", vertical="center", indent=1),
    )
    ws.row_dimensions[2].height = 20

    # KPI Cards across A:J (5 cards x 2 cols each)
    kpis = [
        ("A4:B4", "Total RACI Processes", "A5:B5", "=COUNTA(RACI_Matrix_88!A3:A90)", "A6:B6", "Domains A-J"),
        ("C4:D4", "DoA Matrix Decisions", "C5:D5", "=COUNTA(DoA_Matrix!A3:A40)", "C6:D6", "10 Authority Sections"),
        ("E4:F4", "Level 1 Reserved A", "E5:F5", '=COUNTIF(RACI_Matrix_88!F3:F90,"Level 1")', "E6:F6", "Leadership Accountable"),
        ("G4:H4", "Governance Controls", "G5:H5", "=COUNTA(Control_Register!A3:A20)", "G6:H6", "All Risks Covered"),
        ("I4:J4", "Leadership Gates Open", "I5:J5", "=COUNTA(Gap_and_Leadership_Gates!A12:A25)", "I6:J6", "Pending Human Sign-Off"),
    ]
    kpi_h_font = Font(name="Calibri", size=9, bold=True, color="FFFFFF")
    kpi_h_fill = PatternFill("solid", fgColor=PRIMARY)
    kpi_v_font = Font(name="Calibri", size=16, bold=True, color=PRIMARY)
    kpi_s_font = Font(name="Calibri", size=9, color="475569")
    center = Alignment(horizontal="center", vertical="center")
    for h_rng, h_txt, v_rng, v_form, s_rng, s_txt in kpis:
        ws.merge_cells(h_rng)
        ws[h_rng.split(":")[0]].value = h_txt
        style_merged_range(ws, h_rng, font=kpi_h_font, fill=kpi_h_fill, alignment=center)
        ws.merge_cells(v_rng)
        ws[v_rng.split(":")[0]].value = v_form
        ws[v_rng.split(":")[0]].number_format = "#,##0"
        style_merged_range(ws, v_rng, font=kpi_v_font, alignment=center)
        ws.merge_cells(s_rng)
        ws[s_rng.split(":")[0]].value = s_txt
        style_merged_range(ws, s_rng, font=kpi_s_font, alignment=center)

    # Domain Summary Table A8:D19
    thin = Border(left=Side(style="thin", color=BORDER_CLR), right=Side(style="thin", color=BORDER_CLR), top=Side(style="thin", color=BORDER_CLR), bottom=Side(style="thin", color=BORDER_CLR))
    dom_headers = ["Domain Code", "Process Domain", "Total Processes", "Level 1 Accountable"]
    for c_idx, h in enumerate(dom_headers, start=1):
        cell = ws.cell(row=8, column=c_idx, value=h)
        cell.fill = PatternFill("solid", fgColor=ACCENT)
        cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        cell.border = thin
        cell.alignment = Alignment(horizontal="center" if c_idx in (1, 3, 4) else "left", vertical="center")
    ws.row_dimensions[8].height = 22

    for idx, dom in enumerate(raci_cfg["domains"], start=9):
        dcode = dom["code"]
        ws.cell(row=idx, column=1, value=dcode).alignment = Alignment(horizontal="center", vertical="center")
        ws.cell(row=idx, column=2, value=dom["name"]).alignment = Alignment(horizontal="left", vertical="center")
        c_cnt = ws.cell(row=idx, column=3, value=f'=COUNTIF(RACI_Matrix_88!$B$3:$B$90,A{idx})')
        c_cnt.number_format = "#,##0"
        c_cnt.alignment = Alignment(horizontal="right", vertical="center")
        c_l1 = ws.cell(row=idx, column=4, value=f'=COUNTIFS(RACI_Matrix_88!$B$3:$B$90,A{idx},RACI_Matrix_88!$F$3:$F$90,"Level 1")')
        c_l1.number_format = "#,##0"
        c_l1.alignment = Alignment(horizontal="right", vertical="center")
        for c_idx in range(1, 5):
            cell = ws.cell(row=idx, column=c_idx)
            cell.font = Font(name="Calibri", size=10)
            cell.border = thin
            if idx % 2 == 0:
                cell.fill = PatternFill("solid", fgColor=ALT_ROW)

    tot_row = 9 + len(raci_cfg["domains"])
    ws.cell(row=tot_row, column=1, value="TOTAL").font = Font(name="Calibri", size=10, bold=True)
    ws.cell(row=tot_row, column=2, value="All 10 Governance Domains").font = Font(name="Calibri", size=10, bold=True)
    ws.cell(row=tot_row, column=3, value=f"=SUM(C9:C{tot_row - 1})").number_format = "#,##0"
    ws.cell(row=tot_row, column=4, value=f"=SUM(D9:D{tot_row - 1})").number_format = "#,##0"
    for c_idx in range(1, 5):
        cell = ws.cell(row=tot_row, column=c_idx)
        cell.font = Font(name="Calibri", size=10, bold=True)
        cell.border = Border(top=Side(style="thin", color=PRIMARY), bottom=Side(style="double", color=PRIMARY))
        if c_idx >= 3:
            cell.alignment = Alignment(horizontal="right", vertical="center")

    # Embedded BarChart anchored at F8 (with E as spacer)
    chart = BarChart()
    chart.type = "col"
    chart.style = 10
    chart.title = "Processes & Level 1 Gates by Domain"
    chart.y_axis.title = "Process Count"
    chart.x_axis.title = "Domain"
    chart.width = 16
    chart.height = 9
    data_ref = Reference(ws, min_col=3, min_row=8, max_col=4, max_row=tot_row - 1)
    cats_ref = Reference(ws, min_col=1, min_row=9, max_row=tot_row - 1)
    chart.add_data(data_ref, titles_from_data=True)
    chart.set_categories(cats_ref)
    ws.add_chart(chart, "F8")

    for col_idx, w in [(1, 14), (2, 34), (3, 18), (4, 20), (5, 4), (6, 16), (7, 16), (8, 16), (9, 16), (10, 16)]:
        ws.column_dimensions[get_column_letter(col_idx)].width = w

    # Sheet 2: DoA Matrix
    doa_headers = [
        "Authority ID", "Section", "Category", "Decision / Activity", "Initiating",
        "Reviewing", "Recommending", "Approving Authority", "Executing",
        "Oversight", "Level", "Financial Implication", "Approval Condition",
        "Escalation Trigger", "Evidence Required", "Status",
    ]
    doa_rows = []
    for sec in doa_secs:
        for item in sec["items"]:
            doa_rows.append([
                item["authority_id"], sec["section_name"], item["category"], item["decision"],
                item["initiating_function"], item["reviewing_function"], item["recommending_authority"],
                item["approving_authority"], item["executing_function"], item["oversight_function"],
                item["delegation_level"], item["financial_implication"], item["approval_condition"],
                item["escalation_trigger"], item["evidence_required"], item["status"],
            ])
    add_table_sheet(wb, "DoA_Matrix", "JPAIS Delegation of Authority Matrix v1.0 (10 Sections)", doa_headers, doa_rows, center_cols={1, 11, 16}, wrap_cols={2, 4, 8, 13, 14, 15})

    # Sheet 3: RACI Matrix 88
    raci_headers = [
        "Process ID", "Domain", "Process Name", "Owner", "Responsible (R)", "Accountable (A)",
        "Consulted (C)", "Informed (I)", "D01", "D02", "D03", "D04", "D05", "D06", "D07", "D08", "D09", "D10",
        "Approval Gate", "Required Evidence", "Escalation Pathway", "Conflict / Compensating Control",
    ]
    raci_rows = []
    divs_list = ["D01", "D02", "D03", "D04", "D05", "D06", "D07", "D08", "D09", "D10"]
    for p in raci_cfg["processes"]:
        div_cells = []
        for d in divs_list:
            roles = []
            if d in p.get("R", []):
                roles.append("R")
            if p.get("A") == d:
                roles.append("A")
            if d in p.get("C", []):
                roles.append("C")
            if d in p.get("I", []):
                roles.append("I")
            div_cells.append("/".join(roles) if roles else "-")
        raci_rows.append([
            p["id"], p["domain"], p["name"], p["owner"], ", ".join(p["R"]), p["A"],
            ", ".join(p["C"]), ", ".join(p["I"]), *div_cells,
            p["gate"], p["evidence"], p["escalation"], p.get("conflict_note", ""),
        ])
    add_table_sheet(wb, "RACI_Matrix_88", "JPAIS Responsibility Assignment Matrix (RACI) v1.0 — 88 Processes", raci_headers, raci_rows, center_cols={1, 2, 4, 6, *range(9, 19)}, wrap_cols={3, 19, 20, 22})

    # Sheet 4: Financial Workflow & Thresholds
    fin_headers = ["Stage #", "Workflow Stage", "Responsible", "Accountable", "Supporting Docs", "Verification", "Decision Criteria", "Rejection / Revision", "Escalation", "Audit Evidence"]
    fin_rows = [[s["stage"], s["name"], s["responsible"], s["accountable"], s["supporting_docs"], s["verification"], s["decision_criteria"], s["rejection_conditions"], s["escalation"], s["audit_evidence"]] for s in fin_cfg["workflow_stages"]]
    ws_fin = add_table_sheet(wb, "Financial_Workflow_Thresholds", "JPAIS Financial Approval Workflow (14 Stages) & Configurable Thresholds", fin_headers, fin_rows, center_cols={1}, wrap_cols={2, 5, 6, 7, 8, 10})
    t_start = len(fin_rows) + 5
    ws_fin.cell(row=t_start - 1, column=1, value="Configurable Financial Authority Thresholds (TO BE DETERMINED BY JPAIS LEADERSHIP)").font = Font(name="Calibri", size=12, bold=True, color=PRIMARY)
    t_headers = ["Threshold ID", "Expenditure Category", "Monetary Value", "Proposed Level", "Required Review", "Approval Authority", "Supporting Docs", "Escalation", "Status"]
    for c_idx, h in enumerate(t_headers, start=1):
        c = ws_fin.cell(row=t_start, column=c_idx, value=h)
        c.fill = PatternFill("solid", fgColor=ACCENT)
        c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    import math
    for idx, t in enumerate(fin_cfg["thresholds"], start=t_start + 1):
        vals = [t["id"], t["category"], t["monetary_value"], t["proposed_level"], t["required_review"], t["approval_authority"], t["supporting_docs"], t["escalation"], t["status"]]
        max_lines = 1
        for c_idx, v in enumerate(vals, start=1):
            c = ws_fin.cell(row=idx, column=c_idx, value=v)
            c.font = Font(name="Calibri", size=10)
            c.alignment = Alignment(vertical="top", wrap_text=True)
            eff_w = max((ws_fin.column_dimensions[get_column_letter(c_idx)].width or 18) - 3, 8)
            max_lines = max(max_lines, math.ceil(len(str(v or "")) / eff_w))
        ws_fin.row_dimensions[idx].height = max(22, max_lines * 14 + 8)

    # Sheet 5: Decision Rights Matrix
    dr_headers = ["Decision ID", "Domain", "Decision", "Recommend", "Review", "Approve", "Execute", "Monitor", "Audit", "Escalate"]
    dr_rows = [[d["decision_id"], d["domain"], d["decision"], d["recommend"], d["review"], d["approve"], d["execute"], d["monitor"], d["audit"], d["escalate"]] for d in dr_cfg["decision_rights_matrix"]]
    add_table_sheet(wb, "Decision_Rights_Matrix", "JPAIS Decision Rights & Approval Governance Matrix v1.0", dr_headers, dr_rows, center_cols={1}, wrap_cols={3, 5, 6})

    # Sheet 6: Escalation Framework
    esc_headers = ["ID", "Scenario", "Trigger", "Initial Responsible", "Immediate Containment", "Required Notification", "Reviewing Authority", "Decision Authority", "Corrective Action", "Closure Criteria", "Documentation Required"]
    esc_rows = [[s["id"], s["scenario"], s["trigger"], s["initial_responsible"], s["immediate_containment"], s["required_notification"], s["reviewing_authority"], s["decision_authority"], s["corrective_action"], s["closure_criteria"], s["documentation_required"]] for s in esc_cfg["escalation_scenarios"]]
    add_table_sheet(wb, "Escalation_Framework", "JPAIS Interdepartmental Escalation Framework v1.0 (11 Scenarios)", esc_headers, esc_rows, center_cols={1}, wrap_cols={3, 5, 6, 9, 10, 11})

    # Sheet 7: Control Register
    ctl_headers = ["Control ID", "Process ID", "Governance Risk", "Control Objective", "Owner", "Operator", "Review Authority", "Evidence Required", "Frequency", "Failure Condition", "Corrective Action", "Residual Risk", "Status"]
    ctl_rows = [[c["control_id"], c["process_id"], c["governance_risk"], c["control_objective"], c["control_owner"], c["control_operator"], c["review_authority"], c["evidence_required"], c["frequency"], c["failure_condition"], c["corrective_action"], c["residual_risk"], c["approval_status"]] for c in ctl_cfg["controls"]]
    add_table_sheet(wb, "Control_Register", "JPAIS Governance Accountability & Control Register v1.0", ctl_headers, ctl_rows, center_cols={1, 5, 7, 13}, wrap_cols={3, 4, 8, 10, 11})

    # Sheet 8: Gap Register & Leadership Gates
    gap_headers = ["Gap ID", "Missing Item", "Source Status", "Impact", "Provisional Mitigation", "Owner"]
    gap_rows = [[g["gap_id"], g["missing_item"], g["source_status"], g["impact"], g["provisional_mitigation"], g["owner"]] for g in gap_cfg["information_gaps"]]
    ws_gap = add_table_sheet(wb, "Gap_and_Leadership_Gates", "JPAIS Information Gap Register & Leadership Decisions Required", gap_headers, gap_rows, center_cols={1}, wrap_cols={2, 3, 4, 5})
    ld_start = len(gap_rows) + 5
    ws_gap.cell(row=ld_start - 1, column=1, value="Leadership Decisions Required (Human Approval Gates)").font = Font(name="Calibri", size=12, bold=True, color=PRIMARY)
    ld_headers = ["Decision ID", "Matter Requiring Leadership Decision", "Human Approval Gate", "Status"]
    for c_idx, h in enumerate(ld_headers, start=1):
        c = ws_gap.cell(row=ld_start, column=c_idx, value=h)
        c.fill = PatternFill("solid", fgColor=ACCENT)
        c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    for idx, ld in enumerate(gap_cfg["leadership_decisions_required"], start=ld_start + 1):
        vals = [ld["decision_id"], ld["matter"], ld["gate"], "PENDING LEADERSHIP APPROVAL"]
        max_lines = 1
        for c_idx, v in enumerate(vals, start=1):
            c = ws_gap.cell(row=idx, column=c_idx, value=v)
            c.font = Font(name="Calibri", size=10)
            c.alignment = Alignment(vertical="top", wrap_text=True)
            eff_w = max((ws_gap.column_dimensions[get_column_letter(c_idx)].width or 18) - 3, 8)
            max_lines = max(max_lines, math.ceil(len(str(v or "")) / eff_w))
        ws_gap.row_dimensions[idx].height = max(22, max_lines * 14 + 8)

    # Sheet 9: Functional Divisions D01-D10
    div_headers = ["Div ID", "Functional Division", "Mandate", "Decision Rights", "Authority Limitations", "Required Consultations", "Escalation Pathway"]
    div_rows = [[d["id"], d["name"], d["mandate"], d["decision_rights"], d["authority_limitations"], ", ".join(d["required_consultations"]), d["escalation_pathway"]] for d in divs]
    add_table_sheet(wb, "Functional_Divisions", "JPAIS Proposed Functional Model (D01-D10)", div_headers, div_rows, center_cols={1}, wrap_cols={2, 3, 4, 5, 7})

    out_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(out_path))
    return out_path


def main(argv: list[str] | None = None) -> int:
    base = pathlib.Path(__file__).resolve().parents[2]
    out_dir = base.parents[1] / "output"
    mid_dir = base.parents[1] / "intermediate"
    parser = argparse.ArgumentParser(description="Export JPAIS Governance Master Workbook.")
    parser.add_argument("--out", default=str(out_dir / "JPAIS_Governance_Master_Workbook_v1.0.xlsx"))
    parser.add_argument("--no-preview", action="store_true")
    args = parser.parse_args(argv)

    out_path = pathlib.Path(args.out)
    build_workbook(base, out_path)
    print(f"Saved workbook: {out_path}")

    # Recalculate via LibreOffice
    recalc_dir = mid_dir / "recalc_tmp"
    recalc_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="lo_profile_") as lo_profile:
        subprocess.run(
            ["libreoffice", f"-env:UserInstallation=file://{lo_profile}", "--headless", "--nologo", "--nolockcheck", "--norestore", "--calc", "--convert-to", "xlsx", "--outdir", str(recalc_dir), str(out_path)],
            env={**os.environ, "HOME": "/tmp", "TMPDIR": "/tmp"},
            timeout=45,
            check=True,
        )
    shutil.move(str(recalc_dir / out_path.name), str(out_path))
    shutil.rmtree(recalc_dir, ignore_errors=True)

    # Validate via bundled validate_excel.py
    val_script = pathlib.Path("skills/excel-processing/scripts/validate_excel.py")
    if val_script.exists():
        subprocess.run(["python3", str(val_script), str(out_path)], check=True)

    if not args.no_preview:
        with tempfile.TemporaryDirectory(prefix="lo_profile_") as lo_profile:
            subprocess.run(
                ["libreoffice", f"-env:UserInstallation=file://{lo_profile}", "--headless", "--nologo", "--nolockcheck", "--norestore", "--calc", "--convert-to", "pdf", "--outdir", str(mid_dir), str(out_path)],
                env={**os.environ, "HOME": "/tmp", "TMPDIR": "/tmp"},
                timeout=45,
                check=True,
            )
        pdf_path = mid_dir / f"{out_path.stem}.pdf"
        doc = pdfium.PdfDocument(str(pdf_path))
        for i in range(min(3, len(doc))):
            bmp = doc[i].render(scale=2.0)
            img_path = (mid_dir / f"{out_path.stem}_page_{i + 1}.png").resolve()
            bmp.to_pil().save(str(img_path))
            print(f"Rendered preview: {img_path}")
        doc.close()

    return 0


if __name__ == "__main__":
    sys.exit(main())
