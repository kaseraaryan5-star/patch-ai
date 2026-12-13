import hashlib
import hmac

from fastapi.testclient import TestClient

from patch_ai.webhook import app


def post(monkeypatch, signing_key):
    monkeypatch.setenv("GITHUB_WEBHOOK_SECRET", "test-secret")
    body = b'{"action": "opened"}'
    digest = hmac.new(signing_key, body, hashlib.sha256).hexdigest()
    headers = {"X-Hub-Signature-256": f"sha256={digest}",
               "X-GitHub-Event": "pull_request"}
    return TestClient(app).post("/webhook", content=body, headers=headers)


def test_accepts_signed_request(monkeypatch):
    assert post(monkeypatch, b"test-secret").json() == {"status": "accepted"}


def test_rejects_wrong_signature(monkeypatch):
    assert post(monkeypatch, b"wrong").status_code == 401
