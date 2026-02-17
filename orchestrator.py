# engine/orchestrator.py
import json
import os
import re
import time
import logging
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed

from agents.founder import FounderAgent
from engine.whitepaper_parser import parse_whitepaper
from engine.swift_export import render_swift_seed

# Optional OpenAI enrichers (keep your existing behavior)
try:
    from agents.openai_needs_tasks import generate_section_needs_tasks
    from agents.openai_cover_story import generate_cover_story
except Exception:
    generate_section_needs_tasks = None
    generate_cover_story = None

# Optional “super agents” layer (additive; won’t break if missing)
try:
    from agents.super_agents.super_router import enhance_section
except Exception:
    enhance_section = None

try:
    from agents.super_agents.boardroom import run_boardroom
except Exception:
    run_boardroom = None

# Optional financial HTML output
try:
    from engine.financial_html import write_financial_dashboard
except Exception:
    write_financial_dashboard = None


# ------------------------------------------------------------
# Helpers
# ------------------------------------------------------------

def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (name or "").lower())


def _now_utc() -> str:
    return datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def render_bar(done: int, total: int, width: int = 28) -> str:
    if total <= 0:
        return "[" + ("?" * width) + "]"
    done = max(0, min(done, total))
    filled = int(width * done / total)
    return "[" + ("█" * filled) + ("·" * (width - filled)) + "]"


def setup_logger(run_id: str) -> logging.Logger:
    Path("output").mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger(run_id)
    logger.setLevel(logging.INFO)
    logger.propagate = False

    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")

    # Avoid duplicate handlers if re-imported / re-run
    if logger.handlers:
        return logger

    ch = logging.StreamHandler()
    ch.setFormatter(fmt)

    fh = logging.FileHandler(f"output/{run_id}.log", encoding="utf-8")
    fh.setFormatter(fmt)

    logger.addHandler(ch)
    logger.addHandler(fh)

    return logger


def _dedupe_needs(needs):
    # Prefer higher priority (P0>P1>P2) if duplicates by title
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


def _sections_template(infra_current: dict):
    # Matches your established section IDs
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


def _infer_tagline(wp_sections: dict, idea_name: str) -> str:
    s = wp_sections.get("summary") or wp_sections.get("general", "")
    for line in (s or "").splitlines():
        line = line.strip()
        if line:
            return line[:120]
    return f"{idea_name} — structured idea blueprint."


def _extract_infra_current(wp_sections: dict, idea_name: str) -> dict:
    infra_text = wp_sections.get("infrastructure", "") or ""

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
        cleaned = "".join(ch for ch in str(idea_name or "") if ch.isalnum())
        slug = cleaned[0].lower() + cleaned[1:] if cleaned else "unknown"
        codemap = f"codeMap.{slug}"

    return {
        "frontend": frontend,
        "backend": backend,
        "database": database,
        "packages": packages,
        "codeMap": codemap
    }


def _merge_rule_agent_outputs(sections, agent_outputs):
    section_index = {s["id"]: s for s in sections}
    for out in agent_outputs or []:
        sid = out.get("sectionId")
        if sid in section_index:
            section_index[sid]["needs"].extend(out.get("needs", []))
            section_index[sid]["tasks"].extend(out.get("tasks", []))

    for s in sections:
        s["needs"] = _dedupe_needs(s.get("needs", []))
        s["tasks"] = _dedupe_tasks(s.get("tasks", []))


# ------------------------------------------------------------
# OpenAI Enrichment (Needs/Tasks + Cover Story)
# ------------------------------------------------------------

