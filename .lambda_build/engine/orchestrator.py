import json
import re
from datetime import datetime
import os
import time
from pathlib import Path
from agents.founder import FounderAgent
from engine.whitepaper_parser import parse_whitepaper
from engine.swift_export import render_swift_seed
from agents.forbes_writer import build_cover_story
import time
from datetime import datetime
# OpenAI enrichers (optional)
try:
    from agents.openai_needs_tasks import generate_section_needs_tasks
    from agents.openai_cover_story import generate_cover_story
except Exception:
    generate_section_needs_tasks = None
    generate_cover_story = None


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (name or "").lower())


def _infer_tagline(sections: dict, idea_name: str) -> str:
    s = sections.get("summary") or sections.get("general", "")
    for line in (s or "").splitlines():
        line = line.strip()
        if line:
            return line[:120]
    return f"{idea_name} — structured idea blueprint."


def _extract_infra_current(sections: dict, idea_name: str) -> dict:
    infra_text = sections.get("infrastructure", "") or ""

    def grab(label: str):
        m = re.search(rf"(?im)^\s*{re.escape(label)}\s*:\s*(.+?)\s*$", infra_text)
        if m:
            return [x.strip() for x in re.split(r"[;,/]+", m.group(1)) if x.strip()]
        return []

    frontend = grab("Frontend") or ["SwiftUI"]
    backend = grab("Backend") or []
    database = grab("Database") or []
    packages = grab("Packages") or []

    codemap = None
    m = re.search(r"(?im)^\s*CodeMap\s*:\s*(.+?)\s*$", infra_text)
    if m:
        codemap = m.group(1).strip()

    if not codemap:
        # idea_name may not always be a string (can be dict/object depending on caller)
        if isinstance(idea_name, str):
            name = idea_name.strip()
        elif isinstance(idea_name, dict):
            name = str(idea_name.get("ideaName") or idea_name.get("name") or idea_name.get("title") or "").strip()
        else:
            name = str(idea_name or "").strip()

        slug = "".join(ch for ch in name if ch.isalnum())
        if slug:
            slug = slug[0].lower() + slug[1:]
        else:
            slug = "unknown"

        codemap = f"codeMap.{slug}"
    return {
        "frontend": frontend,
        "backend": backend,
        "database": database,
        "packages": packages,
        "codeMap": codemap
    }


def _sections_template(infra_current: dict):
    return [
        {"id": "projectManagement", "title": "Project Management",
         "subcategories": ["Milestones", "Tasks", "Timeline", "Risks"], "needs": [], "tasks": []},

        {"id": "infrastructure", "title": "Infrastructure",
         "subcategories": ["Frontend", "Backend", "Database", "Security", "Packages", "Code Map"],
         "needs": [], "tasks": [], "current": infra_current},

        {"id": "product", "title": "Product",
         "subcategories": ["MVP Definition", "UX & UI", "Onboarding", "Roadmap"], "needs": [], "tasks": []},

        {"id": "finance", "title": "Finance",
         "subcategories": ["Pricing", "Revenue Model", "Costs", "Cap Table"], "needs": [], "tasks": []},

        {"id": "legal", "title": "Legal",
         "subcategories": ["Entity", "IP", "Contracts", "Compliance", "Policies"], "needs": [], "tasks": []},

        {"id": "marketing", "title": "Marketing",
         "subcategories": ["Positioning", "Channels", "Campaigns", "Content", "Launch Plan"], "needs": [], "tasks": []},

        {"id": "sales", "title": "Sales",
         "subcategories": ["Funnel", "Leads", "CRM", "Pitch", "Enterprise"], "needs": [], "tasks": []},

        {"id": "analytics", "title": "Analytics",
         "subcategories": ["KPIs", "Events", "Dashboards", "Experiments"], "needs": [], "tasks": []},

        {"id": "operations", "title": "Operations",
         "subcategories": ["Release", "Support", "Docs", "Reliability"], "needs": [], "tasks": []},
    ]


