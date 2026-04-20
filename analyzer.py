import os
import json
import itertools
from openai import AzureOpenAI
from dotenv import load_dotenv
from loader import load_portfolio, get_existing_pairs

load_dotenv()

client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version="2024-12-01-preview",
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT")
)

DEPLOYMENT = os.getenv("AZURE_OPENAI_DEPLOYMENT", "o3")

ACTIVE_PROJECT_KEYS = [
    "AI-1", "AI-154", "AI-157", "AI-156", "EA-39910",
    "CDO-23343", "EA-27878", "CDO-27128", "P2C-10304",
    "P2C-10302", "EA-32777", "GTM-3", "AI-152",
    "AI-322", "AI-585"
]

tools = [
    {
        "type": "function",
        "function": {
            "name": "report_dependency",
            "description": "Report a potential dependency, challenge, or flag between two projects.",
            "parameters": {
                "type": "object",
                "properties": {
                    "project_a": {
                        "type": "string",
                        "description": "Project that needs or is affected by the dependency"
                    },
                    "project_b": {
                        "type": "string",
                        "description": "Project that provides or causes the dependency"
                    },
                    "dependency_type": {
                        "type": "string",
                        "enum": ["Critical", "Alignment"],
                        "description": "Critical = blocks delivery. Alignment = affects quality/efficiency/cost but does not block."
                    },
                    "reason": {
                        "type": "string",
                        "description": "Full strategic explanation. Include shared systems, departments, timeline conflicts, change management risks, customer impact, and organizational capacity concerns."
                    },
                    "significance": {
                        "type": "string",
                        "enum": ["High", "Medium", "Low"]
                    },
                    "investigate_further": {
                        "type": "boolean",
                        "description": "True if human validation is needed to confirm or refine this finding."
                    },
                    "challenge_note": {
                        "type": "string",
                        "description": "Optional. Use this if an existing dependency appears misclassified, or if a marked impact seems inconsistent with the project scope. Leave empty string if no challenge."
                    },
                    "change_management_risk": {
                        "type": "string",
                        "description": "Optional. If both projects have overlapping xC (change management) impacts, describe the organizational change risk. Leave empty string if not applicable."
                    }
                },
                "required": [
                    "project_a", "project_b", "dependency_type",
                    "reason", "significance", "investigate_further",
                    "challenge_note", "change_management_risk"
                ]
            }
        }
    }
]


def build_project_context(key, projects, impacts, milestones):
    p = projects.get(key, {})
    i = impacts.get(key, {})
    m = milestones.get(key, [])

    name = p.get("name", key)
    objective = p.get("objective", "")

    if not objective:
        objective = "[No objective recorded — infer from project name and type]"

    depts = ", ".join(i.get("departments", [])) or "None identified"
    depts_xc = ", ".join(i.get("departments_xc", [])) or "None"
    processes = ", ".join(i.get("processes", [])) or "None identified"
    processes_xc = ", ".join(i.get("processes_xc", [])) or "None"
    systems = ", ".join(i.get("systems", [])) or "None identified"

    milestone_lines = []
    for ms in m:
        if ms["date"]:
            milestone_lines.append(f"  - {ms['milestone']}: {ms['date']}")
    milestone_text = "\n".join(milestone_lines) or "  No milestones recorded"

    return f"""Project: {name} ({key})
Objective: {objective}
Impacted Departments: {depts}
  Change Management Oversight (xC): {depts_xc}
Impacted Processes: {processes}
  Change Management Oversight (xC): {processes_xc}
Impacted Systems: {systems}
Key Milestones:
{milestone_text}"""


def build_existing_deps_context(existing_critical, existing_alignment):
    lines = ["EXISTING KNOWN DEPENDENCIES (for reference and challenge):"]
    lines.append("\nCritical:")
    for d in existing_critical:
        lines.append(f"  - {d['project_a']} depends on {d['project_b']}: {d['what'][:100]}")
    lines.append("\nAlignment:")
    for d in existing_alignment:
        lines.append(f"  - {d['project_a']} aligned with {d['project_b']}: {d['what'][:100]}")
    return "\n".join(lines)


