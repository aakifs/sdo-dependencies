import pandas as pd

FILE = "sdo_portfolio.xlsx"

def load_portfolio():
    """Load all 5 sheets and return clean structured data."""

    # --- PROJECTS ---
    projects_raw = pd.read_excel(FILE, sheet_name="Projects - current", header=3)
    projects = {}
    for _, row in projects_raw.iterrows():
        key = str(row.get("Issue key", "")).strip()
        name = str(row.get("Projects - Active", "")).strip()
        objective = str(row.get("Project Goal/Objective/ Problem to solve", "")).strip()
        if key and key != "nan":
            projects[key] = {
                "key": key,
                "name": name if name != "nan" else "",
                "objective": objective if objective != "nan" else ""
            }

    # --- IMPACTS ---
    impacts_raw = pd.read_excel(FILE, sheet_name="Impacts", header=2)
    impacts = {}

    dept_cols = [
        "Product & Eng", "Marketing", "Sales", "Professional Services",
        "Customer Support", "Customer Success", "Rev Ops", "Finance",
        "HR", "OCIO/ SDO", "Legal", "Corp Dev", "SaaS Ops",
        "Security", "Regulatory"
    ]
    process_cols = [
        "Broad Enterprise Level Capabilities", "Vision and Strategy Development",
        "Products & Services Development", "Marketing Management",
        "Sales Management", "Alliance & Partner Management",
        "Supplier Management", "Professional Services Delivery Management",
        "Customer Success Management", "Customer Support Management",
        "Financial Resource Management", "Human Capital Development & Management",
        "Information Technology Management", "External Relationships Management",
        "Enterprise Risk, Compliance, Remediation, and Resiliency",
        "Assets Maintainance & Management"
    ]
    system_cols = [
        "SalesForce", "LinkedIn Navigator", "Lean Data", "Marketo",
        "Blizible", "Influitive", "Google Analytics", "Qualtrics",
        "ZoomInfo", "DHC", "Gainsight", "Quip", "Docusign", "Evisort",
        "Conga", "Gong", "Showpad", "Salesloft", "Sendoso", "Kantata",
        "TaskRay", "Smartsheet", "Vonage", "Netsuite", "OneWorld",
        "Billing Platform", "Payroc", "Quickbooks", "Jira",
        "Service Now", "EDW", "Power BI", "Tableau", "Alteryx", "Smartzone"
    ]

    for _, row in impacts_raw.iterrows():
        key = str(row.get("Issue key", "")).strip()
        if not key or key == "nan":
            continue

        departments = []
        departments_xc = []  # change management flagged
        processes = []
        processes_xc = []
        systems = []
        systems_xc = []

        for col in dept_cols:
            val = str(row.get(col, "")).strip().lower()
            if val and val != "nan":
                departments.append(col)
                if "xc" in val or "c" in val:
                    departments_xc.append(col)

        for col in process_cols:
            val = str(row.get(col, "")).strip().lower()
            if val and val != "nan":
                processes.append(col)
                if "xc" in val or "c" in val:
                    processes_xc.append(col)

        for col in system_cols:
            val = str(row.get(col, "")).strip().lower()
            if val and val != "nan":
                systems.append(col)
                if "xc" in val or "c" in val:
                    systems_xc.append(col)

        impacts[key] = {
            "departments": departments,
            "departments_xc": departments_xc,
            "processes": processes,
            "processes_xc": processes_xc,
            "systems": systems,
            "systems_xc": systems_xc
        }

    # --- KEY MILESTONES ---
    milestones_raw = pd.read_excel(FILE, sheet_name="Key Milestones")
    milestones = {}
    for _, row in milestones_raw.iterrows():
        key = str(row.get("Issue key", "")).strip()
        if not key or key == "nan":
            continue
        if key not in milestones:
            milestones[key] = []
        date = row.get("Date")
        milestones[key].append({
            "milestone": str(row.get("Key Milestone", "")).strip(),
            "date": str(date)[:10] if pd.notna(date) else ""
        })

    # --- EXISTING CRITICAL DEPENDENCIES ---
    deps_raw = pd.read_excel(FILE, sheet_name="Dependencies")
    existing_critical = []
    for _, row in deps_raw.iterrows():
        a = str(row.get("Program / Project Needing Dependency", "")).strip()
        b = str(row.get("Providing Project (who provides it)", "")).strip()
        what = str(row.get("What is required - What and why it matters.  Deliverable/ decision/ capability", "")).strip()
        dep_type = str(row.get("Type", "")).strip()
        if a and b and a != "nan" and b != "nan":
            existing_critical.append({
                "project_a": a,
                "project_b": b,
                "what": what,
                "type": dep_type
            })

    # --- EXISTING ALIGNMENT DEPENDENCIES ---
    align_raw = pd.read_excel(FILE, sheet_name="Alignment Dep", header=0)
    existing_alignment = []
    for _, row in align_raw.iterrows():
        a = str(row.iloc[1] if len(row) > 1 else "").strip()
        b = str(row.iloc[3] if len(row) > 3 else "").strip()
        what = str(row.iloc[5] if len(row) > 5 else "").strip()
        if a and b and a != "nan" and b != "nan":
            existing_alignment.append({
                "project_a": a,
                "project_b": b,
                "what": what
            })

    return projects, impacts, milestones, existing_critical, existing_alignment


def get_existing_pairs(existing_critical, existing_alignment):
    """Return a set of already-known project name pairs for deduplication."""
    pairs = set()
    for d in existing_critical:
        pairs.add((d["project_a"], d["project_b"]))
        pairs.add((d["project_b"], d["project_a"]))
    for d in existing_alignment:
        pairs.add((d["project_a"], d["project_b"]))
        pairs.add((d["project_b"], d["project_a"]))
    return pairs


if __name__ == "__main__":
    projects, impacts, milestones, existing_critical, existing_alignment = load_portfolio()
    print(f"Projects loaded: {len(projects)}")
    print(f"Impacts loaded: {len(impacts)}")
    print(f"Milestones loaded for {len(milestones)} projects")
    print(f"Existing critical dependencies: {len(existing_critical)}")
    print(f"Existing alignment dependencies: {len(existing_alignment)}")

    # Show xC sample
    print("\nSample xC (change management) flags:")
    for k, v in list(impacts.items())[:3]:
        if v["departments_xc"] or v["processes_xc"]:
            print(f"  {k}: depts_xc={v['departments_xc']}, processes_xc={v['processes_xc']}")