import re
from typing import List, Dict

PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2}

def _clean_lines(text: str) -> List[str]:
    return [ln.strip(" \t-•").strip() for ln in text.splitlines() if ln.strip()]

def _slug(s: str) -> str:
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s or "item"

def _priority_for(title: str) -> str:
    t = title.lower()
    if any(k in t for k in ["idempot", "auth", "security", "payment", "payout", "data loss", "settlement", "crash"]):
        return "P0"
    if any(k in t for k in ["define", "spec", "contract", "instrument", "tracking", "pricing", "launch"]):
        return "P1"
    return "P2"

def _effort_for(title: str) -> str:
    t = title.lower()
    if any(k in t for k in ["architecture", "idempot", "provider", "adapter", "settlement", "monitoring", "dashboard"]):
        return "L"
    if any(k in t for k in ["define", "draft", "plan", "wireframe", "template", "spec"]):
        return "M"
    return "S"

def _owner_role(focus: str) -> str:
    return {
        "project_management": "Program Manager",
        "infrastructure": "Backend Architect",
        "product": "Product Strategist",
        "finance": "Financial Modeler",
        "legal": "Legal Structuring Advisor",
        "marketing": "Marketing Strategist",
        "sales": "Sales Funnel Designer",
        "analytics": "Analytics Engineer",
        "operations": "Operations Planner",
    }.get(focus, "Program Manager")

def _acceptance_for(title: str, focus: str) -> List[str]:
    # lightweight, deterministic ACs
    base = ["Documented in repo docs", "Reviewed and approved by ownerRole"]
    t = title.lower()
    if "dto" in t or "contract" in t:
        base = ["DTO spec written and versioned", "Server + client models match spec", "Error shape standardized"]
    if "idempot" in t or "settlement" in t:
        base = ["Settlement can be safely re-run", "No double-pay outcomes in tests", "Audit log recorded for settlement runs"]
    if "auth" in t:
        base = ["Auth strategy chosen", "Protected routes covered by middleware", "Token/session validated in tests"]
    if focus == "marketing" and ("launch" in t or "waitlist" in t):
        base = ["Launch timeline exists", "Assets list complete", "CTA + tracking links configured"]
    if focus == "legal" and ("privacy" in t or "terms" in t):
        base = ["Privacy Policy drafted", "Terms drafted", "Hosted/linked in-app"]
    return base

def make_need(section_id: str, title: str, idx: int) -> Dict:
    nid = f"{section_id}-{idx:02d}-{_slug(title)[:24]}"
    return {
        "id": nid,
        "title": title.strip(),
        "priority": _priority_for(title),
        "effort": _effort_for(title),
        "ownerRole": _owner_role(section_id),
        "acceptanceCriteria": _acceptance_for(title, section_id),
    }

