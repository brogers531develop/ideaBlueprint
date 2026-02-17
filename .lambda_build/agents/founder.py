from agents.agent_factory import spawn_agents

class FounderAgent:
    def __init__(self, ctx: dict):
        self.ctx = ctx

    def orchestrate(self):
        return [a.execute(self.ctx) for a in spawn_agents()]
