from agents.rule_agent import RuleAgent

ROLE_MAP = [
    # role, focusHeading, sectionId
    ("Product Strategist", "product", "product"),
    ("Backend Architect", "infrastructure", "infrastructure"),
    ("Frontend Architect", "infrastructure", "infrastructure"),
    ("Database Designer", "infrastructure", "infrastructure"),
    ("Security Engineer", "infrastructure", "infrastructure"),
    ("DevOps Engineer", "operations", "operations"),
    ("API Contract Designer", "infrastructure", "infrastructure"),
    ("Market Analyst", "marketing", "marketing"),
    ("Financial Modeler", "finance", "finance"),
    ("Valuation Specialist", "finance", "finance"),
    ("Marketing Strategist", "marketing", "marketing"),
    ("Brand Architect", "marketing", "marketing"),
    ("Sales Funnel Designer", "sales", "sales"),
    ("Analytics Engineer", "analytics", "analytics"),
    ("Operations Planner", "operations", "operations"),
    ("Legal Structuring Advisor", "legal", "legal"),
    ("Compliance Officer", "legal", "legal"),
    ("Risk Analyst", "project_management", "projectManagement"),
    ("Automation Engineer", "operations", "operations"),
    ("Program Manager", "project_management", "projectManagement"),
]

def spawn_agents():
    agents = []
    for i, (role, focus, section_id) in enumerate(ROLE_MAP):
        agents.append(RuleAgent(f"Agent_{i+1}", role, focus, section_id))
    return agents
