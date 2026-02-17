
def enhance_finance(section, whitepaper, use_openai):
    return {
        "financialModel": {
            "assumptions": {"users": 1000, "arpu": 25, "grossMargin": 0.4},
            "projections": {"mrr": 25000, "arr": 300000},
            "breakEvenMonth": 14
        },
        "insights": ["Validate CAC vs LTV before scaling", "Protect gross margin early"]
    }
