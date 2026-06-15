# 智能学习教程生成器 — 实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建一个本地部署的 Web 应用，用户通过 7 步向导输入学习需求，AI 自动搜索资料并生成教科书级的多章编程教程

**Architecture:** FastAPI 单进程应用，Jinja2 服务端渲染 + HTMX/SSE 前端交互，LLM 抽象层支持多厂商，客户端 DuckDuckGo 搜索 + BeautifulSoup 网页抓取，本地 Markdown + JSON 文件存储

**Tech Stack:** Python 3.11+, FastAPI, Jinja2, HTMX, marked.js, highlight.js, anthropic SDK, openai SDK, duckduckgo_search, httpx, BeautifulSoup4

---

## 文件结构

| 文件 | 职责 |
|------|------|
| `requirements.txt` | 依赖声明 |
| `.env.example` | 配置模板 |
| `.gitignore` | 忽略规则 |
| `README.md` | 项目说明 |
| `config.py` | 读取 `.env` 配置，暴露为模块变量 |
| `main.py` | FastAPI 应用入口：路由注册、静态文件挂载、SSE 端点 |
| `server/__init__.py` | 包标识 |
| `server/storage.py` | 教程目录创建、Markdown 读写、JSON 索引读写 |
| `server/llm.py` | LLM 抽象层：多 provider 适配、chat + stream_chat 统一接口 |
| `server/search.py` | DuckDuckGo 搜索 + httpx/BS4 网页抓取 + 去重排序 |
| `server/planner.py` | 调用 LLM 生成学习大纲 |
| `server/writer.py` | 调用搜索+LLM 逐章撰写教科书级教程 |
| `templates/base.html` | 公共布局：导航栏、favicon、CSS/JS 引入 |
| `templates/index.html` | 首页：7 步交互式向导 |
| `templates/tutorial.html` | 教程阅读页：左侧导航 + 右侧 Markdown 内容 |
| `static/style.css` | 全局样式 + 响应式布局 |
| `static/app.js` | 向导逻辑、SSE 监听、Markdown 渲染 |

---

### Task 1: 项目骨架搭建

**Files:**
- Create: `requirements.txt`, `.env.example`, `.gitignore`, `README.md`, `config.py`, `main.py`, `server/__init__.py`

- [ ] **Step 1: 创建 requirements.txt**

```txt
fastapi>=0.115.0
uvicorn[standard]>=0.32.0
jinja2>=3.1.0
python-dotenv>=1.0.0
anthropic>=0.49.0
openai>=1.58.0
duckduckgo-search>=6.3.0
httpx>=0.28.0
beautifulsoup4>=4.12.0
```

- [ ] **Step 2: 创建 .env.example**

```ini
LLM_PROVIDER=anthropic
LLM_API_KEY=sk-ant-xxxxxxxxxxxxx
# 以下仅在 provider 非 anthropic 时需填
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
```

- [ ] **Step 3: 创建 .gitignore**

```
.env
tutorials/
__pycache__/
*.pyc
.venv/
```

- [ ] **Step 4: 创建 server/__init__.py**

```python
# server package
```

- [ ] **Step 5: 创建 config.py**

```python
import os
from dotenv import load_dotenv

load_dotenv()

LLM_PROVIDER = os.getenv("LLM_PROVIDER", "anthropic")
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "")
LLM_MODEL = os.getenv("LLM_MODEL", "deepseek-chat")
TUTORIALS_DIR = os.getenv("TUTORIALS_DIR", "./tutorials")
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))
```

- [ ] **Step 6: 创建 main.py（最小骨架）**

```python
import asyncio
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

import config
from server.storage import create_tutorial_dir, load_index, save_index
from server.planner import generate_outline
from server.writer import generate_chapter

BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")

app = FastAPI(title="Learn Tutorial Generator")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/tutorial/{tutorial_id}", response_class=HTMLResponse)
async def tutorial_page(request: Request, tutorial_id: str):
    index = load_index(tutorial_id)
    return templates.TemplateResponse(
        "tutorial.html",
        {"request": request, "tutorial_id": tutorial_id, "index": index}
    )


@app.get("/api/tutorial/{tutorial_id}")
async def get_tutorial_data(tutorial_id: str):
    return load_index(tutorial_id)


@app.get("/api/chapter/{tutorial_id}/{chapter_file}")
async def get_chapter_content(tutorial_id: str, chapter_file: str):
    path = Path(config.TUTORIALS_DIR) / tutorial_id / chapter_file
    if not path.exists():
        return {"error": "not found"}, 404
    return {"content": path.read_text(encoding="utf-8")}


@app.post("/api/tutorial")
async def create_tutorial(request: Request):
    data = await request.json()
    tutorial_id = data["topic"].lower().replace(" ", "-").replace("/", "-")
    create_tutorial_dir(tutorial_id, data)
    return {"tutorial_id": tutorial_id}


@app.get("/api/tutorial/{tutorial_id}/generate")
async def generate(request: Request, tutorial_id: str):
    async def event_stream():
        index = load_index(tutorial_id)
        # Step 1: generate outline if not done
        if not index.get("chapters"):
            yield "event: outline_start\ndata: {}\n\n"
            chapters = await generate_outline(index)
            index["chapters"] = [
                {"file": f"chapter-{i+1:02d}.md", "title": t,
                 "status": "pending", "glossary_terms": [],
                 "prerequisites": [], "estimated_minutes": 0}
                for i, t in enumerate(chapters)
            ]
            index["current_chapter"] = 0
            save_index(tutorial_id, index)
            yield f"event: outline_complete\ndata: {json.dumps({'chapters': chapters})}\n\n"

        # Step 2: generate each chapter
        for i, ch in enumerate(index["chapters"]):
            if ch["status"] == "completed":
                continue
            ch["status"] = "generating"
            index["current_chapter"] = i + 1
            save_index(tutorial_id, index)

            yield f"event: chapter_start\ndata: {json.dumps({'chapter': i+1, 'total': len(index['chapters']), 'title': ch['title']})}\n\n"

            async for delta in generate_chapter(index, ch):
                yield f"event: content_delta\ndata: {json.dumps({'text': delta})}\n\n"

            ch["status"] = "completed"
            save_index(tutorial_id, index)
            yield f"event: chapter_complete\ndata: {json.dumps({'chapter': i+1, 'file': ch['file']})}\n\n"

        yield "event: all_complete\ndata: {}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


if __name__ == "__main__":
    uvicorn.run("main:app", host=config.HOST, port=config.PORT, reload=True)
```

注意：上述 main.py 依赖 server/storage.py、server/planner.py、server/writer.py 中尚未定义的函数。这些将分别在后续任务中实现。此时代码无法运行，仅作为骨架搭建参考。后续任务会逐步填充并使其可用。

- [ ] **Step 7: 创建 README.md**

```markdown
# Learn Tutorial Generator

基于 AI 的智能学习教程生成器。输入你想学的知识，AI 自动搜索资料并生成教科书级的进阶教程。

## 快速开始

1. 克隆项目
2. 安装依赖：`pip install -r requirements.txt`
3. 配置 API Key：复制 `.env.example` 为 `.env`，填入你的 API Key
4. 启动：`python main.py`
5. 浏览器打开 `http://localhost:8000`

