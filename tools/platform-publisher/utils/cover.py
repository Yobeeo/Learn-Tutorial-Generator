"""封面图生成 — AI 生图(Pollinations) / Pillow 文字"""
import io, os, hashlib, tempfile
from pathlib import Path
from urllib.parse import quote

_CACHE_DIR = Path(tempfile.gettempdir()) / "localtrend_covers"
_FONTS = ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/consola.ttf",
          "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"]

def generate_cover(title="", subtitle="LangGraph 实战教程"):
    key = hashlib.md5(f"{title}:{subtitle}".encode()).hexdigest()[:12]
    _CACHE_DIR.mkdir(exist_ok=True)
    cf = _CACHE_DIR / f"{key}.png"
    if cf.exists() and __import__("time").time() - cf.stat().st_mtime < 86400:
        return cf.read_bytes()
    result = _ai_cover(title, subtitle) if os.getenv("COVER_MODE", "ai+text") != "text" else None
    if not result:
        print("  ⚠️ AI 封面失败，降级文字封面")
        result = _text_cover(title, subtitle)
    cf.write_bytes(result); return result

def _detect_proxy():
    if os.name == "nt":
        try:
            import winreg
            k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Internet Settings")
            enabled, _ = winreg.QueryValueEx(k, "ProxyEnable")
            if enabled: server, _ = winreg.QueryValueEx(k, "ProxyServer"); winreg.CloseKey(k)
            return {"http": f"http://{server}", "https": f"http://{server}"} if enabled and server else None
            winreg.CloseKey(k)
        except: pass

def _ai_cover(title, subtitle):
    import requests
    prompt = "Abstract geometric technology background, dark blue gradient with green accents, clean minimalist design, NO text NO words"
    print("  🎨 AI 生成封面...")
    for _ in range(3):
        try:
            r = requests.get(f"https://image.pollinations.ai/prompt/{quote(prompt)}",
                params={"width": 900, "height": 500, "nologo": "true", "model": "flux"},
                timeout=30, proxies=_detect_proxy())
            if r.status_code == 200 and len(r.content) >= 1000:
                return _overlay_text(r.content, title, subtitle)
        except: pass
        __import__("time").sleep(3)

def _text_cover(title, subtitle):
    try:
        from PIL import Image, ImageDraw, ImageFont; import textwrap
    except ImportError: return b""
    W, H = 900, 500; img = Image.new("RGB", (W, H), "#1a1a2e"); draw = ImageDraw.Draw(img)
    for y in range(H): draw.line([(0, y), (W, y)], fill=(26 + int(34 * y / H), 26 + int(34 * y / H), 46 + int(74 * y / H)))
    draw.rectangle([60, 200, 80, 300], fill="#07c160"); draw.rectangle([840, 180, 860, 320], fill="#07c160")
    draw.line([(100, 250), (800, 250)], fill="#07c160", width=1)
    fp = next((p for p in _FONTS if Path(p).exists()), None)
    try: ft = ImageFont.truetype(fp, 42) if fp else ImageFont.load_default(); fs = ImageFont.truetype(fp, 24) if fp else ImageFont.load_default()
    except: ft = fs = ImageFont.load_default()
    for i, line in enumerate(textwrap.wrap(title, width=16)):
        b = draw.textbbox((0, 0), line, ft); draw.text(((W - (b[2] - b[0])) / 2, 140 + i * 55), line, fill="#fff", font=ft)
    if subtitle:
        b = draw.textbbox((0, 0), subtitle, fs); draw.text(((W - (b[2] - b[0])) / 2, 160 + len(textwrap.wrap(title, 16)) * 55), subtitle, fill="#a0ffc0", font=fs)
    draw.text((W - 220, H - 50), "LocalTrend", fill="#ffffff40", font=fs)
    buf = io.BytesIO(); img.save(buf, format="PNG"); return buf.getvalue()

def _overlay_text(img_data, title, subtitle):
    try: from PIL import Image, ImageDraw, ImageFont; import textwrap
    except ImportError: return img_data
    img = Image.open(io.BytesIO(img_data)).convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 100)); img = Image.alpha_composite(img, overlay).convert("RGB")
    W, H = img.size; draw = ImageDraw.Draw(img)
    fp = next((p for p in _FONTS if Path(p).exists()), None)
    try: ft = ImageFont.truetype(fp, 40) if fp else ImageFont.load_default(); fs = ImageFont.truetype(fp, 22) if fp else ImageFont.load_default()
    except: ft = fs = ImageFont.load_default()
    wrapped = textwrap.wrap(title, width=18); y = H // 2 - len(wrapped) * 25
    for line in wrapped:
        b = draw.textbbox((0, 0), line, ft); draw.text(((W - (b[2] - b[0])) / 2, y), line, fill="#fff", font=ft, stroke_width=2, stroke_fill="#000"); y += 48
    if subtitle:
        b = draw.textbbox((0, 0), subtitle, fs); draw.text(((W - (b[2] - b[0])) / 2, y + 10), subtitle, fill="#a0ffc0", font=fs, stroke_width=1, stroke_fill="#000")
    buf = io.BytesIO(); img.save(buf, format="PNG"); return buf.getvalue()