def _dedupe_needs(needs):
    order = {"P0": 0, "P1": 1, "P2": 2}
    by_title = {}
    for n in needs or []:
        t = re.sub(r"\s+", " ", (n.get("title", "") or "").strip().lower())
        if not t:
            continue
        if t not in by_title:
            by_title[t] = n
        else:
            cur = by_title[t]
            if order.get(n.get("priority", "P2"), 2) < order.get(cur.get("priority", "P2"), 2):
                by_title[t] = n
    return list(by_title.values())


def _dedupe_tasks(tasks):
    seen = set()
    out = []
    for t in tasks or []:
        k = (t.get("id") or t.get("title", "") or "").strip().lower()
        if k and k not in seen:
            seen.add(k)
            out.append(t)
    return out


def _merge_rule_agent_outputs(sections, agent_outputs):
    section_index = {s["id"]: s for s in sections}
    for out in agent_outputs or []:
        sid = out.get("sectionId")
        if sid in section_index:
            section_index[sid]["needs"].extend(out.get("needs", []))
            section_index[sid]["tasks"].extend(out.get("tasks", []))

    # dedupe
    for s in sections:
        s["needs"] = _dedupe_needs(s.get("needs", []))
        s["tasks"] = _dedupe_tasks(s.get("tasks", []))


def _enrich_with_openai(idea_name: str, sections: list, whitepaper_text: str, ctx: dict):
    if generate_section_needs_tasks is None or generate_cover_story is None:
        raise RuntimeError(
            "OpenAI modules not available. Ensure agents/openai_needs_tasks.py and agents/openai_cover_story.py exist."
        )

    # --- run report scaffold ---
    started_at = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    run_id = f"run.{_slug(idea_name)}.{int(time.time())}"
    model = os.environ.get("OPENAI_MODEL") or os.environ.get("OPENAI_DEFAULT_MODEL") or "unknown"
    report = {
        "runId": run_id,
        "idea": idea_name,
        "mode": "openai",
        "model": model,
        "startedAt": started_at,
        "finishedAt": None,
        "totalSeconds": None,
        "sections": [],
        "coverStory": {
            "ok": False,
            "seconds": None,
            "error": None
        },
        "summary": {
            "sectionsOk": 0,
            "sectionsFailed": 0
        }
    }

    total_start = time.perf_counter()

    # --- generate per section ---
    for s in sections:
        section_id = s.get("id")
        title = s.get("title")

        print(f"\n🔹 OpenAI generating: {section_id}")
        sec_start = time.perf_counter()

        sec_report = {
            "sectionId": section_id,
            "title": title,
            "ok": False,
            "seconds": None,
            "needsCount": 0,
            "tasksCount": 0,
            "error": None
        }

        try:
            out = generate_section_needs_tasks(idea_name, s, whitepaper_text)

            # apply + dedupe
            s["needs"] = _dedupe_needs(out.get("needs", []))
            s["tasks"] = _dedupe_tasks(out.get("tasks", []))

            sec_report["ok"] = True
            sec_report["needsCount"] = len(s["needs"])
            sec_report["tasksCount"] = len(s["tasks"])

            report["summary"]["sectionsOk"] += 1

        except Exception as e:
            # keep prior rule-based content if OpenAI fails for this section
            sec_report["error"] = str(e)
            report["summary"]["sectionsFailed"] += 1
            print(f"❌ OpenAI failed for {section_id}: {e}")

        sec_report["seconds"] = round(time.perf_counter() - sec_start, 3)
        report["sections"].append(sec_report)
        print(f"✅ Finished {section_id} in {sec_report['seconds']}s")

    # --- cover story ---
    print("\n📰 OpenAI generating: cover_story")
    cs_start = time.perf_counter()
    try:
        cover = generate_cover_story(idea_name, ctx, {"sections": sections}, whitepaper_text)
        report["coverStory"]["ok"] = True
        report["coverStory"]["seconds"] = round(time.perf_counter() - cs_start, 3)
        press = {"coverStory": cover}
    except Exception as e:
        report["coverStory"]["ok"] = False
        report["coverStory"]["seconds"] = round(time.perf_counter() - cs_start, 3)
        report["coverStory"]["error"] = str(e)
        print(f"❌ OpenAI failed for cover story: {e}")
        press = {"coverStory": None}

    total_seconds = round(time.perf_counter() - total_start, 3)
    finished_at = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    report["finishedAt"] = finished_at
    report["totalSeconds"] = total_seconds

    # --- write report file ---
    out_dir = Path("output")
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / f"{run_id}.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"\n🧾 Run report saved: {report_path}")
    print(f"🧠 Total OpenAI time: {total_seconds}s\n")

    return {"runReportFile": str(report_path), **press}


