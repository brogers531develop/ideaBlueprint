# The Stable Founder Engine (V4 — Structured Needs + Tasks + Swift Seed Export)

This version adds:

1) **Structured needs objects** per section:
- `id`
- `title`
- `priority` (P0/P1/P2)
- `effort` (S/M/L)
- `ownerRole`
- `acceptanceCriteria` (array)

2) **Auto-generated tasks** per need:
- `tasks[]` inside each section
- each task has `id`, `title`, `status`, `ownerRole`, `estimateHours`, `linkedNeedId`

3) **Exports IdeaShop Swift seed format**:
- Writes `output/IdeaSeed.generated.swift` containing a ready-to-paste `IdeaSeedGenerated` struct.
- Keeps JSON output at `output/idea.<name>.json`.

---

## Quick Start

```bash
cd stable_founder_engine_v4
python3 main.py --idea StatMarket --whitepaper whitepaper.txt --owner "Brian Rogers" --valuation "$120,000" --hours 140 --contributors 1
open output/idea.statmarket.json
open output/IdeaSeed.generated.swift
```

---

## Files

- `engine/rule_extractor.py` builds structured needs + tasks
- `engine/orchestrator.py` merges needs by section and exports JSON + Swift
- `engine/swift_export.py` renders Swift seed code
- `agents/rule_agent.py` is the single swap point for future OpenAI calls (keep output contract)

---

## Upgrade to OpenAI (Later)

Replace `RuleAgent.execute()` to return the same payload shape:

```json
{
  "focus": "finance",
  "needs": [ { "id": "...", "title": "...", "priority": "P1", "effort": "M", "ownerRole": "...", "acceptanceCriteria": ["..."] } ],
  "tasks": [ { "id": "...", "title": "...", "status": "todo", "ownerRole": "...", "estimateHours": 3, "linkedNeedId": "..." } ]
}
```

Orchestrator + schema remain stable.
# ideaBlueprint
# ideaBlueprint
# ideaBlueprint
