import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font, Alignment
from openpyxl.utils import get_column_letter


def generate_report(findings, output_file="sdo_dependency_report.xlsx"):
    if not findings:
        print("No findings to report.")
        return

    new_findings = [f for f in findings if not f.get("already_known")]
    challenged = [f for f in findings if f.get("already_known")]
    critical = [f for f in new_findings if f["dependency_type"] == "Critical"]
    alignment = [f for f in new_findings if f["dependency_type"] == "Alignment"]
    cm_risks = [f for f in findings if f.get("change_management_risk", "").strip()]

    def to_rows(items):
        rows = []
        for f in items:
            rows.append({
                "Project Needing Dependency": f["project_a"],
                "Providing / Related Project": f["project_b"],
                "Type": f["dependency_type"],
                "Significance": f["significance"],
                "Reason / Strategic Rationale": f["reason"],
                "Change Management Risk": f.get("change_management_risk", ""),
                "Challenge Note": f.get("challenge_note", ""),
                "Investigate Further": "Yes" if f["investigate_further"] else "No"
            })
        return rows

    with pd.ExcelWriter(output_file, engine="openpyxl") as writer:

        # Summary
        summary_data = {
            "Category": [
                "Total Findings",
                "New Critical Dependencies",
                "New Alignment Dependencies",
                "Existing Dependencies Challenged",
                "Change Management Risk Flags",
                "High Significance",
                "Medium Significance",
                "Low Significance",
                "Flagged for Further Investigation"
            ],
            "Count": [
                len(findings),
                len(critical),
                len(alignment),
                len(challenged),
                len(cm_risks),
                len([f for f in findings if f["significance"] == "High"]),
                len([f for f in findings if f["significance"] == "Medium"]),
                len([f for f in findings if f["significance"] == "Low"]),
                len([f for f in findings if f["investigate_further"]])
            ]
        }
        pd.DataFrame(summary_data).to_excel(writer, sheet_name="Summary", index=False)

        # New Critical
        if critical:
            pd.DataFrame(to_rows(sorted(critical, key=lambda x: x["significance"]))).to_excel(
                writer, sheet_name="New Critical", index=False)

        # New Alignment
        if alignment:
            pd.DataFrame(to_rows(sorted(alignment, key=lambda x: x["significance"]))).to_excel(
                writer, sheet_name="New Alignment", index=False)

        # Challenged existing
        if challenged:
            pd.DataFrame(to_rows(challenged)).to_excel(
                writer, sheet_name="Challenged Dependencies", index=False)

        # Change management risks
        if cm_risks:
            pd.DataFrame(to_rows(cm_risks)).to_excel(
                writer, sheet_name="Change Mgmt Risks", index=False)

        # All findings
        all_rows = to_rows(sorted(findings, key=lambda x: (
            0 if x["significance"] == "High" else
            1 if x["significance"] == "Medium" else 2
        )))
        pd.DataFrame(all_rows).to_excel(writer, sheet_name="All Findings", index=False)

    # Formatting
    wb = load_workbook(output_file)
    red_fill = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")
    yellow_fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
    green_fill = PatternFill(start_color="D9EAD3", end_color="D9EAD3", fill_type="solid")
    header_fill = PatternFill(start_color="1F4E79", end_color="1F4E79", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]

        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = header_font
            cell.alignment = Alignment(horizontal="center", wrap_text=True)

        for col in ws.columns:
            max_len = max(
                len(str(cell.value)) if cell.value else 0
                for cell in col
            )
            ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 4, 60)

        if sheet_name in ["New Critical", "New Alignment", "All Findings",
                          "Challenged Dependencies", "Change Mgmt Risks"]:
            for row in ws.iter_rows(min_row=2):
                sig_cell = row[3]
                if sig_cell.value == "High":
                    for cell in row:
                        cell.fill = red_fill
                elif sig_cell.value == "Medium":
                    for cell in row:
                        cell.fill = yellow_fill
                elif sig_cell.value == "Low":
                    for cell in row:
                        cell.fill = green_fill
                for cell in row:
                    cell.alignment = Alignment(wrap_text=True, vertical="top")

    wb.save(output_file)
    print(f"\nReport saved: {output_file}")
    print(f"  New Critical: {len(critical)}")
    print(f"  New Alignment: {len(alignment)}")
    print(f"  Challenged: {len(challenged)}")
    print(f"  Change Mgmt Risks: {len(cm_risks)}")
    print(f"  Total: {len(findings)}")