def make_tasks_for_need(need: Dict) -> List[Dict]:
    # 3 tasks per need, deterministic
    nid = need["id"]
    role = need["ownerRole"]
    title = need["title"]
    pr = need["priority"]
    effort = need["effort"]

    base_hours = {"S": 2, "M": 5, "L": 10}[effort]
    bump = 2 if pr == "P0" else (1 if pr == "P1" else 0)

    tasks = [
        {
            "id": f"{nid}-t1",
            "title": f"Draft: {title}",
            "status": "todo",
            "ownerRole": role,
            "estimateHours": base_hours,
            "linkedNeedId": nid
        },
        {
            "id": f"{nid}-t2",
            "title": f"Implement/Apply: {title}",
            "status": "todo",
            "ownerRole": role,
            "estimateHours": base_hours + bump,
            "linkedNeedId": nid
        },
        {
            "id": f"{nid}-t3",
            "title": f"Validate ACs: {title}",
            "status": "todo",
            "ownerRole": role,
            "estimateHours": max(1, base_hours//2),
            "linkedNeedId": nid
        }
    ]
    return tasks

def extract_need_titles(focus: str, text: str) -> List[str]:
    focus = (focus or "general").lower()
    ls = _clean_lines(text)
    blob = " ".join(ls).lower()
    titles: List[str] = []

    # explicit patterns
    for ln in ls:
        if re.match(r"(?i)^(need|needs|todo|must|require|required|requires)\s*[:\-]", ln):
            titles.append(re.sub(r"(?i)^(need|needs|todo|must|require|required|requires)\s*[:\-]\s*", "", ln).strip())

    # focus rules (same spirit as V3, but titles only)
    if focus in ["infrastructure","infra"]:
        if "auth" in blob or "jwt" in blob or "cookie" in blob:
            titles.append("Define auth strategy (bearer vs cookie) and apply middleware consistently")
        if "dto" in blob or "contract" in blob:
            titles.append("Define canonical DTO spec shared across iOS + web + server")
        if "socket" in blob:
            titles.append("Define socket event contracts and version them")
        if "rate" in blob or "provider" in blob or "poll" in blob:
            titles.append("Provider adapters + rate-limit/backoff strategy")
        if "idempot" in blob or "settlement" in blob:
            titles.append("Lock down settlement idempotency (safe reruns; no double pay)")
        if "admin" in blob or "backfill" in blob:
            titles.append("Harden admin routes behind auth + audit logging")
        if "deploy" in blob or "env" in blob or "dotenv" in blob:
            titles.append("Standardize environment variables and config loading across modules")
        if not titles:
            titles.append("Confirm stack reality (current vs planned) and lock v1 infra choices")

    elif focus == "product":
        if "mvp" in blob:
            titles.append("Define MVP scope and acceptance criteria")
        if "flow" in blob or "onboarding" in blob:
            titles.append("Document core user flows (onboarding → primary action → retention loop)")
        if "ux" in blob or "ui" in blob or "wire" in blob:
            titles.append("Create UI map / wireframes for primary flows")
        if "role" in blob or "permission" in blob or "admin" in blob:
            titles.append("Define roles/permissions and which screens are gated")
        if not titles:
            titles.append("Clarify target user and the single most important job-to-be-done")

    elif focus in ["project_management","projectmanagement"]:
        if "milestone" in blob or "timeline" in blob:
            titles.append("Define milestones with dates and definition-of-done")
        if "risk" in blob:
            titles.append("Create a risk register and mitigation plan")
        if "task" in blob:
            titles.append("Break milestones into tasks with owners and dependencies")
        if not titles:
            titles.append("Create a 30/60/90 day execution plan with owners")

    elif focus == "finance":
        if any(k in blob for k in ["revenue","pricing","rake","fee"]):
            titles.append("Choose pricing/revenue model and document rationale")
        if "cost" in blob or "burn" in blob:
            titles.append("Estimate monthly burn + key cost drivers")
        if "forecast" in blob or "projection" in blob:
            titles.append("Build a simple 12-month forecast (best/base/worst)")
        if "valuation" in blob or "comparable" in blob:
            titles.append("List comparable companies and justify valuation range")
        if not titles:
            titles.append("Define how the business makes money and what the first paid transaction looks like")

    elif focus == "legal":
        if any(k in blob for k in ["entity","llc","c_corp","c-corp"]):
            titles.append("Decide entity structure and ownership/cap table assumptions")
        if any(k in blob for k in ["ip","trademark","copyright"]):
            titles.append("Capture IP plan: trademarks, brand assets, contributor IP assignment")
        if any(k in blob for k in ["privacy","terms","policy"]):
            titles.append("Draft Privacy Policy + Terms of Service for v1")
        if "compliance" in blob:
            titles.append("List compliance requirements and data retention policies")
        if not titles:
            titles.append("Identify IP, privacy, and liability requirements for launch")

    elif focus == "marketing":
        if "position" in blob or "positioning" in blob:
            titles.append("Define positioning statement and key differentiators")
        if any(k in blob for k in ["channel","discord","x "]):
            titles.append("Pick top 2 acquisition channels for v1 and define experiments")
        if any(k in blob for k in ["launch","waitlist","beta"]):
            titles.append("Create launch plan (timeline, assets, CTA, waitlist)")
        if "content" in blob:
            titles.append("Create content plan (3 pillars, cadence, distribution)")
        if not titles:
            titles.append("Define ICP and the 1-sentence pitch for the landing page")

    elif focus == "sales":
        if "icp" in blob:
            titles.append("Define ICP and qualification criteria")
        if "funnel" in blob or "pipeline" in blob:
            titles.append("Define funnel stages and conversion targets")
        if any(k in blob for k in ["outreach","email","dm"]):
            titles.append("Write outreach templates and tracking plan")
        if "crm" in blob:
            titles.append("Pick CRM/lightweight lead tracker for v1")
        if not titles:
            titles.append("Define how you will get the first 10 customers/users and measure conversion")

    elif focus == "analytics":
        if "kpi" in blob:
            titles.append("Define KPIs and weekly review cadence")
        if "event" in blob or "tracking" in blob:
            titles.append("Create tracking plan (events, properties, user ids)")
        if "dashboard" in blob:
            titles.append("Build a simple dashboard for core KPIs")
        if not titles:
            titles.append("Define success metrics for v1 and instrument core events")

    elif focus == "operations":
        if any(k in blob for k in ["release","deploy","stage"]):
            titles.append("Define release process and environments (dev/stage/prod)")
        if any(k in blob for k in ["support","feedback"]):
            titles.append("Define support workflow and feedback intake")
        if any(k in blob for k in ["reliability","uptime","monitor"]):
            titles.append("Set reliability targets + monitoring plan")
        if "runbook" in blob:
            titles.append("Write runbooks for critical failure scenarios")
        if not titles:
            titles.append("Define operating cadence (weekly review, incidents, backlog grooming)")

    # dedupe titles
    seen = set()
    out = []
    for t in titles:
        k = re.sub(r"\s+"," ",t.strip().lower())
        if k and k not in seen:
            seen.add(k)
            out.append(t.strip())
    return out
