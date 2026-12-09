"""Optional: read the customer's own tenant service health from Microsoft Graph.

Public sources can't see incidents that only show in a tenant's admin center. If
you set these three variables, the agent gets a read-only tool that lists open
service health issues for that tenant:

    M365_TENANT_ID       the customer's (or your lab's) Entra tenant ID
    M365_CLIENT_ID       an app registration with ServiceHealth.Read.All
                         (application permission, admin consent granted)
    M365_CLIENT_SECRET   a client secret for that app

API: GET /admin/serviceAnnouncement/issues
https://learn.microsoft.com/graph/api/serviceannouncement-list-issues
"""

from __future__ import annotations

import os
from typing import Any

import httpx2 as httpx  # installed with the anthropic SDK (its fork of httpx)

GRAPH = "https://graph.microsoft.com/v1.0"

TOOL_DEFINITION: dict[str, Any] = {
    "name": "get_tenant_service_health",
    "description": (
        "List current Microsoft 365 service health issues (incidents and advisories) "
        "for the customer's tenant, from Microsoft Graph. Use it to check whether the "
        "pasted problem matches an incident Microsoft is already tracking. Returns "
        "issue ID, title, service, status, classification, start time, last update "
        "and the latest post. Read-only."
    ),
    "strict": True,
    "input_schema": {
        "type": "object",
        "properties": {
            "service": {
                "type": "string",
                "description": (
                    "Service name as Graph spells it, e.g. 'Exchange Online', "
                    "'Microsoft Teams', 'SharePoint Online', 'OneDrive for Business', "
                    "'Microsoft Entra', 'Microsoft Intune'. Empty string for all services."
                ),
            },
            "include_resolved": {
                "type": "boolean",
                "description": "Also return issues already resolved in the last few days.",
            },
        },
        "required": ["service", "include_resolved"],
        "additionalProperties": False,
    },
}


def is_configured() -> bool:
    return all(os.environ.get(k) for k in ("M365_TENANT_ID", "M365_CLIENT_ID", "M365_CLIENT_SECRET"))


def _token(http: httpx.Client) -> str:
    resp = http.post(
        f"https://login.microsoftonline.com/{os.environ['M365_TENANT_ID']}/oauth2/v2.0/token",
        data={
            "grant_type": "client_credentials",
            "client_id": os.environ["M365_CLIENT_ID"],
            "client_secret": os.environ["M365_CLIENT_SECRET"],
            "scope": "https://graph.microsoft.com/.default",
        },
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def get_tenant_service_health(service: str, include_resolved: bool, http: httpx.Client | None = None) -> dict:
    own = http is None
    http = http or httpx.Client(timeout=30)
    try:
        headers = {"Authorization": f"Bearer {_token(http)}"}
        filters = []
        if service:
            safe = service.replace("'", "''")
            filters.append(f"service eq '{safe}'")
        if not include_resolved:
            filters.append("isResolved eq false")
        params = {
            "$select": "id,title,service,status,classification,startDateTime,"
            "lastModifiedDateTime,isResolved,impactDescription,posts",
            "$top": "50",
        }
        if filters:
            params["$filter"] = " and ".join(filters)
        resp = http.get(f"{GRAPH}/admin/serviceAnnouncement/issues", headers=headers, params=params)
        resp.raise_for_status()
        issues = []
        for item in resp.json().get("value", []):
            posts = item.pop("posts", None) or []
            latest = posts[-1] if posts else {}
            item["latestPost"] = (latest.get("description") or {}).get("content", "")[:2000]
            # GUESS: deep-link format for an issue in the admin center; check it on a real tenant.
            item["adminCenterUrl"] = (
                "https://admin.microsoft.com/Adminportal/Home#/servicehealth/:/alerts/"
                + item.get("id", "")
            )
            issues.append(item)
        return {"count": len(issues), "issues": issues}
    finally:
        if own:
            http.close()
