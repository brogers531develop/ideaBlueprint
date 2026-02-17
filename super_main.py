
import json
from agents.super_agents.super_router import enhance_section
from agents.super_agents.boardroom import run_boardroom

def run_engine(idea_json, whitepaper, use_openai=False):
    for section in idea_json.get("sections", []):
        section["super"] = enhance_section(section, whitepaper, use_openai)

    idea_json["boardroom"] = run_boardroom(idea_json, use_openai)
    return idea_json

if __name__ == "__main__":
    demo = {
        "idea": {"name": "DemoCo"},
        "sections": [
            {"id": "finance", "title": "Finance"},
            {"id": "marketing", "title": "Marketing"},
            {"id": "infrastructure", "title": "Infrastructure"},
            {"id": "legal", "title": "Legal"}
        ]
    }
    result = run_engine(demo, "Sample whitepaper")
    print(json.dumps(result, indent=2))