def analyze_pair(key_a, key_b, projects, impacts, milestones,
                 existing_critical, existing_alignment, known_pairs,
                 existing_deps_context):

    context_a = build_project_context(key_a, projects, impacts, milestones)
    context_b = build_project_context(key_b, projects, impacts, milestones)

    name_a = projects.get(key_a, {}).get("name", key_a)
    name_b = projects.get(key_b, {}).get("name", key_b)

    already_known = (name_a, name_b) in known_pairs or (name_b, name_a) in known_pairs

    prompt = f"""You are a Senior VP-level enterprise portfolio strategist at PointClickCare (PCC), a healthcare technology company serving the senior care and LTPAC market.

Your role is to analyze two projects and provide a rigorous, strategic assessment of their dependency relationship. You think beyond surface-level system overlaps — you consider organizational capacity, change management burden, customer impact, delivery sequencing, and strategic coherence.

═══════════════════════════════════════════
STEP 1 — UNDERSTAND EACH PROJECT DEEPLY
═══════════════════════════════════════════
- Read each project's objective carefully.
- If the objective is missing or vague, use your knowledge of what this type of initiative typically involves at an enterprise healthcare technology company.
- Consider what each project needs to succeed: data, decisions, systems, organizational readiness, customer-facing stability.

═══════════════════════════════════════════
STEP 2 — CHALLENGE THE IMPACT ASSESSMENTS
═══════════════════════════════════════════
- Review the marked impacts (departments, processes, systems) for each project.
- Ask yourself: does it make sense for this project to impact this department or process?
- For example: a technical infrastructure project marking "Vision and Strategy Development" as a process impact may be overstated.
- If an impact seems inconsistent or surprising, note it in challenge_note.
- Pay special attention to xC flags — these mean the change management team must oversee that impact. If both projects share xC-flagged areas, this creates organizational change management capacity risk that must be flagged.

═══════════════════════════════════════════
STEP 3 — ANALYZE TIMELINE AND MILESTONE CONFLICTS
═══════════════════════════════════════════
- Review the key milestones for both projects.
- Identify any overlapping delivery windows, concurrent go-lives, or sequencing risks.
- Consider whether both projects are competing for the same resources, teams, or customer attention at the same time.

═══════════════════════════════════════════
STEP 4 — CLASSIFY THE DEPENDENCY STRICTLY
═══════════════════════════════════════════
CRITICAL: Apply this test — "If Project B did not exist or was significantly delayed, would Project A be BLOCKED from completing its committed outcomes?" If NO, it is NOT Critical.
- Only classify as Critical if there is a specific deliverable, decision, data model, or capability from Project B that directly gates Project A.
- Program-level enablers (AI programs, data platforms, GTM programs) are almost never Critical — they are Alignment.

ALIGNMENT: Project B's timing, approach, or design meaningfully affects Project A's outcomes, efficiency, cost, or rework risk — but does not block delivery.
- Shared systems, shared departments, overlapping timelines, or shared customer touchpoints typically indicate Alignment.

═══════════════════════════════════════════
STEP 5 — CHALLENGE EXISTING DEPENDENCIES
═══════════════════════════════════════════
{existing_deps_context}

- If this pair already has a known dependency, assess whether it is correctly classified.
- If you believe it is misclassified (e.g. labelled Critical when it should be Alignment), note this in challenge_note with your reasoning.

═══════════════════════════════════════════
PROJECTS TO ANALYZE
═══════════════════════════════════════════
Already known dependency exists: {already_known}

PROJECT A:
{context_a}

PROJECT B:
{context_b}

═══════════════════════════════════════════
DECISION
═══════════════════════════════════════════
- If there is a meaningful NEW dependency not yet identified: call report_dependency
- If the pair has a known dependency that appears misclassified: call report_dependency with your challenge in challenge_note
- If both projects share xC-flagged change management areas: call report_dependency and populate change_management_risk
- If no meaningful dependency or issue exists: do NOT call the tool"""

    response = client.chat.completions.create(
        model=DEPLOYMENT,
        messages=[{"role": "user", "content": prompt}],
        tools=tools,
        tool_choice="auto"
    )

    message = response.choices[0].message

    if message.tool_calls:
        call = message.tool_calls[0]
        result = json.loads(call.function.arguments)
        result["already_known"] = already_known
        return result

    return None


if __name__ == "__main__":
    from reporter import generate_report

    print("Loading portfolio data...")
    projects, impacts, milestones, existing_critical, existing_alignment = load_portfolio()
    known_pairs = get_existing_pairs(existing_critical, existing_alignment)
    existing_deps_context = build_existing_deps_context(existing_critical, existing_alignment)

    # Filter to active projects only
    active_keys = [k for k in ACTIVE_PROJECT_KEYS if k in projects]
    missing = [k for k in ACTIVE_PROJECT_KEYS if k not in projects]

    if missing:
        print(f"Warning — these keys not found in portfolio: {missing}")

    print(f"\nActive projects found: {len(active_keys)}")
    for k in active_keys:
        print(f"  {k}: {projects[k]['name']}")

    pairs = list(itertools.combinations(active_keys, 2))
    print(f"\nTotal pairs to analyze: {len(pairs)}")
    print("Starting analysis...\n")

    findings = []
    for i, (key_a, key_b) in enumerate(pairs, 1):
        name_a = projects[key_a]["name"]
        name_b = projects[key_b]["name"]
        print(f"[{i}/{len(pairs)}] {name_a} vs {name_b}")

        result = analyze_pair(
            key_a, key_b, projects, impacts, milestones,
            existing_critical, existing_alignment, known_pairs,
            existing_deps_context
        )

        if result:
            findings.append(result)
            tag = "KNOWN+CHALLENGED" if result["already_known"] else "NEW"
            print(f"  → [{tag}] {result['dependency_type']} | {result['significance']}")
        else:
            print(f"  → No significant dependency found")

    print(f"\nAnalysis complete. Total findings: {len(findings)}")
    generate_report(findings, output_file="sdo_dependency_report.xlsx")