def run_founder_engine(
    idea_name: str = None,
    whitepaper: str = None,
    owner: str = "Founder",
    idea_type: str = "product",
    status: str = "prototype",
    stage: str = "build",
    valuation: str = "$0",
    hours: int = 0,
    contributors: int = 1,
    *,
    # New-style inputs (optional)
    ctx: dict = None,
    whitepaper_text: str = None,
    use_openai: bool = False
):
    """
    Supports BOTH call styles:

    A) Legacy CLI signature:
       run_founder_engine(idea_name, whitepaper_text, owner, idea_type, status, stage, valuation, hours, contributors)

    B) New style:
       run_founder_engine(ctx={...}, whitepaper_text="...", use_openai=True)
    """

    # Normalize new-style ctx -> legacy vars
    if ctx is not None:
        idea_name = ctx.get("idea") or idea_name
        owner = ctx.get("owner", owner)
        valuation = ctx.get("valuation", valuation)
        hours = ctx.get("hoursWorked", hours)
        contributors = ctx.get("contributors", contributors)
        idea_type = ctx.get("type", idea_type)
        status = ctx.get("status", status)
        stage = ctx.get("stage", stage)

    # Normalize whitepaper content
    if whitepaper_text is None:
        whitepaper_text = whitepaper or ""
    if not idea_name:
        raise ValueError("idea_name (or ctx['idea']) is required")

    # Parse + seed base blueprint
    wp_sections = parse_whitepaper(whitepaper_text)
    infra_current = _extract_infra_current(wp_sections, idea_name)
    sections = _sections_template(infra_current)

    # Rule-based agent orchestration
    agent_ctx = {"idea": idea_name, "owner": owner, "whitepaper_sections": wp_sections}
    agent_outputs = FounderAgent(agent_ctx).orchestrate()
    _merge_rule_agent_outputs(sections, agent_outputs)

    # OpenAI enrichment (overrides needs/tasks)
    press = None
    if use_openai:
        press = _enrich_with_openai(idea_name, sections, whitepaper_text, {
            "idea": idea_name,
            "owner": owner,
            "valuation": valuation,
            "hoursWorked": hours,
            "contributors": contributors
        })

    created = datetime.utcnow().replace(microsecond=0).isoformat() + "Z"
    idea_id = f"{_slug(idea_name)}-001"

    idea_json = {
        "idea": {
            "id": idea_id,
            "name": idea_name,
            "type": idea_type,
            "owner": owner,
            "status": status,
            "stage": stage,
            "valuation": valuation,
            "hoursWorked": hours,
            "contributors": contributors,
            "createdAt": created,
            "updatedAt": created,
            "logoAssetRule": "If Assets contains <IdeaNameNoSpaces>Logo use it, else fallback to iSLogoS"
        },
        "summary": {
            "tagline": _infer_tagline(wp_sections, idea_name),
            "mission": "Ship v1 with structured branches, checklists, and a clear path to a sellable product.",
            "northStar": "Lower build friction; increase execution velocity."
        },
        "sections": sections,
        "agentRun": {
            "agentCount": len(agent_outputs),
            "agents": agent_outputs
        }
    }

    if press:
        idea_json["press"] = press

    swift_seed = render_swift_seed(idea_json)
    return json.dumps(idea_json, indent=2), swift_seed