## 配置说明

| 变量 | 说明 | 默认值 |
|------|------|--------|
| LLM_PROVIDER | LLM 服务商：anthropic / deepseek / openai / custom | anthropic |
| LLM_API_KEY | API 密钥 | - |
| LLM_BASE_URL | API 地址（非 Anthropic 时必填） | - |
| LLM_MODEL | 模型名称（非 Anthropic 时必填） | - |

支持任意兼容 OpenAI Chat Completions 格式的 API。
```

- [ ] **Step 8: 验证项目骨架**

```bash
python -c "import config; print(config.LLM_PROVIDER)"
```

Expected: 打印默认的 `anthropic`（如未设置 `.env`）

- [ ] **Step 9: Commit**

```bash
git add requirements.txt .env.example .gitignore README.md config.py main.py server/__init__.py
git commit -m "feat: project scaffold with FastAPI entry point"
```

---

### Task 2: 教程存储层

**Files:**
- Create: `server/storage.py`
- Modify: `main.py` (no change needed, but verify imports work)

- [ ] **Step 1: 创建 server/storage.py**

```python
"""教程存储层：目录管理、JSON 索引、Markdown 文件读写"""

import json
import os
from pathlib import Path
from datetime import datetime, timezone

import config


def tutorials_dir() -> Path:
    """确保 tutorials 根目录存在并返回"""
    p = Path(config.TUTORIALS_DIR)
    p.mkdir(parents=True, exist_ok=True)
    return p


def create_tutorial_dir(tutorial_id: str, user_input: dict) -> Path:
    """创建新教程目录，写入初始 index.json"""
    tutorial_path = tutorials_dir() / tutorial_id
    tutorial_path.mkdir(parents=True, exist_ok=True)
    index = {
        "id": tutorial_id,
        "title": f"学习 {user_input.get('topic', tutorial_id)}",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "user_input": user_input,
        "chapters": [],
        "current_chapter": 0,
        "glossary": [],
    }
    _write_json(tutorial_path / "index.json", index)
    return tutorial_path


def load_index(tutorial_id: str) -> dict:
    """读取教程的 index.json"""
    path = tutorials_dir() / tutorial_id / "index.json"
    if not path.exists():
        return None
    return _read_json(path)


def save_index(tutorial_id: str, index: dict):
    """保存教程的 index.json"""
    path = tutorials_dir() / tutorial_id / "index.json"
    _write_json(path, index)


def save_chapter(tutorial_id: str, chapter_file: str, content: str):
    """写入章节 Markdown 文件"""
    path = tutorials_dir() / tutorial_id / chapter_file
    path.write_text(content, encoding="utf-8")


def load_chapter(tutorial_id: str, chapter_file: str) -> str:
    """读取章节 Markdown 文件"""
    path = tutorials_dir() / tutorial_id / chapter_file
    if not path.exists():
        return None
    return path.read_text(encoding="utf-8")


def list_tutorials() -> list[dict]:
    """列出所有已创建的教程"""
    result = []
    for d in sorted(tutorials_dir().iterdir(), reverse=True):
        if d.is_dir():
            idx_path = d / "index.json"
            if idx_path.exists():
                idx = _read_json(idx_path)
                result.append({
                    "id": d.name,
                    "title": idx.get("title", d.name),
                    "created_at": idx.get("created_at", ""),
                    "total_chapters": len(idx.get("chapters", [])),
                    "completed_chapters": sum(
                        1 for c in idx.get("chapters", [])
                        if c.get("status") == "completed"
                    ),
                })
    return result


def _read_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _write_json(path: Path, data: dict):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
```

- [ ] **Step 2: 创建测试文件 tests/test_storage.py**

```python
import sys
sys.path.insert(0, ".")

import tempfile
import shutil
from pathlib import Path
import config
from server.storage import (
    create_tutorial_dir, load_index, save_index,
    save_chapter, load_chapter, list_tutorials
)


def setup_module():
    """使用临时目录作为 tutorials 目录"""
    config.TUTORIALS_DIR = tempfile.mkdtemp()


def teardown_module():
    shutil.rmtree(config.TUTORIALS_DIR, ignore_errors=True)


def test_create_and_load_index():
    idx = create_tutorial_dir("test-tutorial", {
        "topic": "Python", "level": "beginner",
        "goal": "write scripts", "why_learning": "automation",
        "os": "macOS", "dev_tools": "none",
        "hours_per_day": 1, "learning_style": "practice_first",
        "project_idea": ""
    })
    assert idx.exists()
    assert (idx / "index.json").exists()

    data = load_index("test-tutorial")
    assert data["id"] == "test-tutorial"
    assert data["user_input"]["topic"] == "Python"
    assert data["chapters"] == []


def test_save_and_update_index():
    idx = load_index("test-tutorial")
    idx["chapters"].append({
        "file": "chapter-01-intro.md",
        "title": "入门",
        "status": "pending",
        "glossary_terms": [],
        "prerequisites": [],
        "estimated_minutes": 20,
    })
    idx["current_chapter"] = 1
    save_index("test-tutorial", idx)

    reloaded = load_index("test-tutorial")
    assert len(reloaded["chapters"]) == 1
    assert reloaded["current_chapter"] == 1


def test_save_and_load_chapter():
    save_chapter("test-tutorial", "chapter-01-intro.md", "# Hello\n\nWorld")
    content = load_chapter("test-tutorial", "chapter-01-intro.md")
    assert content == "# Hello\n\nWorld"


def test_load_chapter_not_found():
    assert load_chapter("test-tutorial", "nonexistent.md") is None


def test_list_tutorials():
    tutorials = list_tutorials()
    assert len(tutorials) >= 1
    assert any(t["id"] == "test-tutorial" for t in tutorials)
```

- [ ] **Step 3: 运行测试**

```bash
pip install pytest && pytest tests/test_storage.py -v
```

Expected: 5 tests PASS

- [ ] **Step 4: Commit**

```bash
git add server/storage.py tests/test_storage.py
git commit -m "feat: add tutorial storage layer"
```

---

### Task 3: LLM 抽象层

**Files:**
- Create: `server/llm.py`, `tests/test_llm.py`

- [ ] **Step 1: 创建 server/llm.py**

```python
"""LLM 抽象层：统一 Anthropic / OpenAI / DeepSeek / 自定义 API 的调用接口"""

import config


def _get_client():
    """根据配置返回对应的同步客户端和模型名"""
    provider = config.LLM_PROVIDER
    api_key = config.LLM_API_KEY

    if provider == "anthropic":
        import anthropic
        client = anthropic.Anthropic(api_key=api_key)
        # Anthropic 默认用 Opus 4.8（可根据 LLM_MODEL 覆盖）
        model = config.LLM_MODEL or "claude-sonnet-4-6"
        return client, model, "anthropic"
    else:
        from openai import OpenAI
        base_url = config.LLM_BASE_URL or "https://api.deepseek.com"
        client = OpenAI(api_key=api_key, base_url=base_url)
        model = config.LLM_MODEL or "deepseek-chat"
        return client, model, "openai_compat"


