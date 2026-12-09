"""The research loop.

Microsoft Learn (via its MCP server), the roadmap MCP server, web search and web
fetch are server-side tools: Anthropic's API calls them during the request, so
this loop only has to (a) resume paused turns, (b) run the optional tenant
service-health tool locally, and (c) check the citations at the end.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from typing import Any, Callable

import anthropic

from . import citations, service_health, sources
from .prompts import SYSTEM_PROMPT

MODEL = os.environ.get("M365_AGENT_MODEL", "claude-opus-5-5")
BETAS = ["mcp-client-2025-11-20", "server-side-fallback-2026-07-01"]
MAX_ROUNDS = 12  # API round trips per question, counting pause_turn resumes


@dataclass
class AgentAnswer:
    text: str
    sources_seen: int
    unverified_links: list[str] = field(default_factory=list)
    stop_reason: str | None = None
    notes: list[str] = field(default_factory=list)

    def render(self) -> str:
        out = self.text.rstrip()
        if self.unverified_links:
            out += "\n\n> Link check: these links did not appear in the research results, so verify them before sharing:\n"
            out += "\n".join(f"> - {u}" for u in self.unverified_links)
        for note in self.notes:
            out += f"\n\n> Note: {note}"
        return out


class SupportAgent:
    """One support case. Call ask() with the pasted issue, then follow_up() for more."""

    def __init__(
        self,
        client: anthropic.Anthropic | None = None,
        *,
        include_roadmap: bool = True,
        include_community: bool = False,
        effort: str = "high",
        on_event: Callable[[str], None] | None = None,
    ) -> None:
        self.client = client or anthropic.Anthropic()
        self.include_roadmap = include_roadmap
        self.messages: list[dict[str, Any]] = []
        self.effort = effort
        self.on_event = on_event or (lambda _msg: None)
        self.tools: list[dict[str, Any]] = sources.server_tools(include_roadmap, include_community)
        self.local_tools: dict[str, Callable[..., Any]] = {}
        if service_health.is_configured():
            self.tools.append({**service_health.TOOL_DEFINITION, "eager_input_streaming": True})
            self.local_tools["get_tenant_service_health"] = service_health.get_tenant_service_health
        self._seen_urls: set[str] = set()
        self._container_id: str | None = None

    # Public API -------------------------------------------------------------

    def ask(self, issue: str) -> AgentAnswer:
        self.messages.append(
            {"role": "user", "content": f"Customer issue, pasted by the support engineer:\n\n<issue>\n{issue.strip()}\n</issue>"}
        )
        return self._run()

    def follow_up(self, text: str) -> AgentAnswer:
        self.messages.append({"role": "user", "content": text})
        return self._run()

    # Loop ---------------------------------------------------------------------

    def _request(self) -> Any:
        kwargs: dict[str, Any] = dict(
            model=MODEL,
            max_tokens=64000,
            system=SYSTEM_PROMPT,
            messages=self.messages,
            tools=self.tools,
            mcp_servers=sources.mcp_servers(self.include_roadmap),
            thinking={"type": "adaptive"},
            output_config={"effort": self.effort},
            cache_control={"type": "ephemeral"},
            betas=BETAS,
            fallbacks="default",
        )
        if self._container_id:
            kwargs["container"] = self._container_id
        with self.client.beta.messages.stream(**kwargs) as stream:
            return stream.get_final_message()

    def _run(self) -> AgentAnswer:
        notes: list[str] = []
        response = None
        for _ in range(MAX_ROUNDS):
            response = self._request()
            container = getattr(response, "container", None)
            if container is not None and getattr(container, "id", None):
                self._container_id = container.id
            self._record(response.content)
            self.messages.append({"role": "assistant", "content": response.content})

            if response.stop_reason == "pause_turn":
                self.on_event("still researching…")
                continue
            if response.stop_reason == "tool_use":
                self.messages.append({"role": "user", "content": self._run_local_tools(response.content)})
                continue
            break
        else:
            notes.append("Research stopped after the round limit; the answer may be incomplete.")

        assert response is not None
        stop = response.stop_reason
        if stop == "refusal":
            notes.append("The model declined this request. Rephrase the issue without sensitive data and try again.")
        elif stop == "max_tokens":
            notes.append("The answer was cut off at the length limit.")

        text = "".join(b.text for b in response.content if getattr(b, "type", None) == "text")
        return AgentAnswer(
            text=text,
            sources_seen=len(self._seen_urls),
            unverified_links=citations.unverified_links(text, self._seen_urls),
            stop_reason=stop,
            notes=notes,
        )

    def _record(self, blocks: list[Any]) -> None:
        self._seen_urls |= citations.urls_from_tool_results(blocks)
        for b in blocks:
            t = getattr(b, "type", None)
            if t in ("server_tool_use", "mcp_tool_use"):
                name = getattr(b, "name", "tool")
                server = getattr(b, "server_name", None)
                inp = getattr(b, "input", {}) or {}
                query = inp.get("query") or inp.get("url") or ""
                self.on_event(f"{server + '/' if server else ''}{name}: {query}")

    def _run_local_tools(self, blocks: list[Any]) -> list[dict[str, Any]]:
        results = []
        for b in blocks:
            if getattr(b, "type", None) != "tool_use":
                continue
            fn = self.local_tools.get(b.name)
            inp = b.input if isinstance(b.input, dict) else {}
            if fn is None:
                content, is_error = f"Unknown tool {b.name}", True
            elif not _valid_service_health_input(inp):
                content, is_error = f"INVALID_INPUT: expected service (string) and include_resolved (boolean), got {json.dumps(inp)}", True
            else:
                self.on_event(f"{b.name}: {inp.get('service') or 'all services'}")
                try:
                    content, is_error = json.dumps(fn(**inp)), False
                except Exception as exc:  # report the failure to the model instead of crashing
                    content, is_error = f"{type(exc).__name__}: {exc}", True
            result = {"type": "tool_result", "tool_use_id": b.id, "content": content}
            if is_error:
                result["is_error"] = True
            results.append(result)
            self._seen_urls |= citations.urls_from_tool_results([result])
        return results


def _valid_service_health_input(inp: dict[str, Any]) -> bool:
    return isinstance(inp.get("service"), str) and isinstance(inp.get("include_resolved"), bool) and set(inp) == {
        "service",
        "include_resolved",
    }
