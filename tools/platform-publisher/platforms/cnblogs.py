"""博客园发布器 — MetaWeblog XML-RPC API"""
import os
import xmlrpc.client
from pathlib import Path
from datetime import datetime
from platforms.base import PlatformPublisher


class CnblogsPublisher(PlatformPublisher):
    name = "cnblogs"
    ENDPOINT_TEMPLATE = "https://rpc.cnblogs.com/metaweblog/{blogname}"

    def __init__(self, cookies_dir: Path | None = None):
        super().__init__(cookies_dir)

    def is_authenticated(self) -> bool:
        return all([os.getenv("CNBLOGS_BLOGNAME"), os.getenv("CNBLOGS_USERNAME"), os.getenv("CNBLOGS_TOKEN")])

    def login(self) -> bool:
        blog, user, token = os.getenv("CNBLOGS_BLOGNAME", ""), os.getenv("CNBLOGS_USERNAME", ""), os.getenv("CNBLOGS_TOKEN", "")
        if not blog or not user or not token:
            print("  ❌ 缺少 CNBLOGS_BLOGNAME / CNBLOGS_USERNAME / CNBLOGS_TOKEN"); return False
        try:
            s = self._server()
            s.metaWeblog.getCategories(blog, user, token)
            print("  ✅ 博客园 API 连接成功"); return True
        except Exception as e:
            print(f"  ❌ 连接失败: {e}"); return False

    def _server(self):
        return xmlrpc.client.ServerProxy(self.ENDPOINT_TEMPLATE.format(blogname=os.getenv("CNBLOGS_BLOGNAME", "")), allow_none=True)

    def publish(self, title: str, content: str, tags: list[str] | None = None) -> dict:
        blog, user, token = os.getenv("CNBLOGS_BLOGNAME", ""), os.getenv("CNBLOGS_USERNAME", ""), os.getenv("CNBLOGS_TOKEN", "")
        if not all([blog, user, token]): return {"success": False, "error": "凭证未配置"}
        try:
            s = self._server()
            cats = s.metaWeblog.getCategories(blog, user, token)
            md_cat = next((c["title"] for c in cats if "Markdown" in c.get("title", "")), "[Markdown]")
            categories = [md_cat]
            if custom := os.getenv("CNBLOGS_CATEGORY", ""): categories.append(custom)
            post_id = s.metaWeblog.newPost(blog, user, token, {
                "title": title, "description": content, "categories": categories, "dateCreated": datetime.now()
            }, True)
            if post_id:
                url = f"https://www.cnblogs.com/{blog}/p/{post_id}.html"
                print(f"  ✅ 博客园发布成功: {url}"); return {"success": True, "url": url}
            return {"success": False, "error": "post_id 为空"}
        except xmlrpc.client.Fault as e: return {"success": False, "error": f"XML-RPC: {e.faultString}"}
        except Exception as e: return {"success": False, "error": str(e)}