async def chat(messages: list[dict], system: str = None) -> str:
    """
    非流式对话调用。
    messages 格式: [{"role": "user/assistant", "content": "..."}]
    返回完整回复文本。
    """
    import asyncio
    return await asyncio.to_thread(_chat_sync, messages, system)


def _chat_sync(messages: list[dict], system: str = None) -> str:
    client, model, backend = _get_client()

    if backend == "anthropic":
        kwargs = dict(model=model, max_tokens=32000, messages=messages)
        if system:
            kwargs["system"] = system
        resp = client.messages.create(**kwargs)
        # 提取所有 text block
        texts = [b.text for b in resp.content if b.type == "text"]
        return "\n".join(texts)
    else:
        # OpenAI 兼容 API
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.extend(messages)
        resp = client.chat.completions.create(model=model, messages=msgs, max_tokens=32000)
        return resp.choices[0].message.content or ""


async def stream_chat(messages: list[dict], system: str = None):
    """
    流式对话调用，异步生成器，yield 文本片段。
    """
    import asyncio
    loop = asyncio.get_event_loop()
    gen = await loop.run_in_executor(None, _stream_sync_gen, messages, system)

    # 将同步生成器的每个片段通过异步 yield 返回
    done = object()
    while True:
        chunk = await loop.run_in_executor(None, next, gen, done)
        if chunk is done:
            break
        yield chunk


def _stream_sync_gen(messages: list[dict], system: str = None):
    """同步流式生成器"""
    client, model, backend = _get_client()

    if backend == "anthropic":
        kwargs = dict(model=model, max_tokens=32000, messages=messages)
        if system:
            kwargs["system"] = system
        with client.messages.stream(**kwargs) as stream:
            for text in stream.text_stream:
                yield text
    else:
        msgs = []
        if system:
            msgs.append({"role": "system", "content": system})
        msgs.extend(messages)
        stream = client.chat.completions.create(
            model=model, messages=msgs, max_tokens=32000, stream=True
        )
        for chunk in stream:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
```

- [ ] **Step 2: 创建 tests/test_llm.py**

```python
import sys
sys.path.insert(0, ".")
import pytest
import config


@pytest.mark.skipif(not config.LLM_API_KEY, reason="No API key configured")
def test_chat_simple():
    from server.llm import _chat_sync
    result = _chat_sync(
        [{"role": "user", "content": "用一句话回答：1+1等于几？只输出答案。"}]
    )
    assert "2" in result


@pytest.mark.skipif(not config.LLM_API_KEY, reason="No API key configured")
@pytest.mark.asyncio
async def test_stream_chat():
    from server.llm import stream_chat
    chunks = []
    async for chunk in stream_chat(
        [{"role": "user", "content": "用一句话回答：水的化学式是什么？"}]
    ):
        chunks.append(chunk)
    full = "".join(chunks)
    assert "H" in full and "O" in full
```

- [ ] **Step 3: Commit**

```bash
git add server/llm.py tests/test_llm.py
git commit -m "feat: add LLM abstraction layer supporting multiple providers"
```

---

### Task 4: 搜索服务

**Files:**
- Create: `server/search.py`, `tests/test_search.py`

- [ ] **Step 1: 创建 server/search.py**

```python
"""搜索服务：DuckDuckGo 搜索 + 网页抓取 + 去重排序"""

import httpx
from bs4 import BeautifulSoup
from duckduckgo_search import DDGS


async def search_and_fetch(query: str, max_results: int = 5) -> list[dict]:
    """
    搜索并抓取网页内容。
    返回列表，每项: {title, url, snippet, content}
    """
    # 1. DuckDuckGo 搜索
    results = _ddg_search(query, max_results)
    # 2. 并行抓取网页内容
    async with httpx.AsyncClient(timeout=15.0) as client:
        tasks = [_fetch_page(client, r) for r in results]
        fetched = await _gather_with_limit(tasks, max_concurrent=3)

    # 3. 按权威性排序 + 去重
    fetched = _rank_and_dedup(fetched)
    return fetched


def _ddg_search(query: str, max_results: int) -> list[dict]:
    """DuckDuckGo 搜索，返回链接列表"""
    try:
        with DDGS() as ddgs:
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

        # 移除噪声元素
        for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
            tag.decompose()

        # 提取正文
        body = soup.find("body")
        text = body.get_text(separator="\n", strip=True) if body else ""

        # 截断过长内容（保留前 8000 字符给 LLM）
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
```

- [ ] **Step 2: 创建 tests/test_search.py**

```python
import sys
sys.path.insert(0, ".")
import pytest
from server.search import _ddg_search, _rank_and_dedup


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
    # 官方文档应该排在前面
    assert "docs.python.org" in result[0]["url"]


@pytest.mark.asyncio
async def test_search_and_fetch():
    from server.search import search_and_fetch
    results = await search_and_fetch("Python list comprehension", max_results=2)
    assert len(results) > 0
    for r in results:
        assert len(r["content"]) > 0, f"No content fetched from {r['url']}"
```

- [ ] **Step 3: 运行测试**

```bash
pytest tests/test_search.py -v
```

Expected: 3 tests PASS（需网络连接）

- [ ] **Step 4: Commit**

```bash
git add server/search.py tests/test_search.py
git commit -m "feat: add DuckDuckGo search and web scraping service"
```

---

### Task 5: 学习大纲生成器

**Files:**
- Create: `server/planner.py`, `tests/test_planner.py`

- [ ] **Step 1: 创建 server/planner.py**

```python
"""大纲生成器：调用 LLM 生成学习大纲"""

import json
import asyncio
from server.llm import chat


PLANNER_SYSTEM = """你是一位资深编程教育专家，擅长设计从零到精通的学习路径。

你需要根据用户的信息，设计一个系统化的学习教程大纲。

## 原则
1. 从零基础出发，循序渐进
2. 每章是一个独立的、可在一个学习 session 内完成的知识单元
3. 章节之间有明确的依赖关系，不可跳跃
4. 根据用户的水平调整：零基础多加环境搭建章节，有经验的快速跳过基础
5. 根据用户目标倒推需要的知识点，不堆砌无关内容
6. 根据用户每天可用时间调整每章覆盖范围
7. 用户偏好"先理解原理"则每章先讲概念再写代码；偏好"先跑起来"则先给代码再解释

## 输出格式
严格输出 JSON 数组，只包含章节标题字符串（不要序号，序号会自动添加）。例如：
["什么是 Python 以及为什么选择它", "安装 Python 和配置开发环境", "第一个程序：Hello World", ...]

## 章节数量
- 每天学习 < 30 分钟的：10-15 章，每章内容精简
- 每天 30 分钟 - 1 小时：8-12 章
- 每天 1-2 小时：6-10 章
- 每天 > 2 小时：5-8 章，每章内容密集"""


