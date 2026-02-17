# engine/lambda_handler.py

import base64
import json
import os
from typing import Any, Dict, Tuple

from engine.orchestrator import run_founder_engine


# ----------------------------
# Helpers
# ----------------------------

def _json_response(status_code: int, payload: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "*",
            "Access-Control-Allow-Methods": "OPTIONS,POST,GET",
        },
        "body": json.dumps(payload),
    }


def _safe_json_loads(s: Any, default: Any = None) -> Any:
    if s is None:
        return default
    if isinstance(s, (dict, list)):
        return s
    if not isinstance(s, str):
        return default
    s = s.strip()
    if not s:
        return default
    try:
        return json.loads(s)
    except Exception:
        return default


def _extract_body(event: Dict[str, Any]) -> Dict[str, Any]:
    """
    Supports:
    - Lambda test events where `event` is already the payload dict
    - API Gateway REST/HTTP APIs where payload is in event["body"]
    - Base64 body
    """
    # If event is already the payload (common in console tests)
    if "body" not in event and any(k in event for k in ("idea", "ideaName", "whitepaper", "whitepaperText")):
        return event

    body = event.get("body")
    if body is None:
        # Sometimes the test event is empty; treat it as empty payload
        return {}

    if event.get("isBase64Encoded") is True and isinstance(body, str):
        try:
            body = base64.b64decode(body).decode("utf-8", errors="replace")
        except Exception:
            # Fall through: try parsing raw
            pass

    parsed = _safe_json_loads(body, default={})
    return parsed if isinstance(parsed, dict) else {}


def _coerce_int(v: Any, default: int = 0) -> int:
    try:
        if v is None:
            return default
        if isinstance(v, bool):
            return default
        if isinstance(v, (int, float)):
            return int(v)
        if isinstance(v, str):
            v = v.strip().replace(",", "")
            if not v:
                return default
            return int(float(v))
        return default
    except Exception:
        return default


def _truthy(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v != 0
    if isinstance(v, str):
        return v.strip().lower() in ("1", "true", "t", "yes", "y", "on")
    return False


def _read_querystring_flag(event: Dict[str, Any], key: str) -> Any:
    # REST API
    q = event.get("queryStringParameters") or {}
    if isinstance(q, dict) and key in q:
        return q.get(key)

    # HTTP API v2: queryStringParameters still exists; also rawQueryString sometimes used
    q2 = event.get("rawQueryString")
    if isinstance(q2, str) and q2:
        # naive parse (no urllib dependency)
        parts = q2.split("&")
        for p in parts:
            if "=" in p:
                k, val = p.split("=", 1)
                if k == key:
                    return val
            elif p == key:
                return "true"

    return None


# ----------------------------
# Lambda Handler
# ----------------------------

def lambda_handler(event: Dict[str, Any], context) -> Dict[str, Any]:
    # CORS preflight
    method = (
        event.get("httpMethod")
        or (event.get("requestContext", {}).get("http", {}) or {}).get("method")
        or ""
    ).upper()

    if method == "OPTIONS":
        return {
            "statusCode": 200,
            "headers": {
                "Access-Control-Allow-Origin": "https://brianhtmlpages.s3.us-east-2.amazonaws.com",
                "Access-Control-Allow-Methods": "POST,OPTIONS",
                "Access-Control-Allow-Headers": "Content-Type,Authorization",
            },
            "body": "",
        }

    payload = _extract_body(event)

    # Inputs (body wins; then querystring; then defaults)
    idea = payload.get("idea") or payload.get("ideaName") or "UnknownIdea"
    whitepaper = payload.get("whitepaper") or payload.get("whitepaperText") or ""
    owner = payload.get("owner") or "Founder"

    idea_type = payload.get("idea_type") or payload.get("type") or "product"
    status = payload.get("status") or "prototype"
    stage = payload.get("stage") or "build"
    valuation = payload.get("valuation") or "$0"

    hours = _coerce_int(payload.get("hours", payload.get("hoursWorked")), default=0)
    contributors = _coerce_int(payload.get("contributors"), default=1) or 1

    # OpenAI mode:
    # - body.openai=true OR query ?openai=true OR env DEFAULT_OPENAI=true
    openai_flag = payload.get("openai", None)
    if openai_flag is None:
        openai_flag = _read_querystring_flag(event, "openai")
    if openai_flag is None:
        openai_flag = os.environ.get("DEFAULT_OPENAI", "false")

    use_openai = _truthy(openai_flag)

    # If OpenAI requested but key missing, fail fast with a clear error
    if use_openai and not os.environ.get("OPENAI_API_KEY"):
        return _json_response(
            400,
            {
                "ok": False,
                "error": "OPENAI_API_KEY is not set. Add it in Lambda Environment Variables (or disable openai).",
                "hint": "Set Handler to engine.lambda_handler.lambda_handler and re-deploy your zip after edits.",
            },
        )

    # Run engine
    try:
        blueprint_json_str, swift_seed_str = run_founder_engine(
            idea_name=idea,
            whitepaper=whitepaper,
            owner=owner,
            idea_type=idea_type,
            status=status,
            stage=stage,
            valuation=valuation,
            hours=hours,
            contributors=contributors,
            use_openai=use_openai,
            # optional new-style inputs still supported by orchestrator if you decide to use them later:
            # ctx={...},
            # whitepaper_text=whitepaper,
        )

        return _json_response(
            200,
            {
                "ok": True,
                "mode": "openai" if use_openai else "rules",
                "blueprint": json.loads(blueprint_json_str),
                "swiftSeed": swift_seed_str,
            },
        )

    except Exception as e:
        # Keep error readable in Lambda test console
        return _json_response(
            500,
            {
                "ok": False,
                "error": str(e),
                "mode": "openai" if use_openai else "rules",
            },
        )
