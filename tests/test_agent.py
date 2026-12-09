"""Offline tests: a fake client stands in for the Claude API, so no key or network is needed."""

import json
import pathlib
from types import SimpleNamespace as NS

import pytest

from m365_concierge import Concierge, ConciergeError, Resolution
from m365_concierge.render import to_markdown

ROOT = pathlib.Path(__file__).resolve().parent.parent

SAMPLE_RESOLUTION = {
    "summary": "Outbound mail is rejected with 550 5.7.708 for a brand-new tenant.",
    "known_issue": "Not found",
    "product_area": "Exchange Online",
    "severity": "critical",
    "likely_causes": [
        {"cause": "New tenant with low sending reputation", "likelihood": "high",
         "evidence": "Tenant created last week; all outbound mail bounces."}
    ],
    "clarifying_questions": ["Did you add a custom domain yet?"],
    "troubleshooting_steps": [
        {"title": "Check Service health", "detail": "Admin center > Health > Service health.",
         "command": "", "expected_result": "No active incident.", "if_it_fails": "Follow the incident."},
        {"title": "Check the sender", "detail": "Confirm the mailbox exists.",
         "command": "Get-Mailbox -Identity user@contoso.com", "expected_result": "Mailbox found.",
         "if_it_fails": "Recreate the mailbox."},
    ],
    "resolution": "Open a Microsoft support request to have the tenant's sending limits reviewed.",
    "escalation": {"needed": True, "when": "Now; only Microsoft can lift this block.",
                   "what_to_collect": ["Full NDR", "Tenant ID"]},
    "references": [{"title": "Fix NDR 5.7.708", "url": "https://learn.microsoft.com/x"}],
    "customer_reply": "Hi, we're on it.",
    "confidence": "high",
    "assumptions": ["The tenant uses only Exchange Online."],
}


def message(content, stop_reason="end_turn"):
    return NS(content=content, stop_reason=stop_reason, stop_details=None)


def text(t):
    return NS(type="text", text=t)


class FakeStream:
    def __init__(self, msg):
        self.msg = msg

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def get_final_message(self):
        return self.msg


class FakeMessages:
    def __init__(self, research_msgs, parsed):
        self.research_msgs = list(research_msgs)
        self.parsed = parsed
        self.stream_calls = []
        self.parse_calls = []

    def stream(self, **kwargs):
        self.stream_calls.append(kwargs)
        return FakeStream(self.research_msgs.pop(0))

    def parse(self, **kwargs):
        self.parse_calls.append(kwargs)
        return self.parsed


def fake_client(research_msgs, parsed):
    msgs = FakeMessages(research_msgs, parsed)
    return NS(beta=NS(messages=msgs)), msgs


def parsed_ok():
    r = Resolution.model_validate(SAMPLE_RESOLUTION)
    return NS(parsed_output=r, stop_reason="end_turn", stop_details=None, content=[])


def test_resolve_happy_path_researches_structures_and_checks_links():
    search = {"type": "web_search_tool_result",
              "content": [{"url": "https://support.microsoft.com/b"}]}
    client, msgs = fake_client([message([search, text("Notes: likely new tenant.")])], parsed_ok())

    result = Concierge(client=client).resolve("  mail bounces 550 5.7.708  ")

    assert result.resolution.product_area.value == "Exchange Online"
    assert result.sources == ["https://support.microsoft.com/b"]
    # The sample answer cites learn.microsoft.com/x, which research never saw.
    assert result.unverified_links == ["https://learn.microsoft.com/x"]
    assert "new tenant" in result.research_notes
    call = msgs.stream_calls[0]
    assert call["model"] == "claude-opus-5-5"
    names = {t.get("name") or t.get("mcp_server_name") for t in call["tools"]}
    assert {"web_search", "web_fetch", "microsoft-learn", "m365-roadmap"} <= names
    assert {s["name"] for s in call["mcp_servers"]} == {"microsoft-learn", "m365-roadmap"}
    assert "mcp-client-2025-11-20" in call["betas"]
    assert call["fallbacks"] == "default"
    # The playbooks and system prompt are in the research prompt.
    assert "<playbook name=\"exchange-outlook\">" in call["system"]
    assert "Connect-MsolService" in call["system"]
    content = msgs.parse_calls[0]["messages"][0]["content"]
    assert "550 5.7.708" in content and "new tenant" in content


