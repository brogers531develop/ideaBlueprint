def generate_financials(idea, mode="base"):
    base_users = 1000 if mode == "base" else 5000
    arpu = 50
    mrr = base_users * arpu
    return {
        "mode": mode,
        "users": base_users,
        "arpu": arpu,
        "mrr": mrr,
        "arr": mrr * 12
    }
