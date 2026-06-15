"""搜索服务：DuckDuckGo 搜索 + 网页抓取 + 去重排序"""

import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS


async def search_and_fetch(query: str, max_results: int = 5) -> list[dict]:
    """
    搜索并抓取网页内容。
    返回列表，每项: {title, url, snippet, content}
    """
    results = _ddg_search(query, max_results)

    async with httpx.AsyncClient(timeout=15.0) as client:
        tasks = [_fetch_page(client, r) for r in results]
        fetched = await _gather_with_limit(tasks, max_concurrent=3)

    fetched = _rank_and_dedup(fetched)
    return fetched


def _ddg_search(query: str, max_results: int) -> list[dict]:
    """DuckDuckGo 搜索，返回链接列表"""
    try:
        ddgs = DDGS()
        results = list(ddgs.text(query, max_results=max_results))
        return [
            {"title": r["title"], "url": r["href"], "snippet": r.get("body", "")}
            for r in results
        ]
    except Exception:
        return []


async def _fetch_page(client: httpx.AsyncClient, result: dict) -> dict:
    """抓取单个网页的正文内容"""
    try:
        resp = await client.get(result["url"], follow_redirects=True)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")

        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        body = soup.find("body")
        text = body.get_text(separator="\n", strip=True) if body else ""

        content = text[:8000]

        return {**result, "content": content}
    except Exception:
        return {**result, "content": ""}


async def _gather_with_limit(coros, max_concurrent: int) -> list:
    """限制并发的 gather"""
    import asyncio
    semaphore = asyncio.Semaphore(max_concurrent)

    async def bounded(coro):
        async with semaphore:
            return await coro

    return await asyncio.gather(*[bounded(c) for c in coros])


_AUTHORITY_ORDER = [
    ".official.", ".docs.", "docs.python.org", "developer.mozilla.org",
    "realpython.com", "digitalocean.com", "freecodecamp.org",
    "github.com", "stackoverflow.com", "medium.com", "dev.to",
]


def _rank_and_dedup(results: list[dict]) -> list[dict]:
    """按权威性排序，去重"""
    def authority_score(r: dict) -> int:
        url = r["url"].lower()
        for i, pattern in enumerate(_AUTHORITY_ORDER):
            if pattern in url:
                return len(_AUTHORITY_ORDER) - i
        return 0

    seen = set()
    deduped = []
    for r in sorted(results, key=authority_score, reverse=True):
        if r["url"] not in seen and r["content"]:
            seen.add(r["url"])
            deduped.append(r)
    return deduped
