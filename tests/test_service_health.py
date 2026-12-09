import httpx2 as httpx

from m365_concierge import service_health


def test_lists_open_issues_for_one_service(monkeypatch):
    monkeypatch.setenv("M365_TENANT_ID", "tid")
    monkeypatch.setenv("M365_CLIENT_ID", "cid")
    monkeypatch.setenv("M365_CLIENT_SECRET", "secret")
    seen = {}

    def handler(req: httpx.Request):
        if req.url.host == "login.microsoftonline.com":
            assert req.url.path == "/tid/oauth2/v2.0/token"
            return httpx.Response(200, json={"access_token": "tok"})
        seen["filter"] = req.url.params["$filter"]
        seen["auth"] = req.headers["authorization"]
        return httpx.Response(200, json={"value": [{
            "id": "EX123456", "title": "Users can't send mail", "service": "Exchange Online",
            "posts": [{"description": {"content": "We're investigating."}}],
        }]})

    http = httpx.Client(transport=httpx.MockTransport(handler))
    out = service_health.get_tenant_service_health("Exchange Online", False, http=http)
    assert seen["filter"] == "service eq 'Exchange Online' and isResolved eq false"
    assert seen["auth"] == "Bearer tok"
    assert out["count"] == 1
    assert out["issues"][0]["latestPost"] == "We're investigating."
    assert out["issues"][0]["adminCenterUrl"].endswith("EX123456")
