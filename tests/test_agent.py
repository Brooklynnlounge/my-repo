"""Runs the agent against a fake Claude API (no network, no key) to check the
request it sends and how it handles pause_turn, local tools and citations."""

import json

import anthropic
import httpx2 as httpx  # installed with the anthropic SDK (its fork of httpx)
import pytest

from m365_agent import agent as agent_mod
from m365_agent import service_health


def sse(blocks, stop_reason):
    events = [("message_start", {"type": "message_start", "message": {
        "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-5",
        "content": [], "stop_reason": None, "stop_sequence": None,
        "usage": {"input_tokens": 10, "output_tokens": 0}}})]
    for i, b in enumerate(blocks):
        if b["type"] == "text":
            events.append(("content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "text", "text": ""}}))
            events.append(("content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "text_delta", "text": b["text"]}}))
        elif b["type"] == "tool_use":
            start = {**b, "input": {}}
            events.append(("content_block_start", {"type": "content_block_start", "index": i, "content_block": start}))
            events.append(("content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "input_json_delta", "partial_json": json.dumps(b["input"])}}))
        else:
            events.append(("content_block_start", {"type": "content_block_start", "index": i, "content_block": b}))
        events.append(("content_block_stop", {"type": "content_block_stop", "index": i}))
    events.append(("message_delta", {"type": "message_delta", "delta": {"stop_reason": stop_reason, "stop_sequence": None}, "usage": {"output_tokens": 5}}))
    events.append(("message_stop", {"type": "message_stop"}))
    return "".join(f"event: {e}\ndata: {json.dumps(d)}\n\n" for e, d in events)


LEARN_URL = "https://learn.microsoft.com/troubleshoot/exchange/email-delivery/ndr/fix-error-code-550-5-7-708"

TURNS = [
    # 1: Learn MCP search, then the server pauses the turn.
    ([
        {"type": "mcp_tool_use", "id": "mcptoolu_1", "name": "microsoft_docs_search", "server_name": "microsoft-learn", "input": {"query": "550 5.7.708"}},
        {"type": "mcp_tool_result", "tool_use_id": "mcptoolu_1", "is_error": False,
         "content": [{"type": "text", "text": json.dumps({"results": [{"title": "Fix NDR 550 5.7.708", "contentUrl": LEARN_URL}]})}]},
    ], "pause_turn"),
    # 2: resumed; asks for tenant service health (a local tool).
    ([{"type": "tool_use", "id": "toolu_1", "name": "get_tenant_service_health", "input": {"service": "Exchange Online", "include_resolved": False}}], "tool_use"),
    # 3: final answer with one real and one invented link.
    ([{"type": "text", "text": f"**Summary** Tenant is on the high-risk delivery pool [1].\n\n**Sources**\n[1] Fix NDR - {LEARN_URL}\n[2] Made up - https://support.microsoft.com/kb/123"}], "end_turn"),
]


@pytest.fixture
def fake_api(monkeypatch):
    for k in ("M365_TENANT_ID", "M365_CLIENT_ID", "M365_CLIENT_SECRET"):
        monkeypatch.setenv(k, "x")
    monkeypatch.setattr(service_health, "get_tenant_service_health",
                        lambda service, include_resolved: {"count": 0, "issues": []})
    requests = []

    def handler(request: httpx.Request):
        body = json.loads(request.content)
        requests.append((request, body))
        blocks, stop = TURNS[len(requests) - 1]
        return httpx.Response(200, headers={"content-type": "text/event-stream"}, text=sse(blocks, stop))

    client = anthropic.Anthropic(api_key="test", base_url="http://fake", http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    return client, requests


def test_full_loop(fake_api):
    client, requests = fake_api
    events = []
    a = agent_mod.SupportAgent(client, on_event=events.append)
    answer = a.ask("User gets NDR 550 5.7.708 when sending to external recipients")

    assert len(requests) == 3
    req, body = requests[0]
    beta = req.headers["anthropic-beta"]
    assert "mcp-client-2025-11-20" in beta and "server-side-fallback-2026-07-01" in beta
    assert body["model"] == "claude-opus-5-5"
    assert body["fallbacks"] == "default"
    assert body["thinking"] == {"type": "adaptive"}
    assert {s["name"] for s in body["mcp_servers"]} == {"microsoft-learn", "m365-roadmap"}
    types = [t.get("type", t.get("name")) for t in body["tools"]]
    assert "web_search_20260318" in types and "mcp_toolset" in types
    assert any(t.get("name") == "get_tenant_service_health" for t in body["tools"])

    # pause_turn: resumed with the paused assistant turn last and no extra user message.
    assert requests[1][1]["messages"][-1]["role"] == "assistant"
    # local tool result sent back
    last_user = requests[2][1]["messages"][-1]
    assert last_user["role"] == "user" and last_user["content"][0]["type"] == "tool_result"

    assert answer.stop_reason == "end_turn"
    assert answer.unverified_links == ["https://support.microsoft.com/kb/123"]
    assert "verify them before sharing" in answer.render()
    assert any("microsoft_docs_search" in e for e in events)


def test_no_tenant_tool_without_config(monkeypatch):
    for k in ("M365_TENANT_ID", "M365_CLIENT_ID", "M365_CLIENT_SECRET"):
        monkeypatch.delenv(k, raising=False)
    a = agent_mod.SupportAgent(anthropic.Anthropic(api_key="test"))
    assert not any(t.get("name") == "get_tenant_service_health" for t in a.tools)
