import json
import os
import base64
import traceback

# IMPORTANT: make sure orchestrator.py and its folders (agents/, engine/, etc.) are inside the same Lambda zip
from orchestrator import run_founder_engine

ALLOWED_ORIGIN = os.getenv(
    "ALLOWED_ORIGIN",
    "https://brianhtmlpages.s3.us-east-2.amazonaws.com"
)

def _resp(status_code: int, body_obj: dict | list | str, origin: str | None = None):
    if isinstance(body_obj, (dict, list)):
        body = json.dumps(body_obj)
    else:
        body = str(body_obj)

    headers = {
        "Content-Type": "application/json",
        "Access-Control-Allow-Origin": origin or ALLOWED_ORIGIN,
        "Access-Control-Allow-Methods": "POST,OPTIONS",
        "Access-Control-Allow-Headers": "content-type,authorization,x-api-key,x-amz-date,x-amz-security-token",
        "Access-Control-Max-Age": "600",
    }
    return {"statusCode": status_code, "headers": headers, "body": body}

def lambda_handler(event, context):
    # ---- CORS origin echo (optional) ----
    req_headers = event.get("headers") or {}
    origin = req_headers.get("origin") or req_headers.get("Origin")

    # If you want to strictly allow only your S3 origin, enforce it here:
    if origin and origin != ALLOWED_ORIGIN:
        # still return CORS headers so browser can read the error
        return _resp(403, {"error": "Origin not allowed", "origin": origin}, origin=origin)

    # ---- Preflight ----
    method = (event.get("requestContext", {}).get("http", {}).get("method")
              or event.get("httpMethod")
              or "").upper()

    if method == "OPTIONS":
        return _resp(204, "", origin=origin)

    if method != "POST":
        return _resp(405, {"error": "Method not allowed", "method": method}, origin=origin)

    # ---- Parse JSON body ----
    try:
        body_raw = event.get("body") or ""
        if event.get("isBase64Encoded"):
            body_raw = base64.b64decode(body_raw).decode("utf-8", errors="replace")

        payload = json.loads(body_raw) if body_raw else {}
    except Exception:
        return _resp(400, {"error": "Invalid JSON body"}, origin=origin)

    idea_name = payload.get("ideaName") or "Untitled"
    owner = payload.get("owner") or "Unknown"
    whitepaper_text = payload.get("whitepaperText") or ""
    use_openai = bool(payload.get("useOpenAI", False))

    # Optional fields (safe defaults)
    valuation = payload.get("valuation") or "$0"
    hours = int(payload.get("hours", 0) or 0)
    contributors = int(payload.get("contributors", 1) or 1)

    try:
        # run_founder_engine returns: (idea_json_dict, swift_seed_str)
        idea_json, swift_seed = run_founder_engine(
            idea_name=idea_name,
            owner=owner,
            valuation=valuation,
            hours=hours,
            contributors=contributors,
            whitepaper_text=whitepaper_text,
            use_openai=use_openai
        )

        # Return a shape your HTML can render easily
        return _resp(200, {
            "status": "ok",
            "ideaName": idea_name,
            "outputs": {
                "blueprint": idea_json,
                "swiftSeed": swift_seed
            }
        }, origin=origin)

    except Exception as e:
        # log full traceback to CloudWatch
        print("ERROR:", str(e))
        print(traceback.format_exc())

        return _resp(500, {
            "error": "Internal Server Error",
            "details": str(e)
        }, origin=origin)