def test_pause_turn_is_resumed():
    first = message([text("Searching...")], stop_reason="pause_turn")
    second = message([text("Done researching.")])
    client, msgs = fake_client([first, second], parsed_ok())

    result = Concierge(client=client).resolve("Teams error caa20002")

    assert len(msgs.stream_calls) == 2
    resumed = msgs.stream_calls[1]["messages"]
    assert resumed[-1]["role"] == "assistant"
    assert result.research_notes == "Done researching."


def test_local_service_health_tool_runs(monkeypatch):
    for k in ("M365_TENANT_ID", "M365_CLIENT_ID", "M365_CLIENT_SECRET"):
        monkeypatch.setenv(k, "x")
    from m365_concierge import service_health
    monkeypatch.setattr(service_health, "get_tenant_service_health",
                        lambda service, include_resolved: {"count": 0, "issues": []})
    call = NS(type="tool_use", id="tu_1", name="get_tenant_service_health",
              input={"service": "Exchange Online", "include_resolved": False})
    client, msgs = fake_client([message([call], stop_reason="tool_use"), message([text("No incident.")])],
                               parsed_ok())
    result = Concierge(client=client).resolve("mail is down for everyone")
    sent = msgs.stream_calls[1]["messages"][-1]["content"][0]
    assert sent["tool_use_id"] == "tu_1" and '"count": 0' in sent["content"]
    assert result.research_notes == "No incident."


def test_no_research_sends_no_tools():
    client, msgs = fake_client([message([text("From memory.")])], parsed_ok())
    Concierge(client=client, research=False).resolve("Outlook keeps asking for a password")
    assert "tools" not in msgs.stream_calls[0]
    assert "mcp_servers" not in msgs.stream_calls[0]
    assert "turned off" in msgs.stream_calls[0]["system"]


def test_refusal_raises():
    client, _ = fake_client([message([], stop_reason="refusal")], parsed_ok())
    with pytest.raises(ConciergeError, match="declined"):
        Concierge(client=client).resolve("ticket")


def test_empty_ticket_raises():
    client, _ = fake_client([], parsed_ok())
    with pytest.raises(ConciergeError, match="empty"):
        Concierge(client=client).resolve("   ")


def test_unparsed_output_raises():
    bad = NS(parsed_output=None, stop_reason="end_turn", stop_details=None, content=[])
    client, _ = fake_client([message([text("notes")])], bad)
    with pytest.raises(ConciergeError, match="structured"):
        Concierge(client=client).resolve("ticket")


def test_markdown_render_includes_key_sections():
    md = to_markdown(Resolution.model_validate(SAMPLE_RESOLUTION))
    for heading in ["## Most likely fix", "## Troubleshooting steps", "## Escalation",
                    "## References", "## Assumptions", "## Reply to the customer"]:
        assert heading in md
    assert "Get-Mailbox -Identity user@contoso.com" in md


def test_sample_tickets_are_well_formed():
    samples = json.loads((ROOT / "samples" / "tickets.json").read_text(encoding="utf-8"))
    assert 10 <= len(samples) <= 20
    areas = {a.value for a in Resolution.model_fields["product_area"].annotation}
    ids = set()
    for s in samples:
        assert s["id"] not in ids
        ids.add(s["id"])
        assert s["ticket"].strip()
        assert s["expected_product_area"] in areas
        assert s["expected_keywords"] and all(group for group in s["expected_keywords"])