async def generate_outline(index: dict) -> list[str]:
    """
    根据用户输入生成章节标题列表。
    index: tutorials/{id}/index.json 的内容
    返回: ["章节标题1", "章节标题2", ...]
    """
    ui = index["user_input"]
    user_prompt = f"""用户想学：{ui.get('topic', '未知')}
学习原因：{ui.get('why_learning', '未说明')}
当前水平：{ui.get('level', 'beginner')}
学习目标：{ui.get('goal', '掌握基础知识')}
操作系统：{ui.get('os', '未知')}
开发工具状态：{ui.get('dev_tools', 'none')}
每天可用时间：{ui.get('hours_per_day', 1)} 小时
偏好学习方式：{ui.get('learning_style', 'follow_along')}
想做的项目：{ui.get('project_idea', '无')}

请生成学习大纲。只输出 JSON 数组。"""

    resp = await chat(
        [{"role": "user", "content": user_prompt}],
        system=PLANNER_SYSTEM,
    )
    # 提取 JSON 数组
    return _parse_outline_response(resp)


def _parse_outline_response(resp: str) -> list[str]:
    """从 LLM 回复中提取 JSON 数组"""
    resp = resp.strip()
    # 处理 markdown code block 包裹
    if resp.startswith("```"):
        lines = resp.split("\n")
        resp = "\n".join(lines[1:]) if len(lines) > 1 else resp
        if resp.endswith("```"):
            resp = resp[:-3]
        resp = resp.strip()
    # 处理 ["json"] 前缀标注
    if resp.lower().startswith("json"):
        resp = resp[4:].strip()
    try:
        return json.loads(resp)
    except json.JSONDecodeError:
        # 尝试从文本中提取 JSON 数组
        start = resp.find("[")
        end = resp.rfind("]")
        if start >= 0 and end > start:
            return json.loads(resp[start:end + 1])
        raise
```

- [ ] **Step 2: 创建 tests/test_planner.py**

```python
import sys
sys.path.insert(0, ".")
import pytest
from server.planner import _parse_outline_response


def test_parse_plain_json_array():
    resp = '["第一章", "第二章", "第三章"]'
    assert _parse_outline_response(resp) == ["第一章", "第二章", "第三章"]


def test_parse_code_block_wrapped():
    resp = '```json\n["安装", "入门", "进阶"]\n```'
    assert _parse_outline_response(resp) == ["安装", "入门", "进阶"]


def test_parse_no_code_fence_prefix():
    resp = 'json\n["A", "B"]'
    assert _parse_outline_response(resp) == ["A", "B"]


def test_parse_with_extra_text():
    resp = '以下是推荐的大纲：\n["Python 基础", "面向对象", "Web 开发"]\n共3章。'
    assert _parse_outline_response(resp) == ["Python 基础", "面向对象", "Web 开发"]
```

- [ ] **Step 3: 运行测试**

```bash
pytest tests/test_planner.py -v
```

Expected: 4 tests PASS（不依赖 API Key）

- [ ] **Step 4: Commit**

```bash
git add server/planner.py tests/test_planner.py
git commit -m "feat: add learning outline planner"
```

---

### Task 6: 教程撰写器

**Files:**
- Create: `server/writer.py`, `tests/test_writer.py`

- [ ] **Step 1: 创建 server/writer.py**

```python
"""教程撰写器：逐章生成教科书级教程内容"""

import asyncio
from server.llm import chat, stream_chat
from server.search import search_and_fetch


WRITER_SYSTEM = """你是一位资深编程教育作家，擅长撰写清晰易懂、循序渐进的编程教程。

你写的教程像一本优秀的教科书：
- 从生活类比开始，让读者建立直觉
- 逐步深入原理，每引入新概念都回答"为什么需要它"
- 代码示例配有逐行解释，不是一整段扔出来
- 在合适的地方穿插"思考一下"小块，促进主动学习
- 标注常见的坑和最佳实践
- 练习分三级：基础（照猫画虎）、进阶（综合前面知识）、挑战（开放探索）

## 章节必须包含以下结构

```markdown
# 第X章：[标题]

## 前置知识检查
> 在开始本章之前，确保你已经理解了：
> - [第X章：xxx](../chapter-XX.md) — 简要说你需要什么

## 本章目标
读完本章你会：
- 目标1
- 目标2
- 目标3

## 知识讲解

### 从一个生活例子开始
[用日常生活类比引入本章核心概念]

### 工作原理
[逐步深入原理]

> **思考一下**：[一个促进主动思考的问题]
> <details><summary>点击查看答案</summary>
> [简短的答案]
> </details>

## 代码实战

### 基础版：[最小可运行示例]

```[语言]
[代码]
```

**逐行解释：**
[每行/每组行的解释]

⚠️ **常见坑**：[初学者容易犯错的地方]

### 扩展：[逐步加复杂度]
[更复杂的示例]

## 试试看
1. [简单小任务，2-3 分钟可完成]
2. [稍微变体的小任务]

## 常见问题

**Q: [初学者常问的问题]**
A: [简短解答]

## 章节练习

⭐ **基础**：[巩固本章核心概念]

⭐⭐ **进阶**：[综合前面章节知识]

⭐⭐⭐ **挑战**：[开放探索，需要查文档]

## 本章小结
- 要点1
- 要点2

## 关键术语

| 术语 | 释义 |
|------|------|
| [术语] | [一句话解释] |

## 下章预告
下一章我们将学习[下一章标题]...
```

## 写作规则
- 用户操作系统是 {os}，所有环境相关操作要适配该 OS
- 用户开发工具状态是 {dev_tools}，如"还没装任何东西"则第1章要极其详细地讲安装
- 用户偏好 {learning_style}：如"先理解原理"则知识讲解在前、代码在后；"先跑起来"则代码在前
- 用户想做 {project_idea}，如果章节内容相关，用这个项目做示例
- 根据每天 {hours_per_day} 小时的学习时间控制每章长度
- 使用中文撰写教程内容"""


async def generate_chapter(index: dict, chapter: dict):
    """
    逐章生成教程内容。
    这是一个异步生成器，yield 文本片段（用于 SSE 流式推送）。
    同时将完整内容写入本地文件。
    """
    ui = index["user_input"]
    topic = ui.get("topic", "")
    chapter_num = index["chapters"].index(chapter) + 1
    chapter_title = chapter["title"]

    # 生成搜索关键词
    search_queries = await _gen_search_queries(topic, chapter_title)
    # 搜索并抓取资料
    sources = []
    for query in search_queries:
        results = await search_and_fetch(query, max_results=2)
        sources.extend(results)
    sources = sources[:5]  # 最多 5 个来源

    # 构造 sources 文本
    sources_text = "\n\n---\n\n".join(
        f"来源：{s['title']}\nURL：{s['url']}\n内容摘要：{s['content'][:2000]}"
        for s in sources
    )

    # 获取前后章节信息
    prev_chapter = _get_prev_chapter_title(index, chapter)
    next_chapter = _get_next_chapter_title(index, chapter)

    # 构建 prompt
    system = WRITER_SYSTEM.format(
        os=ui.get("os", "Unknown"),
        dev_tools=ui.get("dev_tools", "未知"),
        learning_style=ui.get("learning_style", "follow_along"),
        project_idea=ui.get("project_idea", "无"),
        hours_per_day=ui.get("hours_per_day", 1),
    )

    user_prompt = f"""请撰写教程的第 {chapter_num} 章。

## 教程信息
- 主题：{topic}
- 总章节数：{len(index['chapters'])}
- 前序章节：{prev_chapter or '无（这是第一章）'}
- 后续章节：{next_chapter or '无（这是最后一章）'}

## 本章信息
- 标题：{chapter_title}
- 章节编号：第 {chapter_num} 章

## 参考资料（请在写作时引用这些来源中的知识）

{sources_text}

请直接输出本章教程的完整 Markdown 内容，从 "# 第{chapter_num}章：{chapter_title}" 开始。"""

    # 流式生成
    content_parts = []
    async for chunk in stream_chat([{"role": "user", "content": user_prompt}], system=system):
        content_parts.append(chunk)
        yield chunk

    # 写入文件
    full_content = "".join(content_parts)
    from server.storage import save_chapter
    save_chapter(index["id"], chapter["file"], full_content)


