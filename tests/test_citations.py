from m365_concierge import citations


def test_normalize_ignores_locale_query_fragment_and_www():
    a = citations.normalize("https://learn.microsoft.com/en-us/exchange/troubleshoot/foo?view=o365-worldwide#fix")
    b = citations.normalize("https://learn.microsoft.com/exchange/troubleshoot/foo/")
    assert a == b
    assert citations.normalize("https://www.microsoft.com/x") == citations.normalize("https://microsoft.com/x")


def test_urls_from_tool_results_reads_nested_json_text():
    block = {
        "type": "mcp_tool_result",
        "content": [{"type": "text", "text": '{"results":[{"contentUrl":"https://learn.microsoft.com/teams/a"}]}'}],
    }
    other = {"type": "text", "text": "https://example.com/not-a-result"}
    seen = citations.urls_from_tool_results([block, other])
    assert seen == {citations.normalize("https://learn.microsoft.com/teams/a")}


def test_unverified_links_flags_only_unseen_urls():
    seen = {citations.normalize("https://learn.microsoft.com/teams/a")}
    answer = (
        "Do this [1].\n\n**Sources**\n"
        "[1] A - https://learn.microsoft.com/en-us/teams/a.\n"
        "[2] B - https://support.microsoft.com/made-up\n"
    )
    assert citations.unverified_links(answer, seen) == ["https://support.microsoft.com/made-up"]
