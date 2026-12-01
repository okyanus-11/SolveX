from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from solvex.ai.service import AIConfig, AIError, AIExplainer
from solvex.app.dependencies import build_services


def _outcome():
    return build_services().question_service.solve("3x - 7 = 11")


def test_ai_is_disabled_by_default(monkeypatch) -> None:
    monkeypatch.delenv("SOLVEX_AI_ENABLED", raising=False)
    explainer = AIExplainer()
    assert not explainer.available
    with pytest.raises(AIError):
        explainer.explain(_outcome())


def test_remote_http_endpoint_is_rejected(monkeypatch) -> None:
    monkeypatch.setenv("SOLVEX_AI_ENABLED", "1")
    monkeypatch.setenv("SOLVEX_AI_BASE_URL", "http://example.com/v1")
    monkeypatch.setenv("SOLVEX_AI_MODEL", "test-model")
    config = AIConfig.from_environment()
    assert config.enabled is False
    assert "https" in config.status


def test_ai_explanation_uses_openai_compatible_response(monkeypatch) -> None:
    captured: dict[str, object] = {}

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            captured["body"] = json.loads(self.rfile.read(length))
            captured["authorization"] = self.headers.get("Authorization")
            body = json.dumps(
                {"choices": [{"message": {"content": "Add seven, then divide by three."}}]}
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_args) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base_url = f"http://127.0.0.1:{server.server_port}/v1"
        monkeypatch.setenv("SOLVEX_AI_ENABLED", "1")
        monkeypatch.setenv("SOLVEX_AI_BASE_URL", base_url)
        monkeypatch.setenv("SOLVEX_AI_MODEL", "test-model")
        monkeypatch.setenv("SOLVEX_AI_API_KEY", "test-key")
        explainer = AIExplainer()
        assert explainer.available
        explanation = explainer.explain(_outcome())
        assert explanation.text == "Add seven, then divide by three."
        assert explanation.model == "test-model"
        assert captured["authorization"] == "Bearer test-key"
        body = captured["body"]
        assert isinstance(body, dict)
        assert body["model"] == "test-model"
        assert "Final answer" in body["messages"][1]["content"]
    finally:
        server.shutdown()
        server.server_close()