async def _gen_search_queries(topic: str, chapter_title: str) -> list[str]:
    """生成针对本章的搜索关键词"""
    resp = await chat(
        [{"role": "user", "content": f"为撰写关于 '{topic}' 的章节 '{chapter_title}' 生成 3 个英文搜索关键词，每行一个，只输出关键词。"}],
    )
    return [line.strip().lstrip("0123456789. -") for line in resp.strip().split("\n") if line.strip()][:3]


def _get_prev_chapter_title(index: dict, chapter: dict) -> str:
    chapters = index["chapters"]
    idx = chapters.index(chapter)
    if idx > 0:
        return f"第{idx}章：{chapters[idx-1]['title']}"
    return ""


def _get_next_chapter_title(index: dict, chapter: dict) -> str:
    chapters = index["chapters"]
    idx = chapters.index(chapter)
    if idx < len(chapters) - 1:
        return f"第{idx+2}章：{chapters[idx+1]['title']}"
    return ""
```

- [ ] **Step 2: 创建 tests/test_writer.py**

```python
import sys
sys.path.insert(0, ".")
import pytest
from server.writer import _get_prev_chapter_title, _get_next_chapter_title, _gen_search_queries


def test_get_prev_chapter_title():
    index = {
        "chapters": [
            {"title": "第一章", "file": "c01.md"},
            {"title": "第二章", "file": "c02.md"},
            {"title": "第三章", "file": "c03.md"},
        ]
    }
    assert _get_prev_chapter_title(index, index["chapters"][0]) == ""
    assert _get_prev_chapter_title(index, index["chapters"][1]) == "第1章：第一章"
    assert _get_prev_chapter_title(index, index["chapters"][2]) == "第2章：第二章"


def test_get_next_chapter_title():
    index = {
        "chapters": [
            {"title": "第一章", "file": "c01.md"},
            {"title": "第二章", "file": "c02.md"},
        ]
    }
    assert _get_next_chapter_title(index, index["chapters"][0]) == "第2章：第二章"
    assert _get_next_chapter_title(index, index["chapters"][1]) == ""


@pytest.mark.skipif(not __import__("config").LLM_API_KEY, reason="No API key")
@pytest.mark.asyncio
async def test_gen_search_queries():
    queries = await _gen_search_queries("Python FastAPI", "路由与路径参数")
    assert len(queries) > 0
    for q in queries:
        assert len(q) > 0
```

- [ ] **Step 3: 运行测试**

```bash
pytest tests/test_writer.py -v -k "not test_gen_search"
```

Expected: 2 tests PASS

- [ ] **Step 4: Commit**

```bash
git add server/writer.py tests/test_writer.py
git commit -m "feat: add textbook-quality chapter writer"
```

---

### Task 7: 前端 — 基础布局与样式

**Files:**
- Create: `templates/base.html`, `static/style.css`

- [ ] **Step 1: 创建 templates/base.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{% block title %}学习教程生成器{% endblock %}</title>
    <link rel="stylesheet" href="/static/style.css">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github.min.css">
    <script src="https://cdnjs.cloudflare.com/ajax/libs/marked/14.1.0/marked.min.js"></script>
    <script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
    <script src="https://unpkg.com/htmx.org@2.0.4"></script>
    <script src="/static/app.js" defer></script>
</head>
<body>
    <nav class="topbar">
        <a href="/" class="logo">📚 Learn Generator</a>
        <div class="nav-links">
            <a href="/">新建教程</a>
        </div>
    </nav>
    <main>
        {% block content %}{% endblock %}
    </main>
</body>
</html>
```

- [ ] **Step 2: 创建 static/style.css**

