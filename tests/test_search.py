import sys
import os
sys.path.insert(0, ".")
import pytest
from server.search import _ddg_search, _rank_and_dedup


@pytest.mark.skipif(not os.getenv("RUN_INTEGRATION_TESTS"), reason="Network test. Set RUN_INTEGRATION_TESTS=1 to run.")
def test_ddg_search():
    results = _ddg_search("Python FastAPI tutorial", max_results=3)
    assert len(results) > 0
    for r in results:
        assert "title" in r
        assert "url" in r
        assert r["url"].startswith("http")


def test_rank_and_dedup():
    items = [
        {"url": "https://docs.python.org/tutorial", "content": "doc content", "title": "Docs"},
        {"url": "https://medium.com/some-blog", "content": "blog content", "title": "Blog"},
        {"url": "https://docs.python.org/tutorial", "content": "dup", "title": "Dup"},
    ]
    result = _rank_and_dedup(items)
    assert len(result) == 2
    assert "docs.python.org" in result[0]["url"]


@pytest.mark.skipif(not os.getenv("RUN_INTEGRATION_TESTS"), reason="Network test. Set RUN_INTEGRATION_TESTS=1 to run.")
@pytest.mark.asyncio
async def test_search_and_fetch():
    from server.search import search_and_fetch
    results = await search_and_fetch("Python list comprehension", max_results=2)
    assert len(results) > 0
    for r in results:
        assert len(r["content"]) > 0, f"No content fetched from {r['url']}"