def _enrich_sections_with_openai(
    idea_name: str,
    sections: list,
    whitepaper_text: str,
    ctx: dict,
    logger: logging.Logger,
):
    if generate_section_needs_tasks is None:
        raise RuntimeError("OpenAI needs/tasks module not available: agents/openai_needs_tasks.py")

    if generate_cover_story is None:
        raise RuntimeError("OpenAI cover story module not available: agents/openai_cover_story.py")

    started_at = _now_utc()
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
        "coverStory": {"ok": False, "seconds": None, "error": None},
        "summary": {"sectionsOk": 0, "sectionsFailed": 0},
    }

    total = len(sections)
    step_times = []
    t0 = time.perf_counter()

    # Section generation
    for idx, s in enumerate(sections, start=1):
        section_id = s.get("id")
        title = s.get("title")
        logger.info(f"{render_bar(idx, total)} {idx}/{total} OpenAI generating: {section_id} ({title})")

        sec_start = time.perf_counter()
        sec_report = {
            "sectionId": section_id,
            "title": title,
            "ok": False,
            "seconds": None,
            "needsCount": 0,
            "tasksCount": 0,
            "error": None,
        }

        try:
            out = generate_section_needs_tasks(idea_name, s, whitepaper_text)
            s["needs"] = _dedupe_needs(out.get("needs", []))
            s["tasks"] = _dedupe_tasks(out.get("tasks", []))

            # Fail loudly if we got "successful" but empty output
            if len(s["needs"]) == 0 or len(s["tasks"]) == 0:
                raise RuntimeError("OpenAI returned empty needs/tasks")

            sec_report["ok"] = True
            sec_report["needsCount"] = len(s["needs"])
            sec_report["tasksCount"] = len(s["tasks"])
            report["summary"]["sectionsOk"] += 1

        except Exception as e:
            sec_report["error"] = str(e)
            report["summary"]["sectionsFailed"] += 1
            logger.warning(f"OpenAI failed for section={section_id}: {e}")

        sec_report["seconds"] = round(time.perf_counter() - sec_start, 3)
        report["sections"].append(sec_report)

        # ETA estimate
        step_times.append(time.perf_counter() - sec_start)
        avg = sum(step_times) / len(step_times)
        remaining = avg * max(0, (total - idx))
        logger.info(f"OpenAI progress: {idx}/{total} | est remaining ~{remaining:.1f}s")

    # Cover story
    logger.info("OpenAI generating: cover story")
    cs_start = time.perf_counter()
    press = {"coverStory": None}
    try:
        cover = generate_cover_story(idea_name, ctx, {"sections": sections}, whitepaper_text)
        press["coverStory"] = cover
        report["coverStory"]["ok"] = True
        report["coverStory"]["seconds"] = round(time.perf_counter() - cs_start, 3)
    except Exception as e:
        report["coverStory"]["ok"] = False
        report["coverStory"]["seconds"] = round(time.perf_counter() - cs_start, 3)
        report["coverStory"]["error"] = str(e)
        logger.warning(f"OpenAI cover story failed: {e}")

    total_seconds = round(time.perf_counter() - t0, 3)
    report["finishedAt"] = _now_utc()
    report["totalSeconds"] = total_seconds

    out_dir = Path("output")
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / f"{run_id}.json"
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    logger.info(f"Run report saved: {report_path}")
    logger.info(f"Total OpenAI time: {total_seconds}s")

    return {"runReportFile": str(report_path), **press}


# ------------------------------------------------------------
# Super Agents Layer + HTML Dashboard
# ------------------------------------------------------------

def _run_super_agents(
    idea_name: str,
    sections: list,
    whitepaper_text: str,
    *,
    use_openai: bool,
    mode: str,
    logger: logging.Logger
):
    if enhance_section is None:
        logger.info("Super agents not installed; skipping super layer.")
        return

    total = len(sections)
    t0 = time.perf_counter()
    step_times = []

    for idx, s in enumerate(sections, start=1):
        sid = s.get("id")
        logger.info(f"{render_bar(idx, total)} {idx}/{total} Super agent: {sid}")

        sec_start = time.perf_counter()
        try:
            s["super"] = enhance_section(
                section=s,
                whitepaper=whitepaper_text,
                use_openai=bool(use_openai),
                mode=mode
            )
        except Exception as e:
            logger.warning(f"Super agent failed for section={sid}: {e}")
            s["super"] = {"_error": str(e)}

        step_times.append(time.perf_counter() - sec_start)
        avg = sum(step_times) / len(step_times)
        remaining = avg * max(0, (total - idx))
        logger.info(f"Super progress: {idx}/{total} | est remaining ~{remaining:.1f}s")

    logger.info(f"Super layer done in {round(time.perf_counter() - t0, 2)}s")

    # Financial HTML dashboard (if finance super output exists and writer exists)
    if write_financial_dashboard is None:
        logger.info("Financial HTML writer not installed; skipping dashboard.")
        return

    for s in sections:
        if s.get("id") == "finance":
            try:
                html_path = Path("output") / f"financial_{_slug(idea_name)}.html"
                write_financial_dashboard(
                    str(html_path),
                    idea_name,
                    json.dumps(s.get("super", {}), indent=2)
                )
                logger.info(f"Financial dashboard written: {html_path}")
            except Exception as e:
                logger.warning(f"Failed to write financial dashboard: {e}")


