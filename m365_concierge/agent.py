"""Paste a Microsoft 365 ticket, get a researched, structured resolution.

Two calls to Claude:
1. Research: Claude searches Microsoft's documentation (web search and web fetch,
   limited to microsoft.com by default) and writes research notes.
2. Structure: Claude turns the ticket and the notes into a validated Resolution.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Sequence

import anthropic

from .prompts import RESEARCH_SYSTEM, STRUCTURE_SYSTEM
from .schema import Resolution

MODEL = "claude-opus-5-5"
FALLBACK_BETA = "server-side-fallback-2026-07-01"
DEFAULT_ALLOWED_DOMAINS = ["microsoft.com"]
MAX_PAUSE_RESUMES = 5


class ConciergeError(RuntimeError):
    """Raised when Claude declines or the response can't be used."""


@dataclass
class Result:
    resolution: Resolution
    research_notes: str
    sources: List[str] = field(default_factory=list)


def _text_of(message) -> str:
    return "\n".join(b.text for b in message.content if getattr(b, "type", None) == "text").strip()


def _sources_of(messages: Sequence) -> List[str]:
    """Collect URLs Claude actually retrieved, from web search and web fetch results."""
    urls: List[str] = []
    for message in messages:
        for block in message.content:
            btype = getattr(block, "type", None)
            content = getattr(block, "content", None)
            if btype == "web_search_tool_result" and isinstance(content, list):
                urls.extend(r.url for r in content if getattr(r, "url", None))
            elif btype == "web_fetch_tool_result" and getattr(content, "url", None):
                urls.append(content.url)
    seen = set()
    return [u for u in urls if not (u in seen or seen.add(u))]


def _check_refusal(message) -> None:
    if message.stop_reason == "refusal":
        details = getattr(message, "stop_details", None)
        reason = getattr(details, "explanation", None) or "no reason given"
        raise ConciergeError(f"Claude declined this ticket ({reason}).")


class Concierge:
    def __init__(
        self,
        client: Optional[anthropic.Anthropic] = None,
        model: str = MODEL,
        allowed_domains: Optional[List[str]] = None,
        research: bool = True,
        effort: str = "high",
    ):
        self.client = client or anthropic.Anthropic()
        self.model = model
        self.allowed_domains = allowed_domains or list(DEFAULT_ALLOWED_DOMAINS)
        self.research_enabled = research
        self.effort = effort

    # Phase 1 -------------------------------------------------------------
    def research(self, ticket: str) -> tuple[str, List[str]]:
        tools = []
        if self.research_enabled:
            tools = [
                {
                    "type": "web_search_20260318",
                    "name": "web_search",
                    "max_uses": 6,
                    "allowed_domains": self.allowed_domains,
                },
                {
                    "type": "web_fetch_20260318",
                    "name": "web_fetch",
                    "max_uses": 4,
                    "allowed_domains": self.allowed_domains,
                },
            ]
        system = RESEARCH_SYSTEM
        if not self.research_enabled:
            system += (
                "\nWeb research is turned off for this run. Work from your own knowledge, "
                "say clearly that nothing was checked against live documentation, and do "
                "not give URLs.\n"
            )

        messages = [{"role": "user", "content": f"Customer ticket:\n\n{ticket}"}]
        responses = []
        for _ in range(MAX_PAUSE_RESUMES + 1):
            kwargs = dict(
                model=self.model,
                max_tokens=32000,
                system=system,
                messages=messages,
                thinking={"type": "adaptive"},
                output_config={"effort": self.effort},
                betas=[FALLBACK_BETA],
                fallbacks="default",
            )
            if tools:
                kwargs["tools"] = tools
            with self.client.beta.messages.stream(**kwargs) as stream:
                response = stream.get_final_message()
            responses.append(response)
            _check_refusal(response)
            if response.stop_reason != "pause_turn":
                break
            # A long server-tool turn paused; send it back so the server continues it.
            messages = messages + [{"role": "assistant", "content": response.content}]
        else:
            raise ConciergeError("Research did not finish after several resumes.")

        notes = "\n\n".join(t for t in (_text_of(r) for r in responses) if t)
        if not notes:
            raise ConciergeError("Research came back empty.")
        return notes, _sources_of(responses)

    # Phase 2 -------------------------------------------------------------
    def structure(self, ticket: str, notes: str, sources: List[str]) -> Resolution:
        source_list = "\n".join(f"- {u}" for u in sources) or "(none)"
        response = self.client.beta.messages.parse(
            model=self.model,
            max_tokens=16000,
            system=STRUCTURE_SYSTEM,
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"<ticket>\n{ticket}\n</ticket>\n\n"
                        f"<research_notes>\n{notes}\n</research_notes>\n\n"
                        f"<retrieved_urls>\n{source_list}\n</retrieved_urls>"
                    ),
                }
            ],
            output_config={"effort": "medium"},
            output_format=Resolution,
            betas=[FALLBACK_BETA],
            fallbacks="default",
        )
        _check_refusal(response)
        if response.stop_reason == "max_tokens":
            raise ConciergeError("The structured answer was cut off; try a shorter ticket.")
        if response.parsed_output is None:
            raise ConciergeError("Claude did not return a valid structured resolution.")
        return response.parsed_output

    def resolve(self, ticket: str) -> Result:
        ticket = ticket.strip()
        if not ticket:
            raise ConciergeError("The ticket is empty.")
        notes, sources = self.research(ticket)
        return Result(self.structure(ticket, notes, sources), notes, sources)
