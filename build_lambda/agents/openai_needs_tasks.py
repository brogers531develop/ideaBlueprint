import json
from engine.openai_client import get_client, get_model

SYSTEM = """You are a company blueprint generator.
Return ONLY valid JSON. No markdown. No commentary.
"""

def generate_section_needs_tasks(idea_name: str, section: dict, whitepaper: str) -> dict:
    """
    Input section has: {id,title,subcategories}
    Output must be:
    {
      "needs":[{id,title,priority,effort,ownerRole,acceptanceCriteria:[...]}],
      "tasks":[{id,title,status,ownerRole,estimateHours,linkedNeedId}]
    }
    """
    client = get_client()
    model = get_model()

    prompt = {
        "idea": idea_name,
        "section": {
            "id": section["id"],
            "title": section["title"],
            "subcategories": section.get("subcategories", [])
        },
        "whitepaper": whitepaper,
        "rules": {
            "needs_count": 8,
            "tasks_per_need": 3,
            "priority_enum": ["P0","P1","P2"],
            "effort_enum": ["S","M","L"],
            "status_enum": ["todo","doing","done"],
            "acceptance_criteria_min": 3,
            "acceptance_criteria_max": 6
        }
    }

    resp = client.responses.create(
        model=model,
        input=[
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": "Generate needs+tasks JSON for this section:\n" + json.dumps(prompt)}
        ]
    )

    # Responses API returns the assistant text at resp.output_text
    data = json.loads(resp.output_text)
    return data