```css
:root {
    --sidebar-width: 260px;
    --topbar-height: 48px;
    --color-bg: #fafbfc;
    --color-sidebar: #f0f2f5;
    --color-text: #24292e;
    --color-accent: #0969da;
    --color-border: #d0d7de;
    --color-success: #1a7f37;
    --color-generating: #9a6700;
}

* { box-sizing: border-box; margin: 0; padding: 0; }

body {
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    color: var(--color-text);
    background: var(--color-bg);
    line-height: 1.6;
}

/* ---- Topbar ---- */
.topbar {
    height: var(--topbar-height);
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0 1.5rem;
    background: #fff;
    border-bottom: 1px solid var(--color-border);
    position: sticky;
    top: 0;
    z-index: 100;
}
.topbar .logo {
    font-weight: 700;
    font-size: 1.05rem;
    text-decoration: none;
    color: var(--color-text);
}
.nav-links a {
    text-decoration: none;
    color: var(--color-accent);
    font-size: 0.9rem;
}

/* ---- Wizard (index.html) ---- */
.wizard-container {
    max-width: 600px;
    margin: 4rem auto;
    padding: 2rem;
}
.wizard-steps {
    display: flex;
    justify-content: center;
    gap: 0.5rem;
    margin-bottom: 2rem;
}
.wizard-steps .dot {
    width: 12px; height: 12px;
    border-radius: 50%;
    background: var(--color-border);
}
.wizard-steps .dot.active { background: var(--color-accent); }
.wizard-steps .dot.done { background: var(--color-success); }

.wizard-card {
    background: #fff;
    border: 1px solid var(--color-border);
    border-radius: 8px;
    padding: 2rem;
}
.wizard-card h2 {
    font-size: 1.3rem;
    margin-bottom: 0.5rem;
}
.wizard-card p.hint {
    color: #656d76;
    font-size: 0.9rem;
    margin-bottom: 1.5rem;
}
.wizard-card textarea,
.wizard-card select,
.wizard-card input[type="text"] {
    width: 100%;
    padding: 0.6rem 0.8rem;
    border: 1px solid var(--color-border);
    border-radius: 6px;
    font-size: 1rem;
    font-family: inherit;
    margin-bottom: 1.5rem;
}
.wizard-card textarea { resize: vertical; min-height: 80px; }
.wizard-card .btn {
    display: inline-block;
    background: var(--color-accent);
    color: #fff;
    border: none;
    padding: 0.6rem 1.5rem;
    border-radius: 6px;
    font-size: 1rem;
    cursor: pointer;
    text-decoration: none;
}
.wizard-card .btn:hover { opacity: 0.9; }
.wizard-card .btn.skip {
    background: transparent;
    color: #656d76;
    border: 1px solid var(--color-border);
    margin-left: 0.5rem;
}

/* ---- Tutorial Layout ---- */
.tutorial-layout {
    display: flex;
    min-height: calc(100vh - var(--topbar-height));
}
.sidebar {
    width: var(--sidebar-width);
    min-width: var(--sidebar-width);
    background: var(--color-sidebar);
    border-right: 1px solid var(--color-border);
    padding: 1.5rem 1rem;
    overflow-y: auto;
    position: sticky;
    top: var(--topbar-height);
    height: calc(100vh - var(--topbar-height));
}
.sidebar h3 {
    font-size: 0.85rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #656d76;
    margin-bottom: 0.8rem;
}
.sidebar ol {
    list-style: none;
    padding: 0;
}
.sidebar li {
    margin-bottom: 0.3rem;
}
.sidebar li a {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    padding: 0.35rem 0.5rem;
    border-radius: 4px;
    text-decoration: none;
    color: var(--color-text);
    font-size: 0.9rem;
}
.sidebar li a:hover { background: #ddf4ff; }
.sidebar li a.active { background: #ddf4ff; font-weight: 600; }
.sidebar li a .status-icon { font-size: 0.8rem; width: 1rem; text-align: center; }

.content-area {
    flex: 1;
    max-width: 800px;
    padding: 2rem 3rem;
    overflow-y: auto;
}
.content-area h1 { font-size: 1.8rem; margin-bottom: 1.5rem; }
.content-area h2 {
    font-size: 1.3rem;
    margin: 2rem 0 0.8rem;
    padding-bottom: 0.3rem;
    border-bottom: 1px solid var(--color-border);
}
.content-area h3 { font-size: 1.1rem; margin: 1.5rem 0 0.6rem; }
.content-area p { margin-bottom: 1rem; }
.content-area ul, .content-area ol { margin: 0.5rem 0 1rem 1.5rem; }
.content-area li { margin-bottom: 0.3rem; }
.content-area blockquote {
    margin: 1rem 0;
    padding: 0.5rem 1rem;
    border-left: 4px solid var(--color-accent);
    background: #f6f8fa;
}
.content-area pre {
    background: #f6f8fa;
    border: 1px solid var(--color-border);
    border-radius: 6px;
    padding: 1rem;
    overflow-x: auto;
    margin: 1rem 0;
}
.content-area code {
    background: #f6f8fa;
    padding: 0.1rem 0.3rem;
    border-radius: 3px;
    font-size: 0.9em;
}
.content-area pre code { background: none; padding: 0; }
.content-area table {
    border-collapse: collapse;
    width: 100%;
    margin: 1rem 0;
}
.content-area th, .content-area td {
    border: 1px solid var(--color-border);
    padding: 0.5rem 0.8rem;
    text-align: left;
}
.content-area th { background: #f6f8fa; }
.content-area details {
    margin: 0.8rem 0;
    padding: 0.5rem;
    border: 1px solid var(--color-border);
    border-radius: 4px;
}
.content-area summary { cursor: pointer; font-weight: 600; }

.chapter-nav {
    display: flex;
    justify-content: space-between;
    margin-top: 3rem;
    padding-top: 1.5rem;
    border-top: 1px solid var(--color-border);
}
.chapter-nav a {
    text-decoration: none;
    color: var(--color-accent);
}
.progress-bar {
    height: 3px;
    background: var(--color-border);
    position: fixed;
    bottom: 0;
    left: 0;
    right: 0;
}
.progress-bar .fill {
    height: 100%;
    background: var(--color-success);
    transition: width 0.5s;
}

/* Hamburger menu for mobile */
.menu-toggle {
    display: none;
    background: none;
    border: none;
    font-size: 1.5rem;
    cursor: pointer;
    padding: 0.2rem 0.5rem;
}

@media (max-width: 768px) {
    .menu-toggle { display: block; }
    .sidebar {
        position: fixed;
        left: -100%;
        top: var(--topbar-height);
        bottom: 0;
        z-index: 99;
        transition: left 0.3s;
    }
    .sidebar.open { left: 0; }
    .content-area { padding: 1rem 1.5rem; }
    .wizard-container { margin: 2rem auto; padding: 1rem; }
}
```

- [ ] **Step 3: Commit**

```bash
git add templates/base.html static/style.css
git commit -m "feat: add base template and global styles"
```

---

### Task 8: 前端 — 首页向导

**Files:**
- Create: `templates/index.html`
- Modify: `static/app.js`

- [ ] **Step 1: 创建 templates/index.html**

```html
{% extends "base.html" %}
{% block title %}新建教程 — 学习教程生成器{% endblock %}
{% block content %}
<div class="wizard-container" id="wizard">
    <div class="wizard-steps">
        <span class="dot active" data-step="1"></span>
        <span class="dot" data-step="2"></span>
        <span class="dot" data-step="3"></span>
        <span class="dot" data-step="4"></span>
        <span class="dot" data-step="5"></span>
        <span class="dot" data-step="6"></span>
        <span class="dot" data-step="7"></span>
    </div>

    <div class="wizard-card" id="wizard-card">
        <!-- Step 1 -->
        <div class="step" data-step="1" style="display:block">
            <h2>你想学什么？</h2>
            <p class="hint">比如：Python FastAPI、React 前端、机器学习入门、Docker 容器化...</p>
            <input type="text" id="topic" placeholder="输入你想学的知识或技能" autofocus>
            <button class="btn" onclick="nextStep(1, {topic: getVal('topic')})">继续 →</button>
        </div>

        <!-- Step 2 -->
        <div class="step" data-step="2" style="display:none">
            <h2>为什么想学？</h2>
            <p class="hint">比如：工作需要、想转行、兴趣探索、学校课程要求...<br>这会帮助我更好地定制教程中的示例和项目方向。</p>
            <textarea id="why" placeholder="选填，但告诉我原因能让教程更贴合你的场景"></textarea>
            <button class="btn" onclick="nextStep(2, {why_learning: getVal('why')})">继续 →</button>
            <button class="btn skip" onclick="nextStep(2, {why_learning: ''})">跳过</button>
        </div>

        <!-- Step 3 -->
        <div class="step" data-step="3" style="display:none">
            <h2>你现在什么水平？</h2>
            <select id="level">
                <option value="absolute_beginner">从没用过命令行 — 完全零基础</option>
                <option value="some_coding">会写点代码但不熟 — 学过基础语法但没做过完整项目</option>
                <option value="one_language" selected>熟悉至少一门语言 — 能独立写小项目</option>
                <option value="experienced">做过项目，想学新技术栈 — 有开发经验</option>
                <option value="expert">有多年经验，想深入某个方向 — 专家级</option>
            </select>
            <button class="btn" onclick="nextStep(3, {level: getVal('level')})">继续 →</button>
        </div>

        <!-- Step 4 -->
        <div class="step" data-step="4" style="display:none">
            <h2>想学到什么程度？</h2>
            <p class="hint">描述你学成后想做的事情，越具体越好。<br>比如："用 FastAPI 写一个带用户认证和数据库的 Todo API，部署到服务器上"</p>
            <textarea id="goal" placeholder="我学成后想..."></textarea>
            <button class="btn" onclick="nextStep(4, {goal: getVal('goal')})">继续 →</button>
        </div>

        <!-- Step 5 -->
        <div class="step" data-step="5" style="display:none">
            <h2>你的开发环境？</h2>
            <select id="os">
                <option value="macOS">macOS</option>
                <option value="Windows" selected>Windows</option>
                <option value="Linux">Linux</option>
            </select>
            <p class="hint" style="margin-top:1rem">开发工具情况：</p>
            <select id="dev_tools">
                <option value="none">还没装任何东西</option>
                <option value="has_runtime">装了 Python/Node 但没配编辑器</option>
                <option value="has_full_env" selected>有完整的开发环境（IDE + 编译器 + Git）</option>
            </select>
            <button class="btn" onclick="nextStep(5, {os: getVal('os'), dev_tools: getVal('dev_tools')})">继续 →</button>
        </div>

        <!-- Step 6 -->
        <div class="step" data-step="6" style="display:none">
            <h2>你的学习习惯？</h2>
            <p class="hint">每天可用时间：</p>
            <select id="hours_per_day">
                <option value="0.5">不到 30 分钟</option>
                <option value="1" selected>30 分钟 - 1 小时</option>
                <option value="2">1 - 2 小时</option>
                <option value="3">2 小时以上</option>
            </select>
            <p class="hint" style="margin-top:1rem">偏好学习方式：</p>
            <select id="learning_style">
                <option value="understand_first">喜欢先理解原理再看代码</option>
                <option value="practice_first" selected>喜欢先跑起来再看原理</option>
                <option value="follow_along">无所谓，跟着节奏走</option>
            </select>
            <button class="btn" onclick="nextStep(6, {hours_per_day: getVal('hours_per_day'), learning_style: getVal('learning_style')})">继续 →</button>
        </div>

        <!-- Step 7 -->
        <div class="step" data-step="7" style="display:none">
            <h2>有特别想做的项目吗？</h2>
            <p class="hint">比如：用 React 写一个个人博客、用 Python 写个股票分析脚本...</p>
            <textarea id="project_idea" placeholder="选填，如果有，教程中的练习会围绕这个方向设计"></textarea>
            <button class="btn" onclick="nextStep(7, {project_idea: getVal('project_idea')})">继续 →</button>
            <button class="btn skip" onclick="nextStep(7, {project_idea: ''})">跳过</button>
        </div>

        <!-- Summary -->
        <div class="step" data-step="summary" style="display:none">
            <h2>确认信息</h2>
            <div id="summary-content"></div>
            <button class="btn" onclick="submitWizard()">开始生成教程！</button>
        </div>
    </div>
</div>
{% endblock %}
```

