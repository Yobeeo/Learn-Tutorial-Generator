"""
HTTP 代理服务器——纯转发，不理解业务
部署在固定 IP 云服务器上，本地通过它代理微信 API 请求（满足 IP 白名单要求）

启动: uvicorn server:app --host 0.0.0.0 --port 8000
"""
import os
import logging
import time

import requests
from fastapi import FastAPI, Header, HTTPException, Request
from pydantic import BaseModel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger("proxy-server")

API_KEY = os.getenv("PUBLISH_API_KEY", "change-me")
app = FastAPI(title="Publish Proxy")


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start = time.time()
    response = await call_next(request)
    elapsed = time.time() - start
    log.info("%s %s → %s (%.2fs)", request.method, request.url.path, response.status_code, elapsed)
    return response


# ---- 模型 ----
class ProxyRequest(BaseModel):
    url: str                        # 目标 URL
    method: str = "POST"            # HTTP 方法
    params: dict = {}               # URL 查询参数（GET 用）
    json_body: dict | None = None   # JSON 请求体（直接 dict → ensure_ascii=False 序列化）
    form_data: dict | None = None   # multipart 文件上传：{field: {filename, content_type, data_base64}}
    raw_body: str | None = None     # 原始字节的 base64（用于需要精确控制 body 的场景）
    raw_content_type: str = ""      # raw_body 的 Content-Type


# ---- 端点 ----
@app.get("/api/health")
async def health():
    return {"status": "ok"}


@app.post("/api/publish")
async def proxy(req: ProxyRequest, x_api_key: str | None = Header(None)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid API key")

    log.info("代理请求: %s %s", req.method, req.url[:80])

    try:
        if req.form_data:
            files = {}
            for field, info in req.form_data.items():
                import base64
                data = base64.b64decode(info["data_base64"])
                files[field] = (info["filename"], data, info.get("content_type", "application/octet-stream"))
            resp = requests.request(req.method, req.url, params=req.params, files=files, timeout=60)
        elif req.raw_body:
            import base64
            raw_bytes = base64.b64decode(req.raw_body)
            headers = {"Content-Type": req.raw_content_type} if req.raw_content_type else {}
            resp = requests.request(req.method, req.url, params=req.params, data=raw_bytes, headers=headers, timeout=30)
        elif req.json_body is not None:
            # 微信要求中文不转义——ensure_ascii=False
            import json
            raw_bytes = json.dumps(req.json_body, ensure_ascii=False).encode("utf-8")
            resp = requests.request(req.method, req.url, params=req.params, data=raw_bytes,
                                    headers={"Content-Type": "application/json; charset=utf-8"}, timeout=30)
        else:
            resp = requests.request(req.method, req.url, params=req.params, timeout=30)

        return {
            "status": resp.status_code,
            "body": resp.text,
            "content_type": resp.headers.get("Content-Type", ""),
        }
    except Exception as e:
        log.exception("代理请求失败")
        raise HTTPException(status_code=502, detail=str(e))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
