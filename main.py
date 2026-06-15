from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

import config

BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")

class NoCacheStaticFiles(StaticFiles):
    """开发用：禁用静态文件缓存，确保浏览器始终获取最新 JS/CSS"""
    async def __call__(self, scope, receive, send):
        async def no_cache_send(message):
            if message["type"] == "http.response.start":
                headers = dict(message.get("headers", []))
                headers[b"cache-control"] = b"no-store, no-cache, must-revalidate, max-age=0"
                headers[b"pragma"] = b"no-cache"
                headers[b"expires"] = b"0"
                message["headers"] = list(headers.items())
            await send(message)
        await super().__call__(scope, receive, no_cache_send)


app = FastAPI(title="Learn Tutorial Generator")
app.mount("/static", NoCacheStaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(
        request,
        "index.html",
        {"configured": config.is_configured()}
    )


@app.get("/tutorial/{tutorial_id}", response_class=HTMLResponse)
async def tutorial_page(request: Request, tutorial_id: str):
    from server.storage import load_index
    index = load_index(tutorial_id)
    if index is None:
        return HTMLResponse("<h1>教程不存在</h1><p>该教程可能已被删除。</p><a href='/'>返回首页</a>", status_code=404)
    return templates.TemplateResponse(
        request,
        "tutorial.html",
        {"tutorial_id": tutorial_id, "index": index}
    )


@app.get("/api/tutorial/{tutorial_id}")
async def get_tutorial_data(tutorial_id: str):
    from server.storage import load_index
    index = load_index(tutorial_id)
    if index is None:
        return JSONResponse({"error": "not found"}, status_code=404)
    return index


@app.get("/api/chapter/{tutorial_id}/{chapter_file}")
async def get_chapter_content(tutorial_id: str, chapter_file: str):
    from server.storage import load_chapter
    content = load_chapter(tutorial_id, chapter_file)
    if content is None:
        return JSONResponse({"error": "not found"}, status_code=404)
    return {"content": content}


@app.post("/api/tutorial")
async def create_tutorial(request: Request):
    data = await request.json()
    topic = data.get("topic", "")
    if not topic:
        return JSONResponse({"error": "topic is required"}, status_code=400)
    from server.storage import create_tutorial_dir
    tutorial_id = topic.lower().replace(" ", "-").replace("/", "-")
    create_tutorial_dir(tutorial_id, data)
    return {"tutorial_id": tutorial_id}


@app.get("/api/tutorial/{tutorial_id}/generate")
async def generate(request: Request, tutorial_id: str):
    import json
    from server.storage import load_index, save_index
    from server.planner import generate_outline
    from server.writer import generate_chapter

    async def event_stream():
        import asyncio

        index = load_index(tutorial_id)
        if index is None:
            yield f"event: gen_error\ndata: {json.dumps({'msg': '教程不存在'})}\n\n"
            return

        # Check API key
        if not config.LLM_API_KEY:
            yield f"event: gen_error\ndata: {json.dumps({'msg': '未配置 LLM API Key，请编辑 .env 文件添加 LLM_API_KEY'})}\n\n"
            return

        # Step 1: generate outline if not done
        if not index.get("chapters"):
            yield "event: outline_start\ndata: {}\n\n"
            try:
                chapter_titles = await generate_outline(index)
            except Exception as e:
                yield f"event: gen_error\ndata: {json.dumps({'msg': f'大纲生成失败: {str(e)}'})}\n\n"
                return
                return

            index["chapters"] = [
                {
                    "file": f"chapter-{i+1:02d}.md",
                    "title": t,
                    "status": "pending",
                    "glossary_terms": [],
                    "prerequisites": [],
                    "estimated_minutes": 0,
                }
                for i, t in enumerate(chapter_titles)
            ]
            index["current_chapter"] = 0
            save_index(tutorial_id, index)
            yield f"event: outline_complete\ndata: {json.dumps({'chapters': chapter_titles})}\n\n"

        # Step 2: generate each pending chapter
        for i, ch in enumerate(index["chapters"]):
            if ch["status"] == "completed":
                continue

            ch["status"] = "generating"
            index["current_chapter"] = i + 1
            save_index(tutorial_id, index)

            yield f"event: chapter_start\ndata: {json.dumps({'chapter': i+1, 'total': len(index['chapters']), 'title': ch['title']})}\n\n"

            try:
                async for delta in generate_chapter(index, ch):
                    yield f"event: content_delta\ndata: {json.dumps({'text': delta})}\n\n"
            except Exception as e:
                ch["status"] = "pending"
                save_index(tutorial_id, index)
                yield f"event: chapter_error\ndata: {json.dumps({'chapter': i+1, 'msg': f'第{i+1}章生成失败: {str(e)}'})}\n\n"
                continue

            ch["status"] = "completed"
            save_index(tutorial_id, index)
            yield f"event: chapter_complete\ndata: {json.dumps({'chapter': i+1, 'file': ch['file']})}\n\n"

        yield "event: all_complete\ndata: {}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


if __name__ == "__main__":
    uvicorn.run("main:app", host=config.HOST, port=config.PORT, reload=True)
