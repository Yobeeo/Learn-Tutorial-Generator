"""跨平台教程一键发布工具 — 博客园 / 微信公众号"""
import os, sys, re, json, argparse
from pathlib import Path

if sys.platform == "win32":
    try: sys.stdout.reconfigure(encoding="utf-8")
    except: pass

PACKAGE_DIR = Path(__file__).resolve().parent
if str(PACKAGE_DIR) not in sys.path: sys.path.insert(0, str(PACKAGE_DIR))
PROJECT_ROOT = PACKAGE_DIR.parent.parent
TUTORIALS_DIR = PROJECT_ROOT / "tutorials"

def load_env():
    for p in [PACKAGE_DIR / ".env"]:
        if p.exists():
            for line in open(p, encoding="utf-8"):
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    k, _, v = line.partition("="); os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))
load_env()


def load_tutorial(slug):
    d = TUTORIALS_DIR / slug
    if not d.exists(): raise FileNotFoundError(str(d))
    idx = json.load(open(d / "index.json", encoding="utf-8"))
    chapters = []
    for ch in idx["chapters"]:
        f = d / ch["file"]
        if f.exists() and ch["status"] == "completed":
            chapters.append({"number": len(chapters) + 1, "title": ch["title"], "raw": open(f, encoding="utf-8").read()})
    return {"slug": slug, "title": idx["title"], "chapters": chapters, "total": len(chapters)}


def strip_publish_content(text):
    """去掉不适合发布的小节"""
    lines, skip, skip_sections = [], False, ["## 前置知识检查", "## 试试看", "## 常见问题", "## 章节练习", "## 下章预告"]
    for line in text.split("\n"):
        if line.strip() in skip_sections: skip = True; continue
        elif line.startswith("## ") and line.strip() not in skip_sections: skip = False
        if not skip: lines.append(line)
    return "\n".join(lines)


def fix_links(text):
    return re.sub(r"\[(.+?)\]\(chapter-0?(\d+)-.+?\.md\)", r"\1（见本系列第\2篇）", text)


def extract_title(ch):
    return re.sub(r"^第\d+章[：:]?\s*", "", ch["title"])


def publish(tutorial, platforms, chapter_num=None, dry_run=False, send_to="", api_key=""):
    from platforms import REGISTRY
    results = {}
    api_key = api_key or os.getenv("PUBLISH_API_KEY", "")
    remote = bool(send_to)

    for pk in platforms:
        cls = REGISTRY.get(pk)
        if not cls: print(f"  ⚠️ 未知平台: {pk}"); continue

        print(f"\n{'='*60}\n📡 平台: {pk.upper()}" + (f" → {send_to}" if remote else "") + f"\n{'='*60}")

        if remote and pk == "cnblogs":
            print("  🏠 本地直连")
            publisher = cls()
        elif remote and pk == "wechat":
            print("  🌐 通过代理发送")
            os.environ["PROXY_URL"] = send_to.rstrip("/")
            os.environ["PROXY_KEY"] = api_key
            publisher = cls()
        elif not remote:
            publisher = cls()
            if not publisher.is_authenticated():
                print(f"  ❌ 未认证，请配置 .env 或使用 --send-to")
                results[pk] = {"status": "not_authenticated"}; continue
            print(f"  ✅ 已认证")
        else:
            results[pk] = {"status": "skipped"}; continue

        platform_results = []
        for ch in tutorial["chapters"]:
            if chapter_num and ch["number"] != chapter_num: continue
            pt = extract_title(ch)
            cleaned = strip_publish_content(ch["raw"]); cleaned = fix_links(cleaned)
            title = pt.replace("——", "-").replace("—", "-")[:30] if pk == "wechat" else f"{pt} — {tutorial['title']} 第{ch['number']}篇"
            print(f"\n  📝 第 {ch['number']}/{tutorial['total']} 章: {pt[:30]}...")

            if dry_run:
                out = TUTORIALS_DIR / tutorial["slug"] / "publish" / pk / f"chapter-{ch['number']:02d}.html"
                out.parent.mkdir(parents=True, exist_ok=True); out.write_text(f"<title>{title}</title>\n{cleaned}", encoding="utf-8")
                print(f"  📄 预览: {out}"); platform_results.append({"chapter": ch["number"], "success": True})
            else:
                result = publisher.publish(title=title, content=cleaned)
                platform_results.append({"chapter": ch["number"], **result})
                if result.get("success"):
                    url = result.get("url", "")
                    print(f"  ✅ 已发布" + (f" → {url}" if url else ""))
                else:
                    print(f"  ❌ 失败: {result.get('error', '未知')[:80]}")

        sc = sum(1 for r in platform_results if r.get("success"))
        results[pk] = {"status": "ok", "total": len(platform_results), "success": sc, "failed": len(platform_results) - sc}

    if not dry_run:
        print(f"\n{'='*60}\n📊 汇总")
        for pk, r in results.items():
            if isinstance(r, dict) and r.get("status") == "ok":
                print(f"  {pk:10s} ✅ {r['success']}/{r['total']} 成功" + (f"  ❌ {r['failed']} 失败" if r.get('failed') else ""))
            else: print(f"  {pk:10s} ⚠️ {r.get('status','')}")
    return results


def main():
    p = argparse.ArgumentParser(description="跨平台教程发布 — 博客园 / 微信公众号")
    p.add_argument("topic", nargs="?", help="教程目录名")
    p.add_argument("-p", "--platforms", default="cnblogs,wechat", help="平台，逗号分隔")
    p.add_argument("-c", "--chapter", type=int, help="只发指定章节")
    p.add_argument("--dry-run", action="store_true", help="预览模式")
    p.add_argument("--list", action="store_true", help="列出可用教程")
    p.add_argument("--send-to", default="", help="代理服务器地址")
    p.add_argument("--api-key", default="", help="服务器 PUBLISH_API_KEY")
    p.add_argument("-y", "--yes", action="store_true", help="跳过确认")
    args = p.parse_args()

    if args.list:
        print("📚 可用教程:\n")
        for d in sorted(TUTORIALS_DIR.iterdir()):
            if d.is_dir() and (d / "index.json").exists():
                idx = json.load(open(d / "index.json", encoding="utf-8"))
                done = sum(1 for c in idx["chapters"] if c["status"] == "completed")
                print(f"  {d.name:20s} | {idx['title'][:40]:40s} | {done}/{len(idx['chapters'])} 章")
        return
    if not args.topic: p.print_help(); return

    tut = load_tutorial(args.topic)
    plats = [x.strip() for x in args.platforms.split(",") if x.strip()]
    disabled = [x.strip() for x in os.getenv("DISABLED_PLATFORMS", "").split(",") if x.strip()]
    if disabled:
        plats = [x for x in plats if x not in disabled]
        print(f"🚫 已禁用: {', '.join(disabled)}")

    chapters_n = tut["total"] if not args.chapter else 1
    if not args.yes and not args.dry_run:
        print(f"\n📋 即将发布: {tut['title']}\n   章节: {chapters_n} 章\n   平台: {', '.join(plats)}")
        if input("\n输入 yes 确认 > ").lower() != "yes": print("已取消"); return

    publish(tut, plats, chapter_num=args.chapter, dry_run=args.dry_run, send_to=args.send_to, api_key=args.api_key)


if __name__ == "__main__":
    main()
