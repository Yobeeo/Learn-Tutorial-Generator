"""微信公众号发布器 — 官方 API + code-snippet + mermaid 渲染"""
import io, os, time, re, html as _html, base64, tempfile, json as _json
from pathlib import Path
import requests
from platforms.base import PlatformPublisher

TOKEN_STYLE_MAP = None

class WechatPublisher(PlatformPublisher):
    name = "wechat"
    API_BASE = "https://api.weixin.qq.com/cgi-bin"

    def __init__(self, cookies_dir: Path | None = None):
        super().__init__(cookies_dir)
        self._token, self._token_expires = None, 0

    def _proxy(self, method: str, url: str, **kw) -> requests.Response:
        proxy = os.getenv("PROXY_URL", "")
        if not proxy:
            return requests.request(method, url, **kw)
        body = {"url": url, "method": method}
        if "params" in kw: body["params"] = kw["params"]
        if "files" in kw:
            body["form_data"] = {}
            for f, (fn, d, ct) in kw["files"].items():
                body["form_data"][f] = {"filename": fn, "content_type": ct,
                    "data_base64": base64.b64encode(d if isinstance(d, bytes) else d.read()).decode()}
        elif "data" in kw and isinstance(kw["data"], bytes):
            body["raw_body"] = base64.b64encode(kw["data"]).decode()
            body["raw_content_type"] = kw.get("headers", {}).get("Content-Type", "")
        elif "json" in kw: body["json_body"] = kw["json"]
        elif "data" in kw: body["json_body"] = kw["data"]
        r = requests.post(f"{proxy}/api/publish", json=body, headers={"X-Api-Key": os.getenv("PROXY_KEY", "")},
                           timeout=kw.get("timeout", 30) + 10, proxies={"http": None, "https": None}).json()
        pr = requests.Response(); pr.status_code = r["status"]; pr._content = r["body"].encode()
        pr.headers["Content-Type"] = r.get("content_type", ""); return pr

    def is_authenticated(self): return bool(os.getenv("WECHAT_APPID") and os.getenv("WECHAT_APPSECRET"))
    def login(self):
        if not self.is_authenticated(): print("  ❌ 缺少 WECHAT_APPID / WECHAT_APPSECRET"); return False
        if self._fetch(): print("  ✅ access_token OK"); return True
        return False

    def _fetch(self):
        try:
            r = self._proxy("GET", f"{self.API_BASE}/token",
                params={"grant_type": "client_credential", "appid": os.getenv("WECHAT_APPID", ""),
                        "secret": os.getenv("WECHAT_APPSECRET", "")}, timeout=10).json()
            if "access_token" in r: self._token = r["access_token"]; self._token_expires = time.time() + 6900; return self._token
        except: pass
    def _tok(self):
        if self._token and time.time() < self._token_expires: return self._token
        return self._fetch()

    def publish(self, title: str, content: str, tags: list[str] | None = None) -> dict:
        tok = self._tok()
        if not tok: return {"success": False, "error": "无 access_token"}
        thumb = self._cover(tok, title)
        html = self._md2html(content, tutorial_title=title)
        html = self._upload_imgs(tok, html)
        draft = self._draft(tok, title.strip()[:64], html, thumb)
        if not draft.get("media_id") and not draft.get("note"):
            return {"success": False, "error": f"草稿失败: {draft}"}
        mid = draft.get("media_id", "")
        if draft.get("note"): print(f"  ⚠️ {draft['note']}")
        if not mid: print("  ✅ 草稿已保存"); return {"success": True, "url": "公众号后台草稿箱"}
        pub = self._pub(tok, mid)
        print(f"  ✅ 已发布" if pub.get("success") else f"  ⚠️ 草稿 {mid}，请手动发布")
        return {"success": True, "url": f"草稿 {mid}", "note": pub.get("error", "")}

    def _cover(self, tok, t):
        for p in [os.getenv("WECHAT_COVER_IMAGE", "")]:
            if p and os.path.exists(p): img = open(p, "rb").read(); break
        else:
            try:
                from utils.cover import generate_cover; img = generate_cover(title=t, subtitle="LangGraph 实战教程")
            except:
                try:
                    from PIL import Image
                    buf = io.BytesIO()
                    Image.new("RGB", (900, 500), "#1a1a2e").save(buf, format="PNG")
                    img = buf.getvalue()
                except:
                    img = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg==")
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f: f.write(img); p = f.name
        try:
            with open(p, "rb") as f: fd = f.read()
            return self._proxy("POST", f"{self.API_BASE}/material/add_material?access_token={tok}&type=image",
                               files={"media": ("c.png", fd, "image/png")}, timeout=60).json().get("media_id", "")
        finally: os.unlink(p)

    def _draft(self, tok, t, c, thumb):
        b = {"articles": [{"title": t, "content": c, "content_source_url": "", "need_open_comment": 0, "only_fans_can_comment": 0}]}
        if thumb: b["articles"][0]["thumb_media_id"] = thumb
        raw = _json.dumps(b, ensure_ascii=False).encode()
        d = self._proxy("POST", f"{self.API_BASE}/draft/add?access_token={tok}", data=raw,
                         headers={"Content-Type": "application/json; charset=utf-8"}).json()
        if "media_id" in d: return {"media_id": d["media_id"]}
        if d.get("errcode") == 53402: return {"media_id": "", "note": "草稿已保存(封面裁剪假报错)"}
        return {"error": d}

    def _pub(self, tok, mid):
        raw = _json.dumps({"media_id": mid}, ensure_ascii=False).encode()
        d = self._proxy("POST", f"{self.API_BASE}/freepublish/submit?access_token={tok}", data=raw,
                         headers={"Content-Type": "application/json; charset=utf-8"}).json()
        return {"success": True} if d.get("errcode") == 0 else {"success": False, "error": d.get("errmsg", "")}

    # ---- Markdown → HTML ----
    def _md2html(self, md, tutorial_title=None):
        blocks, md = self._extract_blocks(md)
        try:
            import markdown; html = markdown.markdown(md, extensions=["fenced_code", "tables"])
        except: html = md.replace("\n", "<br>")
        for ph, (lang, code) in blocks.items():
            html = html.replace(ph, self._render_mermaid(code) if lang == "mermaid" else self._render_code(code, lang))
        return self._wechatify(html, tutorial_title=tutorial_title)

    @staticmethod
    def _extract_blocks(md):
        blocks, n = {}, [0]
        def _rep(m):
            lang, code = m.group(1) or "", m.group(2).strip("\n")
            ph = f"<div id=\"cb{n[0]}\"></div>"; blocks[ph] = (lang, code); n[0] += 1; return ph
        return blocks, re.sub(r"```(\w*)\n(.*?)```", _rep, md, flags=re.DOTALL)

    @classmethod
    def _render_code(cls, code, lang=""):
        """Dispatch to plain or highlighted renderer based on content analysis."""
        import re as _re
        if not lang or _re.search(r'[─-╿]', code):
            return cls._render_plain_block(code)
        return cls._render_highlighted(code, lang)

    @staticmethod
    def _render_plain_block(code):
        """Render ASCII art / plain text as <pre> with inline styles.

        Uses &nbsp; for spaces and <br> for line breaks. Simple <pre> with
        overflow-x:auto for horizontal scrolling — no flexbox, no nowrap.
        """
        lines = code.split('\n')
        escaped_lines = [_html.escape(line).replace(' ', '&nbsp;') for line in lines]
        joined = '<br>'.join(escaped_lines)
        return (
            '<pre style="color:#c9d1d9;background:#0d1117;font-size:90%;'
            'overflow-x:auto;border-radius:8px;line-height:1.5;'
            'margin:10px 8px;padding:16px;white-space:nowrap;">'
            f'{joined}</pre>'
        )

    @classmethod
    def _render_highlighted(cls, code, lang):
        """Render language-tagged code block with inline syntax highlighting (no class-based CSS)."""
        try:
            from pygments import lex
            from pygments.lexers import get_lexer_by_name
            from pygments.token import Comment, Keyword, Name, String, Number
        except ImportError:
            return cls._render_plain_block(code)

        global TOKEN_STYLE_MAP
        if TOKEN_STYLE_MAP is None:
            TOKEN_STYLE_MAP = [
                (Comment, "color:#5c6370;font-style:italic"),
                (Keyword, "color:#c678dd;font-weight:bold"),
                (String, "color:#98c379"),
                (Number, "color:#d19a66"),
                (Name.Function, "color:#61afef"),
                (Name.Class, "color:#61afef"),
                (Name.Builtin, "color:#e5c07b"),
                (String.Interpol, "color:#56b6c2"),
            ]

        try:
            lexer = get_lexer_by_name(lang, stripall=True) if lang else get_lexer_by_name("text", stripall=True)
        except:
            lexer = get_lexer_by_name("text", stripall=True)

        lines, cur = [], []
        for tt, val in lex(code, lexer):
            style = next((s for t, s in TOKEN_STYLE_MAP if tt in t), None)
            for i, part in enumerate(val.split('\n')):
                if i > 0:
                    lines.append(cur)
                    cur = []
                if part:
                    cur.append((part, style))
        if cur:
            lines.append(cur)

        code_lines = []
        for lt in lines:
            if not lt:
                code_lines.append('')
            else:
                parts = []
                for text, sty in lt:
                    escaped = _html.escape(text).replace(' ', '&nbsp;')
                    if sty:
                        parts.append(f'<span style="{sty}">{escaped}</span>')
                    else:
                        parts.append(escaped)
                code_lines.append(''.join(parts))

        joined = '<br>'.join(code_lines)
        return (
            '<pre style="color:#c9d1d9;background:#0d1117;font-size:90%;'
            'overflow-x:auto;border-radius:8px;line-height:1.5;'
            'margin:10px 8px;padding:16px;white-space:nowrap;">'
            f'{joined}</pre>'
        )

    @staticmethod
    def _render_mermaid(code):
        encoded = base64.urlsafe_b64encode(code.encode()).decode().rstrip("=")
        return f'<img src="https://mermaid.ink/img/{encoded}?type=png" alt="diagram" style="max-width:100%;margin:16px 0;">'

    def _upload_imgs(self, tok, html):
        def _rep(m):
            src = m.group(1)
            if not src.startswith("http"): return m.group(0)
            try:
                r = requests.get(src, timeout=30, proxies={"http": None, "https": None})
                if r.status_code == 200 and len(r.content) > 100:
                    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f: f.write(r.content); p = f.name
                    try:
                        with open(p, "rb") as f: fd = f.read()
                        url = self._proxy("POST", f"{self.API_BASE}/media/uploadimg?access_token={tok}",
                                           files={"media": ("i.png", fd, "image/png")}, timeout=30).json().get("url", "")
                        if url: return f'<img src="{url}" alt="diagram" style="max-width:100%;margin:16px 0;">'
                    finally: os.unlink(p)
            except: pass
            return m.group(0)
        return re.sub(r'<img[^>]*src="([^"]*)"[^>]*>', _rep, html)

    def _wechatify(self, html, tutorial_title=None):
        html = re.sub(r"<h1[^>]*>(.*?)</h1>",
            r'<p style="font-size:22px;font-weight:bold;color:#07c160;text-align:center;margin:24px 0 16px;padding-bottom:10px;border-bottom:2px solid #07c160;">\1</p>', html, flags=re.DOTALL)
        html = re.sub(r"<h2[^>]*>(.*?)</h2>",
            r'<p style="font-size:20px;font-weight:bold;color:#333;margin:28px 0 14px;padding-left:12px;border-left:4px solid #07c160;">\1</p>', html, flags=re.DOTALL)
        html = re.sub(r"<h3[^>]*>(.*?)</h3>",
            r'<p style="font-size:18px;font-weight:bold;color:#444;margin:22px 0 10px;">\1</p>', html, flags=re.DOTALL)
        html = re.sub(r"<h4[^>]*>(.*?)</h4>",
            r'<p style="font-size:16px;font-weight:bold;color:#555;margin:18px 0 8px;">\1</p>', html, flags=re.DOTALL)
        html = re.sub(r'<a[^>]*href=["\']([^"\']*)["\'][^>]*>(.*?)</a>',
            lambda m: f'<span style="color:#576b95;">{m.group(2)} ({m.group(1)})</span>', html, flags=re.DOTALL)
        html = re.sub(r"<ul[^>]*>(.*?)</ul>", lambda m: self._ul2p(m.group(1), "•"), html, flags=re.DOTALL)
        html = re.sub(r"<ol[^>]*>(.*?)</ol>", lambda m: self._ul2p(m.group(1), "", True), html, flags=re.DOTALL)
        html = re.sub(r"<blockquote[^>]*>(.*?)</blockquote>",
            r'<blockquote style="border-left:4px solid #07c160;padding:12px 16px;margin:16px 0;background:#f0faf3;"><p style="font-size:15px;color:#444;line-height:1.8;margin:0;">\1</p></blockquote>', html, flags=re.DOTALL)
        html = re.sub(r"<p>", r'<p style="font-size:15px;color:#333;line-height:1.85;margin:0 0 16px;letter-spacing:0.5px;">', html)
        html = re.sub(r"<code>", r'<code style="background:#f0f0f0;color:#c7254e;padding:2px 6px;border-radius:3px;font-size:14px;font-family:Consolas,monospace;">', html)
        html = re.sub(r"<strong>", r'<strong style="color:#07c160;font-weight:bold;">', html)
        html = re.sub(r"<table>", r'<table style="width:100%;border-collapse:collapse;margin:16px 0;font-size:14px;">', html)
        html = re.sub(r"<th>", r'<th style="border:1px solid #ddd;padding:10px 14px;background:#f0faf3;color:#333;font-weight:bold;text-align:left;">', html)
        html = re.sub(r"<td>", r'<td style="border:1px solid #ddd;padding:8px 14px;color:#555;">', html)
        html = re.sub(r"<hr\s*/?>", r'<hr style="border:none;border-top:1px solid #e8e8e8;margin:30px 0;">', html)
        ttl = tutorial_title or "实战教程"
        h = f'<p style="text-align:center;font-size:13px;color:#999;letter-spacing:2px;margin-bottom:20px;">📘 {ttl}</p>'
        f = '<div style="margin-top:40px;padding:20px;background:#f8f8f8;border-radius:6px;text-align:center;"><p style="font-size:14px;color:#666;margin:0;">如果觉得有用，<strong style="color:#07c160;">点赞 + 在看</strong> 支持一下 👇</p><p style="font-size:13px;color:#999;margin:8px 0 0;">关注我，不错过后续更新</p></div>'
        return f'<section style="max-width:100%;padding:0 8px;">{h}{html}{f}</section>'

    @staticmethod
    def _ul2p(items, marker, ordered=False):
        lis = re.findall(r'<li[^>]*>(.*?)</li>', items, re.DOTALL)
        if not lis: return items
        res = []
        for i, li in enumerate(lis):
            c = li.strip()
            if not c or not re.sub(r'<[^>]+>', '', c).strip(): continue
            p = f"{i + 1}. " if ordered else f"{marker} "
            res.append(f'<p style="font-size:15px;color:#333;line-height:1.8;margin:0;padding:2px 0;">{p}{c}</p>')
        return "\n".join(res)
