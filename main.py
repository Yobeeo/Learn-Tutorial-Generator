from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

import config

BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")

app = FastAPI(title="Learn Tutorial Generator")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/tutorial/{tutorial_id}", response_class=HTMLResponse)
async def tutorial_page(request: Request, tutorial_id: str):
    from server.storage import load_index
    index = load_index(tutorial_id)
    if index is None:
        return HTMLResponse("<h1>教程不存在</h1><p>该教程可能已被删除。</p><a href='/'>返回首页</a>", status_code=404)
    return templates.TemplateResponse(
        "tutorial.html",
        {"request": request, "tutorial_id": tutorial_id, "index": index}
    )


@app.get("/api/tutorial/{tutorial_id}")
async def get_tutorial_data(tutorial_id: str):
    from server.storage import load_index
    index = load_index(tutorial_id)
    if index is None:
        return {"error": "not found"}, 404
    return index


@app.get("/api/chapter/{tutorial_id}/{chapter_file}")
async def get_chapter_content(tutorial_id: str, chapter_file: str):
    from server.storage import load_chapter
    content = load_chapter(tutorial_id, chapter_file)
    if content is None:
        return {"error": "not found"}, 404
    return {"content": content}


@app.post("/api/tutorial")
async def create_tutorial(request: Request):
    data = await request.json()
    topic = data.get("topic", "")
    if not topic:
        return {"error": "topic is required"}, 400
    from server.storage import create_tutorial_dir
    tutorial_id = topic.lower().replace(" ", "-").replace("/", "-")
    create_tutorial_dir(tutorial_id, data)
    return {"tutorial_id": tutorial_id}


@app.get("/api/tutorial/{tutorial_id}/generate")
async def generate(request: Request, tutorial_id: str):
    async def event_stream():
        yield "event: status\ndata: {\"msg\": \"Task 6 will implement this\"}\n\n"
        yield "event: all_complete\ndata: {}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


if __name__ == "__main__":
    uvicorn.run("main:app", host=config.HOST, port=config.PORT, reload=True)
