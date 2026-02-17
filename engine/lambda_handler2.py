import json
import base64
import traceback

from orchestrator import run_founder_engine

ALLOWED_ORIGIN = "https://brianhtmlpages.s3.us-east-2.amazonaws.com"


def _resp2(status: int, body_obj: dict, origin: str = ALLOWED_ORIGIN):
    return {
        "statusCode": status,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Methods": "OPTIONS,POST,GET",
            "Access-Control-Allow-Headers": "Content-Type,Authorization,X-Requested-With",
        },
        "body": json.dumps(body_obj),
    }


def _get_method2(event: dict) -> str:
    # HTTP API (payload v2.0)
    m = (event.get("requestContext", {}).get("http", {}) or {}).get("method")
    if m:
        return m.upper()

    # REST API (payload v1.0)
    m = event.get("httpMethod")
    if m:
        return str(m).upper()

    # Lambda console tests often omit method
    return "POST"


def _parse_event_body(event) -> dict:
    body = event.get("body")
    if body is None:
        return {}

    if event.get("isBase64Encoded"):
        body = base64.b64decode(body).decode("utf-8", errors="replace")

    if isinstance(body, dict):
        return body

    if isinstance(body, str) and body.strip():
        return json.loads(body)

    return {}


def lambda_handler2(event, context):
    try:
        method = _get_method(event)

        # CORS preflight
        if method == "OPTIONS":
            return _resp(200, {"ok": True})

        payload = _parse_event_body(event)

        # ---- Normalize request fields ----
        idea_name = payload.get("ideaName") or payload.get("idea") or payload.get("name")
        owner = payload.get("owner") or payload.get("founder") or "Founder"
        whitepaper_text = payload.get("whitepaperText") or payload.get("whitepaper") or ""
        use_openai = bool(payload.get("useOpenAI") or payload.get("use_openai") or False)

        if not idea_name or not str(idea_name).strip():
            return _resp(
                400,
                {
                    "ok": False,
                    "error": "Missing required field: ideaName",
                    "example": {
                        "ideaName": "IdeaShop",
                        "owner": "Brian Rogers",
                        "whitepaperText": "hi",
                        "useOpenAI": False
                    }
                }
            )

        # Optional extras
        valuation = payload.get("valuation") or "$0"
        hours = payload.get("hoursWorked") or payload.get("hours") or 0
        contributors = payload.get("contributors") or 1
        idea_type = payload.get("ideaType") or payload.get("type") or "product"
        status = payload.get("status") or "prototype"
        stage = payload.get("stage") or "build"

        ctx = {
            "idea": str(idea_name),
            "owner": str(owner),
            "valuation": str(valuation),
            "hoursWorked": int(hours) if str(hours).isdigit() else 0,
            "contributors": int(contributors) if str(contributors).isdigit() else 1,
            "type": str(idea_type),
            "status": str(status),
            "stage": str(stage),
        }

        blueprint_json_str, swift_seed = run_founder_engine(
            ctx=ctx,
            whitepaper_text=str(whitepaper_text),
            use_openai=use_openai
        )

        try:
            blueprint_obj = json.loads(blueprint_json_str)
        except Exception:
            blueprint_obj = {"raw": blueprint_json_str}

        return _resp(
            200,
            {
                "ok": True,
                "inputs": {
                    "ideaName": ctx["idea"],
                    "owner": ctx["owner"],
                    "useOpenAI": use_openai
                },
                "outputs": {
                    "blueprint": blueprint_obj,
                    "swiftSeed": swift_seed
                }
            }
        )

    except Exception as e:
        return _resp(
            500,
            {
                "ok": False,
                "error": str(e),
                "trace": traceback.format_exc(),
            }
        )
