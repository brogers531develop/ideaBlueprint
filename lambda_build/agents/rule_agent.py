from engine.rule_extractor import extract_need_titles, make_need, make_tasks_for_need

class RuleAgent:
    def __init__(self, name: str, role: str, focus: str, section_id: str):
        self.name = name
        self.role = role
        self.focus = focus
        self.section_id = section_id

    def execute(self, ctx: dict) -> dict:
        sections = ctx.get("whitepaper_sections", {})
        text = sections.get(self.focus, sections.get("general",""))

        titles = extract_need_titles(self.focus, text)
        needs = [make_need(self.section_id, t, i+1) for i, t in enumerate(titles)]
        tasks = []
        for n in needs:
            tasks.extend(make_tasks_for_need(n))

        return {
            "agent": self.name,
            "role": self.role,
            "focus": self.focus,
            "sectionId": self.section_id,
            "needs": needs,
            "tasks": tasks,
            "assumptions": [],
            "risks": []
        }