# ------------------------------------------------------------
# Main Entry
# ------------------------------------------------------------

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
    use_openai: bool = False,
    mode: str = "base",  # base | optimistic | brutal | investor
    # Logging/progress options
    log_steps: bool = True
):
    """
    Supports BOTH call styles:

    A) Legacy style:
       run_founder_engine(idea_name=..., whitepaper_text=..., owner=..., ...)

    B) New style:
       run_founder_engine(ctx={...}, whitepaper_text="...", use_openai=True, mode="base")

    Outputs:
      - output/idea.<slug>.json
      - output/<Idea>.generated.swift
      - output/run.<slug>.<ts>.json        (OpenAI report, if use_openai)
      - output/<run_id>.log               (always)
      - output/financial_<slug>.html      (if super finance + writer present)
    """

    # Normalize ctx
    if ctx is not None:
        idea_name = ctx.get("idea") or idea_name
        owner = ctx.get("owner", owner)
        valuation = ctx.get("valuation", valuation)
        hours = ctx.get("hoursWorked", hours)
        contributors = ctx.get("contributors", contributors)
        idea_type = ctx.get("type", idea_type)
        status = ctx.get("status", status)
        stage = ctx.get("stage", stage)

    # Normalize whitepaper text
    if whitepaper_text is None:
        whitepaper_text = whitepaper or ""
    if not idea_name:
        raise ValueError("idea_name (or ctx['idea']) is required")

    # Run-level IDs + logger
    run_id = f"run.{_slug(idea_name)}.{int(time.time())}"
    logger = setup_logger(run_id)

    # Log header
    logger.info("=" * 72)
    logger.info(f"START | idea={idea_name} owner={owner} valuation={valuation} mode={mode} openai={bool(use_openai)}")
    logger.info("=" * 72)

    total_start = time.perf_counter()

    # 1) Parse whitepaper
    if log_steps:
        logger.info("Step: parse whitepaper")
    wp_sections = parse_whitepaper(whitepaper_text)
    infra_current = _extract_infra_current(wp_sections, idea_name)
    sections = _sections_template(infra_current)

    # 2) Rule-based agents
    if log_steps:
        logger.info("Step: rule agents orchestrate")
    agent_ctx = {"idea": idea_name, "owner": owner, "whitepaper_sections": wp_sections}
    agent_outputs = FounderAgent(agent_ctx).orchestrate()
    _merge_rule_agent_outputs(sections, agent_outputs)

    # 3) OpenAI needs/tasks + cover story + run report
    press = None
    if use_openai:
        if log_steps:
            logger.info("Step: OpenAI enrichment (needs/tasks + cover story)")
        try:
            press = _enrich_sections_with_openai(
                idea_name=idea_name,
                sections=sections,
                whitepaper_text=whitepaper_text,
                ctx={
                    "idea": idea_name,
                    "owner": owner,
                    "valuation": valuation,
                    "hoursWorked": hours,
                    "contributors": contributors
                },
                logger=logger
            )
        except Exception as e:
            logger.warning(f"OpenAI enrichment skipped/failed: {e}")
            press = None

    # 4) Super agents (additive)
    if log_steps:
        logger.info("Step: super agents layer")
    _run_super_agents(
        idea_name=idea_name,
        sections=sections,
        whitepaper_text=whitepaper_text,
        use_openai=bool(use_openai),
        mode=mode,
        logger=logger
    )

    # 5) Boardroom (additive)
    boardroom = None
    if run_boardroom is not None:
        if log_steps:
            logger.info("Step: boardroom arbitration")
        try:
            boardroom = run_boardroom(
                {
                    "idea": idea_name,
                    "sections": sections,
                    "valuation": valuation,
                    "mode": mode
                },
                use_openai=bool(use_openai)
            )
        except Exception as e:
            logger.warning(f"Boardroom failed: {e}")
            boardroom = {"_error": str(e)}

    # 6) Assemble final idea JSON
    created = _now_utc()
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
            "mode": mode,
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
            "agents": agent_outputs,
            "openaiEnabled": bool(use_openai),
            "superEnabled": bool(enhance_section is not None),
            "boardroomEnabled": bool(run_boardroom is not None)
        }
    }

    if press:
        idea_json["press"] = press
    if boardroom is not None:
        idea_json["boardroom"] = boardroom

    # 7) Write outputs
    if log_steps:
        logger.info("Step: write outputs")

    out_dir = Path("output")
    out_dir.mkdir(parents=True, exist_ok=True)

    slug = _slug(idea_name)
    json_path = out_dir / f"idea.{slug}.json"

    swift_name = "".join(ch for ch in idea_name if ch.isalnum()) or "IdeaSeed"
    swift_path = out_dir / f"{swift_name}.generated.swift"

    json_path.write_text(json.dumps(idea_json, indent=2), encoding="utf-8")

    swift_seed = render_swift_seed(idea_json)
    swift_path.write_text(swift_seed, encoding="utf-8")

    total_seconds = round(time.perf_counter() - total_start, 2)
    logger.info(f"END | totalSeconds={total_seconds} | blueprint={json_path} | swift={swift_path}")
    logger.info("=" * 72)

    # Mirror to stdout for quick UX
    print(f"\n✅ Blueprint written: {json_path}")
    print(f"✅ Swift seed written: {swift_path}")
    print(f"🧾 Log written: output/{run_id}.log\n")

    return json.dumps(idea_json, indent=2), swift_seed


