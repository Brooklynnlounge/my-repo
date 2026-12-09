"""Where the agent looks things up.

Every source here is read-only. Nothing in this file needs a secret except the
optional tenant service-health lookup, which is configured in service_health.py.
"""

from __future__ import annotations

import os

# Microsoft Learn MCP Server: public, no auth, streamable HTTP.
# Docs: https://learn.microsoft.com/training/support/mcp-developer-reference
# maxTokenBudget caps search-result size so one research turn doesn't flood context
# (https://learn.microsoft.com/training/support/mcp-best-practices).
LEARN_MCP_URL = os.environ.get(
    "M365_AGENT_LEARN_MCP_URL", "https://learn.microsoft.com/api/mcp?maxTokenBudget=2000"
)

# Microsoft Release Communications MCP Server: the data behind the Microsoft 365
# (Copilot) Roadmap and Azure Updates. Public, no auth.
# Docs: https://learn.microsoft.com/microsoft-365/admin/manage/mrc-mcp
# Useful when a "bug" is really a feature rollout or a retirement.
ROADMAP_MCP_URL = os.environ.get(
    "M365_AGENT_ROADMAP_MCP_URL", "https://www.microsoft.com/releasecommunications/mcp"
)

# Web search is limited to first-party Microsoft sites by default. A listed domain
# also covers its subdomains, so this includes learn., support., techcommunity.,
# answers. and devblogs.microsoft.com.
FIRST_PARTY_DOMAINS = ["microsoft.com", "office.com", "cloud.microsoft"]

# Off by default. Well-known community sites that often document workarounds
# before Microsoft does. GUESS: this list is a starting point, not a vetted one.
COMMUNITY_DOMAINS = [
    "practical365.com",
    "office365itpros.com",
    "github.com",
    "stackoverflow.com",
    "reddit.com",
]


def mcp_servers(include_roadmap: bool = False) -> list[dict]:
    servers = [{"type": "url", "url": LEARN_MCP_URL, "name": "microsoft-learn"}]
    if include_roadmap:
        servers.append({"type": "url", "url": ROADMAP_MCP_URL, "name": "m365-roadmap"})
    return servers


def server_tools(include_roadmap: bool = False, include_community: bool = False) -> list[dict]:
    """Server-side tools: they run on Anthropic's side, so no local code executes them."""
    domains = FIRST_PARTY_DOMAINS + (COMMUNITY_DOMAINS if include_community else [])
    tools: list[dict] = [
        {"type": "mcp_toolset", "mcp_server_name": "microsoft-learn"},
        {
            "type": "web_search_20260318",
            "name": "web_search",
            "max_uses": 3,
            "allowed_domains": domains,
        },
        {
            "type": "web_fetch_20260318",
            "name": "web_fetch",
            "max_uses": 2,
            # A whole Learn article can run past 20,000 tokens; the fix is usually
            # near the top. GUESS: 6,000 is enough for most troubleshooting pages.
            "max_content_tokens": 6000,
            "allowed_domains": domains,
        },
    ]
    if include_roadmap:
        tools.insert(1, {"type": "mcp_toolset", "mcp_server_name": "m365-roadmap"})
    return tools
