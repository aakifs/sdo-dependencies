import pandas as pd

FILE = "sdo_portfolio.xlsx"

# Projects - headers on row 3
projects_df = pd.read_excel(FILE, sheet_name="Projects - current", header=3)
print("=== PROJECTS ===")
print(f"Columns: {list(projects_df.columns[:10])}")
print(projects_df[["Issue key", "Projects - Active", "Project Goal/Objective/ Problem to solve"]].dropna(subset=["Issue key"]).head(10).to_string())

# Impacts - headers on row 2
impacts_df = pd.read_excel(FILE, sheet_name="Impacts", header=2)
print("\n=== IMPACTS ===")
print(f"Columns: {list(impacts_df.columns[:10])}")
print(impacts_df[["Issue key", "Projects"]].dropna(subset=["Issue key"]).head(10).to_string())

# Key Milestones - clean
milestones_df = pd.read_excel(FILE, sheet_name="Key Milestones")
print("\n=== KEY MILESTONES ===")
print(milestones_df[["Issue key", "Projects", "Key Milestone", "Date"]].head(10).to_string())

# Dependencies - clean
deps_df = pd.read_excel(FILE, sheet_name="Dependencies")
print("\n=== EXISTING CRITICAL DEPENDENCIES ===")
print(deps_df[["Program / Project Needing Dependency", "Providing Project (who provides it)", "Type"]].to_string())

# Alignment Dep - headers on row 1
align_df = pd.read_excel(FILE, sheet_name="Alignment Dep", header=1)
print("\n=== EXISTING ALIGNMENT DEPENDENCIES ===")
print(align_df.head(10).to_string())