- [ ] **Step 2: 创建 static/app.js**

```javascript
// ---- Wizard logic ----
const wizardData = {};

function getVal(id) {
    const el = document.getElementById(id);
    return el ? el.value : '';
}

function nextStep(stepNum, data) {
    Object.assign(wizardData, data);
    // Hide current step
    document.querySelector(`.step[data-step="${stepNum}"]`).style.display = 'none';

    if (stepNum >= 7) {
        showSummary();
    } else {
        const nextStepNum = stepNum + 1;
        document.querySelector(`.step[data-step="${nextStepNum}"]`).style.display = 'block';
        // Focus first input in next step
        const nextInput = document.querySelector(`.step[data-step="${nextStepNum}"] input, .step[data-step="${nextStepNum}"] textarea, .step[data-step="${nextStepNum}"] select`);
        if (nextInput) nextInput.focus();
    }
    updateDots(stepNum >= 7 ? 7 : stepNum + 1);
}

function updateDots(activeStep) {
    document.querySelectorAll('.wizard-steps .dot').forEach((dot, i) => {
        dot.className = 'dot';
        if (i + 1 < activeStep) dot.classList.add('done');
        else if (i + 1 === activeStep) dot.classList.add('active');
        if (activeStep > 7) dot.classList.add('done');
    });
}

function showSummary() {
    const container = document.getElementById('summary-content');
    const labels = {
        topic: '想学什么', why_learning: '为什么学', level: '当前水平',
        goal: '学习目标', os: '操作系统', dev_tools: '开发工具',
        hours_per_day: '每天时间', learning_style: '学习方式', project_idea: '想做的项目'
    };
    const levelNames = {
        absolute_beginner: '完全零基础', some_coding: '有一点基础',
        one_language: '熟悉至少一门语言', experienced: '有项目经验', expert: '专家级'
    };
    const devToolNames = { none: '还没装任何东西', has_runtime: '装了运行时', has_full_env: '完整开发环境' };
    const styleNames = { understand_first: '先理解原理', practice_first: '先跑起来', follow_along: '跟着节奏走' };

    let html = '<dl style="margin: 1rem 0;">';
    for (const [key, val] of Object.entries(wizardData)) {
        if (!val) continue;
        let display = val;
        if (key === 'level') display = levelNames[val] || val;
        if (key === 'dev_tools') display = devToolNames[val] || val;
        if (key === 'learning_style') display = styleNames[val] || val;
        html += `<dt style="font-weight:600;margin-top:0.5rem;">${labels[key] || key}</dt><dd style="color:#656d76;">${display}</dd>`;
    }
    html += '</dl>';
    container.innerHTML = html;
    document.querySelector('.step[data-step="summary"]').style.display = 'block';
    updateDots(7);
}

async function submitWizard() {
    try {
        const resp = await fetch('/api/tutorial', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(wizardData),
        });
        const { tutorial_id } = await resp.json();
        window.location.href = `/tutorial/${tutorial_id}`;
    } catch (e) {
        alert('创建教程失败：' + e.message);
    }
}

// ---- Tutorial page (tutorial.html) logic ----
function initTutorialPage() {
    if (!document.getElementById('tutorial-page')) return;
    startSSE();
    loadFirstChapter();
}

function loadFirstChapter() {
    // Click the first completed chapter, or the first chapter overall
    const firstLink = document.querySelector('.sidebar a.completed, .sidebar a');
    if (firstLink) firstLink.click();
}

function loadChapter(tutorialId, chapterFile, element) {
    // Highlight active
    document.querySelectorAll('.sidebar a').forEach(a => a.classList.remove('active'));
    element.classList.add('active');

    // Load content
    fetch(`/api/chapter/${tutorialId}/${chapterFile}`)
        .then(r => r.json())
        .then(data => {
            if (data.content) {
                const html = marked.parse(data.content);
                document.getElementById('chapter-content').innerHTML = html;
                hljs.highlightAll();
            }
        });

    return false; // prevent link navigation
}

function startSSE() {
    const tutorialId = document.getElementById('tutorial-page').dataset.tutorialId;
    const evtSource = new EventSource(`/api/tutorial/${tutorialId}/generate`);

    evtSource.addEventListener('outline_start', () => {
        document.getElementById('status-text').textContent = '正在规划学习路径...';
    });

    evtSource.addEventListener('outline_complete', (e) => {
        const data = JSON.parse(e.data);
        document.getElementById('status-text').textContent = `已规划 ${data.chapters.length} 章，开始生成...`;
        // Reload page to show sidebar with new chapters
        setTimeout(() => location.reload(), 1000);
    });

    evtSource.addEventListener('chapter_start', (e) => {
        const data = JSON.parse(e.data);
        document.getElementById('status-text').textContent =
            `正在生成第 ${data.chapter}/${data.total} 章：${data.title}`;
        updateSidebarStatus(data.chapter, 'generating');
    });

    evtSource.addEventListener('content_delta', (e) => {
        // Content deltas are shown in real-time if user is on the generating chapter
    });

    evtSource.addEventListener('chapter_complete', (e) => {
        const data = JSON.parse(e.data);
        updateSidebarStatus(data.chapter, 'completed');
        updateProgress(data.chapter);
    });

    evtSource.addEventListener('all_complete', () => {
        document.getElementById('status-text').textContent = '全部章节生成完毕！';
        document.querySelector('.progress-bar .fill').style.width = '100%';
        evtSource.close();
    });

    evtSource.onerror = () => {
        document.getElementById('status-text').textContent = '生成中断，刷新页面继续...';
    };
}

function updateSidebarStatus(chapterNum, status) {
    const icon = document.querySelector(`.sidebar a[data-chapter="${chapterNum}"] .status-icon`);
    if (icon) {
        icon.textContent = status === 'completed' ? '✅' : '🔄';
    }
}

function updateProgress(completed) {
    const total = parseInt(document.getElementById('tutorial-page').dataset.totalChapters);
    const pct = Math.round((completed / total) * 100);
    document.querySelector('.progress-bar .fill').style.width = pct + '%';
}

// Configure marked.js
marked.setOptions({
    breaks: false,
    gfm: true,
});

// Mobile menu toggle
function toggleSidebar() {
    document.querySelector('.sidebar').classList.toggle('open');
}
```

