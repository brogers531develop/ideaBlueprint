from datetime import date

def build_cover_story(ctx, blueprint):
    idea = ctx["idea"]
    owner = ctx.get("owner", "Founder")
    valuation = ctx.get("valuation", "$0")
    target = ctx.get("target_market", "General users")

    # Pull high-signal needs across sections (top 2 per section)
    section_need_lines = []
    for s in blueprint.get("sections", []):
        needs = s.get("needs", [])[:2]
        for n in needs:
            section_need_lines.append(n.get("title", ""))

    headline = f"{idea}: The Builder Who Turned a Wild Thesis Into a Company"
    deck = f"{idea} aims to compress years of execution into weeks—by turning plans into action across product, infrastructure, and go-to-market."
    lead = (
        f"When {owner} started {idea}, it wasn’t just another app idea. "
        f"It was a bet that disciplined execution—paired with tight systems—could outpace larger teams."
    )

    story_sections = [
        {
            "title": "The Problem",
            "body": f"Most teams stall between idea and shipping. {idea} attacks that gap by structuring decisions, tasks, and milestones into an operating rhythm."
        },
        {
            "title": "The Insight",
            "body": f"The insight is simple: execution is a system. If you can standardize the system, you can standardize results—especially for a focused niche like {target}."
        },
        {
            "title": "The Model",
            "body": f"{idea} is designed to ship v1 fast, prove retention, then expand. Revenue paths can include subscription tiers, usage-based add-ons, and premium analytics."
        },
        {
            "title": "The Moat",
            "body": "The moat isn’t a feature—it’s a loop: structured needs → auto-tasks → measurable progress → compounding iteration speed."
        },
        {
            "title": "The Risks",
            "body": "Success depends on trust, correctness, and momentum. Data quality, settlement idempotency, and UX clarity are non-negotiable—especially if money-adjacent."
        },
        {
            "title": "What Happens Next",
            "body": "If the next 30/60/90 days land, the company will look less like a project—and more like a machine."
        }
    ]

    pull_quotes = [
        f"“I’m not trying to build features. I’m trying to build inevitability.” — {owner}",
        f"“The real product is execution velocity.”",
        f"“If you can measure progress, you can compound it.”"
    ]

    numbers = [
        {"label": "Valuation", "value": valuation},
        {"label": "Founder", "value": owner},
        {"label": "Target", "value": target},
        {"label": "Top Needs", "value": ", ".join([x for x in section_need_lines[:5] if x]) or "TBD"}
    ]

    research_notes = [
        {"agent": "Researcher_1", "finding": "Comparable category framing: investing UX + sports data + real-time markets. Differentiator is execution system + canonical data normalization."},
        {"agent": "Researcher_2", "finding": "Risk framing: if wagers/markets are involved, compliance and clear disclaimers matter; otherwise position as simulation/analytics-first."}
    ]

    return {
        "publicationStyle": "business-magazine-feature",
        "headline": headline,
        "deck": deck,
        "byline": "Staff Writer Agent (fictional)",
        "date": str(date.today()),
        "story": {
            "lead": lead,
            "sections": story_sections,
            "pullQuotes": pull_quotes,
            "numbersThatMatter": numbers
        },
        "researchNotes": research_notes,
        "disclaimer": "Fictional article generated for ideation; not an actual Forbes piece."
    }
