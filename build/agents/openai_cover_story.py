import json
from engine.openai_client import get_client, get_model

SYSTEM = """You are a business magazine feature writer.
Write a fictional cover story ABOUT the company idea.
IMPORTANT:
- It must be clearly labeled fictional (not real Forbes).
- Return ONLY valid JSON. No markdown.
"""

def generate_cover_story(idea_name: str, ctx: dict, blueprint: dict, whitepaper: str) -> dict:
    client = get_client()
    model = get_model()

    payload = {
        "idea": idea_name,
        "owner": ctx.get("owner",""),
        "valuation": ctx.get("valuation",""),
        "hours": ctx.get("hoursWorked",0),
        "contributors": ctx.get("contributors",1),
        "summary": blueprint.get("summary", {}),
        "sections": [
            {
                "id": s.get("id"),
                "title": s.get("title"),
                "topNeeds": [n.get("title") for n in (s.get("needs") or [])[:4]]
            }
            for s in blueprint.get("sections", [])
        ],
        "whitepaper": whitepaper,
        "output_schema": {
            "publicationStyle": "business-magazine-feature",
            "headline": "string",
            "deck": "string",
            "byline": "string",
            "date": "YYYY-MM-DD",
            "story": {
                "lead": "string",
                "sections": [{"title":"string","body":"string"}],
                "pullQuotes": ["string"],
                "numbersThatMatter": [{"label":"string","value":"string"}]
            },
            "researchNotes": [{"agent":"string","finding":"string"}],
            "disclaimer": "string"
        }
    }

    resp = client.responses.create(
        model=model,
        input=[
            {"role":"system","content": SYSTEM},
            {"role":"user","content": "Write the cover story JSON:\n" + json.dumps(payload)}
        ]
    )

    return json.loads(resp.output_text)