- [ ] **Step 3: Commit**

```bash
git add templates/index.html static/app.js
git commit -m "feat: add wizard homepage and tutorial page JS logic"
```

---

### Task 9: 前端 — 教程阅读页

**Files:**
- Create: `templates/tutorial.html`

- [ ] **Step 1: 创建 templates/tutorial.html**

```html
{% extends "base.html" %}
{% block title %}{{ index.title }} — 学习教程生成器{% endblock %}
{% block content %}
<div id="tutorial-page"
     data-tutorial-id="{{ tutorial_id }}"
     data-total-chapters="{{ index.chapters|length }}">
<div class="tutorial-layout">
    <!-- Mobile menu toggle -->
    <button class="menu-toggle" onclick="toggleSidebar()">☰</button>

    <aside class="sidebar">
        <h3>📖 章节目录</h3>
        <ol>
            {% for ch in index.chapters %}
            <li>
                <a href="#"
                   class="{{ 'completed' if ch.status == 'completed' else '' }}"
                   data-chapter="{{ loop.index }}"
                   onclick="return loadChapter('{{ tutorial_id }}', '{{ ch.file }}', this)">
                    <span class="status-icon">
                        {% if ch.status == 'completed' %}✅
                        {% elif ch.status == 'generating' %}🔄
                        {% else %}⬜{% endif %}
                    </span>
                    <span class="chapter-title">第{{ loop.index }}章：{{ ch.title }}</span>
                </a>
            </li>
            {% endfor %}
        </ol>

        {% if index.glossary %}
        <h3 style="margin-top:1.5rem;">📝 术语表</h3>
        <ul style="list-style:none;padding:0;font-size:0.85rem;">
            {% for g in index.glossary %}
            <li style="margin-bottom:0.3rem;">
                <strong>{{ g.term }}</strong>：{{ g.definition }}
                <a href="#" onclick="return loadChapter('{{ tutorial_id }}', '{{ g.chapter }}', this)" style="font-size:0.8rem;color:var(--color-accent);">出处</a>
            </li>
            {% endfor %}
        </ul>
        {% endif %}
    </aside>

    <div class="content-area">
        <div id="chapter-content">
            {% if not index.chapters or index.chapters[0].status == 'pending' %}
            <div class="wizard-card" style="text-align:center;">
                <h2>正在生成教程...</h2>
                <p id="status-text">正在规划学习路径</p>
            </div>
            {% else %}
            <p>选择左侧章节开始阅读 👈</p>
            {% endif %}
        </div>

        <div class="chapter-nav">
            <span id="prev-chapter"></span>
            <span id="next-chapter"></span>
        </div>
    </div>
</div>

<div class="progress-bar">
    <div class="fill" style="width: {{ (index.chapters|selectattr('status', 'equalto', 'completed')|list|length / index.chapters|length * 100)|round if index.chapters else 0 }}%"></div>
</div>
</div>

<script>
// Initialize when DOM is ready
document.addEventListener('DOMContentLoaded', initTutorialPage);
</script>
{% endblock %}
```

- [ ] **Step 3: Commit**

```bash
git add templates/tutorial.html
git commit -m "feat: add tutorial reading page template"
```

---

### Task 10: 集成修复与端到端验证

**Files:**
- Modify: `main.py` (添加 `import json`，确保所有路由正确)

- [ ] **Step 1: 修复 main.py 中的遗漏**

确认 `main.py` 顶部包含：
```python
import json
```
（已在 Step 1 中的 main.py 生成 SSE 端点里用到 `json.dumps`）

- [ ] **Step 2: 确保 tutorials/ 目录在 gitignore 中**

```bash
echo "tutorials/" >> .gitignore
```

- [ ] **Step 3: 启动应用验证骨架能运行**

```bash
pip install -r requirements.txt
python -c "from main import app; print('App loaded successfully')"
```

Expected: `App loaded successfully`

- [ ] **Step 4: 验证静态文件和模板能加载（不依赖 LLM API Key）**

```bash
python -c "
from fastapi.testclient import TestClient
from main import app
client = TestClient(app)
# 首页
r = client.get('/')
assert r.status_code == 200
assert '你想学什么' in r.text
# API 创建教程
r = client.post('/api/tutorial', json={'topic': 'Test', 'level': 'beginner', 'goal': 'test', 'why_learning': '', 'os': 'macOS', 'dev_tools': 'none', 'hours_per_day': '1', 'learning_style': 'follow_along', 'project_idea': ''})
assert r.status_code == 200
print('All smoke tests passed!')
"
```

Expected: `All smoke tests passed!`

- [ ] **Step 5: Commit**

```bash
git add -A && git diff --cached --stat
# 确认变更正确后
git commit -m "feat: complete integration, fix imports, add smoke tests"
```

---

## 执行顺序建议

1. Task 1 → Task 2（存储层先就位，其他模块才能用）
2. Task 3（LLM 层，后续所有生成逻辑的基础）
3. Task 4（搜索服务，planner 和 writer 都要用）
4. Task 5（大纲生成器，可独立测试）
5. Task 6（章节撰写器，最核心的模块）
6. Task 7 + Task 8 + Task 9（前端三个文件，可与后端并行开发）
7. Task 10（整体集成和验证）

## 预估总任务量

| 类别 | 文件数 | 预估代码量 |
|------|--------|-----------|
| 后端核心 | 6 | ~400 行 Python |
| 后端测试 | 4 | ~120 行 Python |
| 前端模板 | 3 | ~150 行 HTML |
| 前端样式 | 1 | ~200 行 CSS |
| 前端脚本 | 1 | ~150 行 JS |
| 配置/文档 | 5 | ~50 行 |

总计约 **20 个文件，~1000 行代码**。
