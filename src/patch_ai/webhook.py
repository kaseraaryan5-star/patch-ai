import hashlib
import hmac
import json
import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request

load_dotenv()
app = FastAPI()


def valid_signature(body: bytes, header: str, secret: str) -> bool:
    expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), header.encode())


@app.post("/webhook")
async def webhook(request: Request) -> dict[str, str]:
    secret = os.environ.get("GITHUB_WEBHOOK_SECRET")
    if not secret:
        raise HTTPException(500, "Webhook secret not set")
    body = await request.body()
    if not valid_signature(body, request.headers.get("X-Hub-Signature-256", ""), secret):
        raise HTTPException(401, "Bad signature")
    if request.headers.get("X-GitHub-Event") != "pull_request":
        return {"status": "ignored"}
    if json.loads(body).get("action") not in {"opened", "synchronize", "reopened"}:
        return {"status": "ignored"}
    return {"status": "accepted"}
