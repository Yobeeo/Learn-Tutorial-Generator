from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import uvicorn

import config

BASE_DIR = Path(__file__).parent
templates = Jinja2Templates(directory=BASE_DIR / "templates")


class NoCacheStaticFiles(StaticFiles):
    async def __call__(self, scope, receive, send):
        async def no_cache_send(message):
            if message["type"] == "http.response.start":
                headers = dict(message.get("headers", []))
                headers[b"cache-control"] = b"no-store, no-cache, must-revalidate, max-age=0"
                message["headers"] = list(headers.items())
            await send(message)
        await super().__call__(scope, receive, no_cache_send)


app = FastAPI(title="Tutorial Reader")
app.mount("/static", NoCacheStaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    from server.storage import list_tutorials
    tutorials = list_tutorials()
    return templates.TemplateResponse(request, "index.html", {"tutorials": tutorials})


@app.get("/tutorial/{tutorial_id}", response_class=HTMLResponse)
async def tutorial_page(request: Request, tutorial_id: str):
    from server.storage import load_index
    index = load_index(tutorial_id)
    if index is None:
        return HTMLResponse("<h1>教程不存在</h1><a href='/'>返回首页</a>", status_code=404)
    return templates.TemplateResponse(request, "tutorial.html", {
        "tutorial_id": tutorial_id, "index": index
    })


@app.get("/api/chapter/{tutorial_id}/{chapter_file}")
async def get_chapter(tutorial_id: str, chapter_file: str):
    from server.storage import load_chapter
    content = load_chapter(tutorial_id, chapter_file)
    if content is None:
        return JSONResponse({"error": "not found"}, status_code=404)
    return {"content": content}


if __name__ == "__main__":
    uvicorn.run("main:app", host=config.HOST, port=config.PORT, reload=True)
