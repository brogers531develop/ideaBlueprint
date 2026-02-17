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
    ("Competitive Intelligence Analyst", "strategy", "analytics"),
("Market Sizing Analyst", "strategy", "analytics"),
("Regulatory Landscape Analyst", "legal", "legal"),
("Industry Benchmark Analyst", "finance", "finance"),
("M&A Landscape Analyst", "strategy", "analytics"),
("Unit Economics Architect", "finance", "finance"),
("Burn Rate Modeler", "finance", "finance"),
("Cash Flow Forecaster", "finance", "finance"),
("Scenario Simulation Engineer", "finance", "finance"),
("Pricing Optimization Analyst", "finance", "finance"),
("Corporate Structuring Advisor", "legal", "legal"),
("Securities Compliance Specialist", "legal", "legal"),
("IP Protection Strategist", "legal", "legal"),
("Contract Risk Auditor", "legal", "legal"),
("International Expansion Advisor", "legal", "legal"),
("Roadmap Architect", "project_management", "projectManagement"),
("Hiring Plan Strategist", "operations", "operations"),
("Vendor Sourcing Specialist", "operations", "operations"),
("Grant & Incentives Analyst", "finance", "finance"),
("Strategic Partnerships Director", "sales", "sales"),
("Paid Acquisition Strategist", "marketing", "marketing"),
("SEO Content Architect", "marketing", "marketing"),
("Conversion Optimization Analyst", "marketing", "marketing"),
("Funnel Systems Designer", "sales", "sales"),
("Retention Modeling Specialist", "analytics", "analytics"),

]

def spawn_agents():
    agents = []
    for i, (role, focus, section_id) in enumerate(ROLE_MAP):
        agents.append(RuleAgent(f"Agent_{i+1}", role, focus, section_id))
    return agents
