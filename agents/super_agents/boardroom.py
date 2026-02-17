
def run_boardroom(idea_json, use_openai=False):
    return {
        "consensus": "Proceed with structured pilot before full launch.",
        "topPriority": "Validate unit economics",
        "nextActions": [
            {"owner": "Finance", "action": "Refine forecast model"},
            {"owner": "Marketing", "action": "Run CAC test campaign"},
            {"owner": "Product", "action": "Ship MVP core loop"}
        ]
    }
