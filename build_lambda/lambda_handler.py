import json
import traceback

# IMPORTANT: orchestrator.py must be in the SAME folder level as this file in the zip
import orchestrator


ALLOWED_ORIGIN = "https://brianhtmlpages.s3.us-east-2.amazonaws.com"

def _cors_headers():
    return {
        "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
        "Access-Control-Allow-Methods": "POST,OPTIONS",
        "Access-Control-Allow-Headers": "content-type,authorization,x-api-key,x-amz-date,x-amz-security-token",
        "Access-Control-Max-Age": "600",
        "Content-Type": "application/json",
    }


def _response(status_code: int, body_obj):
    return {
        "statusCode": status_code,
        "headers": _cors_headers(),
        "body": json.dumps(body_obj),
    }


def _get_method(event):
    # HTTP API v2
    rc = event.get("requestContext") or {}
    http = rc.get("http") or {}
    if "method" in http:
        return http.get("method")
    # REST API v1 fallback
    return event.get("httpMethod")


def _get_path(event):
    # HTTP API v2
    return event.get("rawPath") or event.get("path") or ""


def _get_json_body(event):
    body = event.get("body")
    if body is None:
        return {}
    if event.get("isBase64Encoded"):
        # Avoid importing base64 unless needed
        import base64
        body = base64.b64decode(body).decode("utf-8", errors="replace")
    if isinstance(body, (dict, list)):
        return body
    body = str(body).strip()
    if not body:
        return {}
    return json.loads(body)


def lambda_handler(event, context):
    try:
        method = (_get_method(event) or "").upper()
        path = _get_path(event)

        # Preflight
        if method == "OPTIONS":
            return {
                "statusCode": 204,
                "headers": _cors_headers(),
                "body": "",
            }

        # Your API Gateway route should be POST /generate (route)
        # With a stage named "generate", full URL becomes /generate/generate
        if method != "POST":
            return _response(405, {"error": "Method not allowed", "method": method})

        payload = _get_json_body(event)

        # Accept both naming styles
        idea_name = payload.get("ideaName") or payload.get("idea_name") or "Untitled"
        owner = payload.get("owner") or "Unknown"
        whitepaper = payload.get("whitepaperText") or payload.get("whitepaper") or ""
        use_openai = bool(payload.get("useOpenAI") or payload.get("use_openai") or False)

        # Orchestrator supports ctx={...} style
        ctx = {
            "idea_name": idea_name,
            "owner": owner,
            "use_openai": use_openai,
        }

        result = orchestrator.run_founder_engine(
            ctx=ctx,
            whitepaper_text=whitepaper,
            use_openai=use_openai,
        )

        return _response(200, {
            "ok": True,
            "inputs": {
                "ideaName": idea_name,
                "owner": owner,
                "useOpenAI": use_openai,
            },
            "result": result,
        })

    except Exception as e:
        # Print full traceback to CloudWatch
        print("ERROR:", str(e))
        print(traceback.format_exc())
        return _response(500, {
            "ok": False,
            "error": str(e),
        })
