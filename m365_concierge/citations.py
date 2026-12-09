"""Check that the links in an answer came from the research, not from memory.

The model is told to cite only URLs it saw in tool results. This module verifies
that after the fact: it collects every URL from tool-result blocks in the
conversation, then flags any URL in the final answer that isn't among them.
"""

from __future__ import annotations

import json
import re
from typing import Any, Iterable
from urllib.parse import urlsplit, urlunsplit

URL_RE = re.compile(r"https?://[^\s<>\"'`\])}\\]+")
# learn.microsoft.com/en-us/foo and learn.microsoft.com/foo are the same page.
LOCALE_RE = re.compile(r"^/[a-z]{2}-[a-z]{2,4}(?=/)", re.IGNORECASE)


def normalize(url: str) -> str:
    url = url.rstrip(".,;:!?*")
    parts = urlsplit(url)
    host = parts.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    path = LOCALE_RE.sub("", parts.path).rstrip("/").lower()
    # Query strings such as ?view=o365-worldwide don't change which page it is.
    return urlunsplit(("https", host, path, "", ""))


def find_urls(text: str) -> list[str]:
    return [u.rstrip(".,;:!?*") for u in URL_RE.findall(text)]


def _to_plain(block: Any) -> Any:
    if hasattr(block, "model_dump"):
        return block.model_dump(mode="json")
    return block


def urls_from_tool_results(blocks: Iterable[Any]) -> set[str]:
    """Normalized URLs from every *tool_result block (web search, web fetch, MCP, client tools)."""
    seen: set[str] = set()
    for block in blocks:
        plain = _to_plain(block)
        if not isinstance(plain, dict):
            continue
        if str(plain.get("type", "")).endswith("tool_result"):
            for url in find_urls(json.dumps(plain)):
                seen.add(normalize(url))
    return seen


def unverified_links(answer: str, researched: set[str]) -> list[str]:
    """URLs in the answer that never appeared in a tool result."""
    out: list[str] = []
    for url in find_urls(answer):
        if normalize(url) not in researched and url not in out:
            out.append(url)
    return out