# ------------------------------------------------------------
# Parallel batch execution
# ------------------------------------------------------------

def run_batch(
    ideas: list,
    whitepaper_map: dict,
    *,
    owner: str = "Founder",
    valuation: str = "$0",
    idea_type: str = "product",
    status: str = "prototype",
    stage: str = "build",
    contributors: int = 1,
    hours: int = 0,
    use_openai: bool = False,
    mode: str = "base",
    workers: int = 4
):
    """
    Runs many ideas in parallel.
    Progress updates as each finishes (as_completed).
    """

    total = len(ideas)
    start = time.perf_counter()
    done = 0
    results = []

    def _one(idea: str):
        wp = whitepaper_map.get(idea, "") or ""
        ctx = {
            "idea": idea,
            "owner": owner,
            "valuation": valuation,
            "hoursWorked": hours,
            "contributors": contributors,
            "type": idea_type,
            "status": status,
            "stage": stage,
        }
        return run_founder_engine(
            ctx=ctx,
            whitepaper_text=wp,
            use_openai=use_openai,
            mode=mode
        )

    print(f"\n🚀 Batch start: {total} ideas | workers={workers} | openai={bool(use_openai)} | mode={mode}\n")

    with ThreadPoolExecutor(max_workers=max(1, int(workers))) as ex:
        future_to_idea = {ex.submit(_one, idea): idea for idea in ideas}
        for fut in as_completed(future_to_idea):
            idea = future_to_idea[fut]
            done += 1
            try:
                res = fut.result()
                results.append(res)
                print(f"{render_bar(done, total)} {done}/{total} finished: {idea}")
            except Exception as e:
                print(f"{render_bar(done, total)} {done}/{total} FAILED: {idea} -> {e}")

    elapsed = round(time.perf_counter() - start, 2)
    print(f"\n✅ Batch done in {elapsed}s\n")
    return results
