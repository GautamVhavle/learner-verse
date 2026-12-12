import json

import httpx
import pytest

from app.core import ai_provider


@pytest.mark.asyncio
async def test_call_chat_completion_uses_opencode_go_chat_completions(monkeypatch):
    captured: dict = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["headers"] = request.headers
        captured["json"] = json.loads(request.content)
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "hello from Go"}}]},
        )

    real_client = httpx.AsyncClient

    def client_factory(**kwargs):
        return real_client(transport=httpx.MockTransport(handler), **kwargs)

    monkeypatch.setattr(ai_provider.settings, "OPENCODE_GO_API_KEY", "test-key")
    monkeypatch.setattr(ai_provider.settings, "OPENCODE_MODEL", "deepseek-v4.1-flash")
    monkeypatch.setattr(ai_provider.httpx, "AsyncClient", client_factory)

    result = await ai_provider.call_chat_completion(
        [{"role": "user", "content": "hello"}], session_id="stable-thread"
    )

    assert result == "hello from Go"
    assert captured["url"] == "https://opencode.ai/inference/go/openai/v1/chat/completions"
    assert captured["headers"]["authorization"] == "Bearer test-key"
    assert captured["headers"]["x-opencode-session"] == "stable-thread"
    assert captured["headers"]["user-agent"] == "learner-verse/0.1.0"
    assert captured["json"] == {
        "model": "deepseek-v4.1-flash",
        "messages": [{"role": "user", "content": "hello"}],
        "stream": False,
    }


def test_primary_headers_generate_session_id_and_exclude_legacy_provider_headers(monkeypatch):
    monkeypatch.setattr(ai_provider.settings, "OPENCODE_GO_API_KEY", "test-key")

    headers = ai_provider._build_headers()

    assert headers["Authorization"] == "Bearer test-key"
    assert headers["User-Agent"] == "learner-verse/0.1.0"
    assert headers["x-opencode-session"]
    assert "HTTP-Referer" not in headers
    assert "X-Title" not in headers
