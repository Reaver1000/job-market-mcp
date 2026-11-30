import asyncio

import pytest

from job_market_mcp import server

LATEST = [
    {
        "title": "Implementation Consultant",
        "company": "Acme",
        "location": "Remote - Germany",
        "remote": "1",
        "posted": "2026-11-25",
        "source": "ats_ashby",
        "url": "https://example.com/1",
    },
    {
        "title": "Junior Data Analyst",
        "company": "Beta",
        "location": "Remote - UK",
        "remote": "1",
        "posted": "2026-09-01",
        "source": "linkedin_uk",
        "url": "https://example.com/2",
    },
]

HISTORY = [
    {
        "title": "Implementation Consultant",
        "company": "Acme",
        "location": "Remote - Germany",
        "remote": "1",
        "posted": "2026-11-25",
        "source": "ats_ashby",
        "url": "https://example.com/1",
        "first_seen": "2026-11-25",
        "last_seen": "2026-11-30",
    }
]

TOOL_NAMES = {
    "dataset_info",
    "market_summary",
    "search_jobs",
    "ghost_jobs",
    "company_profile",
    "top_hiring_companies",
    "junior_market",
    "pay_transparency",
}


def test_all_tools_are_registered_with_read_only_annotations():
    tools = asyncio.run(server.mcp.list_tools())
    assert {tool.name for tool in tools} == TOOL_NAMES
    for tool in tools:
        annotations = tool.annotations
        assert annotations is not None, tool.name
        assert annotations.read_only_hint is True, tool.name
        assert annotations.destructive_hint is False, tool.name
        assert annotations.idempotent_hint is True, tool.name
        assert annotations.open_world_hint is False, tool.name


def test_every_tool_returns_data(monkeypatch):
    monkeypatch.setattr(server.data, "load_latest", lambda: LATEST)
    monkeypatch.setattr(server.data, "load_history", lambda: HISTORY)
    monkeypatch.setattr(
        server.data,
        "latest_dated_file",
        lambda prefix: (f"{prefix}_2026-11-30.csv", []),
    )

    assert server.dataset_info()["name"] == "Job Market Daily"
    assert server.market_summary()["total_postings"] == 2
    assert server.search_jobs("consultant")["count"] == 1
    assert server.ghost_jobs(as_of="2026-11-26")["count"] == 1
    assert server.company_profile("acme")["postings"] == 1
    assert server.top_hiring_companies()["count"] == 2
    assert server.junior_market()["total_ads"] == 0
    assert server.pay_transparency()["total_ads"] == 0


TOOL_ARGS = {
    "dataset_info": {},
    "market_summary": {},
    "search_jobs": {"query": "consultant"},
    "ghost_jobs": {"as_of": "2026-11-26"},
    "company_profile": {"company": "acme"},
    "top_hiring_companies": {},
    "junior_market": {},
    "pay_transparency": {},
}


@pytest.mark.parametrize("name", sorted(TOOL_ARGS))
def test_every_tool_is_callable_through_the_server(name, monkeypatch):
    monkeypatch.setattr(server.data, "load_latest", lambda: LATEST)
    monkeypatch.setattr(server.data, "load_history", lambda: HISTORY)
    monkeypatch.setattr(
        server.data,
        "latest_dated_file",
        lambda prefix: (f"{prefix}_2026-11-30.csv", []),
    )

    result = asyncio.run(server.mcp.call_tool(name, TOOL_ARGS[name]))
    assert result.content
    assert getattr(result, "isError", False) is False
