"""教程撰写器：逐章生成教科书级教程内容"""

import re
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
- 使用中文撰写教程内容

## ⚠️ 反重复规则（极其重要）
- 读者已经按照顺序学完了前面所有章节！绝对不要重复前面章节已经详细讲解过的概念！
- 如果本章需要引用前面章节的知识，只需简要提及 + 标注"详见第X章"，不要重新解释
- 尽量避免重复，不要有过多和之前的章节重复的内容
- 本章是教程的新内容，专注本章独有的知识点"""


async def generate_chapter(index: dict, chapter: dict):
    """
    逐章生成教程内容。
    异步生成器，yield 文本片段用于 SSE 流式推送。
    完成后写入本地文件。
    """
    from server.storage import save_chapter, load_chapter

    ui = index["user_input"]
    topic = ui.get("topic", "")
    chapter_num = index["chapters"].index(chapter) + 1
    chapter_title = chapter["title"]

    # 生成搜索关键词
    search_queries = await _gen_search_queries(topic, chapter_title)

    # 搜索并抓取资料
    sources = []
    for query in search_queries:
        try:
            results = await search_and_fetch(query, max_results=2)
            sources.extend(results)
        except Exception:
            pass
    sources = sources[:5]

    sources_text = ""
    if sources:
        sources_text = "\n\n---\n\n".join(
            f"来源：{s['title']}\nURL：{s['url']}\n内容摘要：{s['content'][:2000]}"
            for s in sources
        )

    # 构建前面章节的已学内容摘要
    previous_context = _build_previous_context(index, chapter)

    prev_title = _get_prev_chapter_title(index, chapter)
    next_title = _get_next_chapter_title(index, chapter)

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
- 前序章节：{prev_title or '无（这是第一章）'}
- 后续章节：{next_title or '无（这是最后一章）'}

{previous_context}

## 本章信息
- 标题：{chapter_title}
- 章节编号：第 {chapter_num} 章

## 参考资料（请在写作时引用这些来源中的知识）

{sources_text}

请直接输出本章教程的完整 Markdown 内容，从 "# 第{chapter_num}章：{chapter_title}" 开始。"""

    content_parts = []
    async for chunk in stream_chat(
        [{"role": "user", "content": user_prompt}],
        system=system,
    ):
        content_parts.append(chunk)
        yield chunk

    full_content = "".join(content_parts)
    save_chapter(index["id"], chapter["file"], full_content)


def _build_previous_context(index: dict, chapter: dict) -> str:
    """构建前面章节的已学内容摘要，帮助 LLM 避免重复"""
    from server.storage import load_chapter

    chapters = index["chapters"]
    current_idx = chapters.index(chapter)
    if current_idx == 0:
        return ""

    summaries = []
    for i, ch in enumerate(chapters[:current_idx]):
        if ch.get("status") != "completed":
            continue
        content = load_chapter(index["id"], ch["file"])
        if not content:
            summaries.append(f"- 第{i+1}章《{ch['title']}》：内容待提取")
            continue
        # 提取"本章小结"部分
        summary = _extract_section(content, "本章小结")
        if not summary:
            # fallback: 取开头 300 字
            summary = content[:300].replace("#", "").strip()
        summaries.append(f"### 第{i+1}章《{ch['title']}》已学内容：\n{summary}")

    if not summaries:
        return ""

    return "## ⚠️ 读者已学内容（不要重复以下知识点！）\n\n" + "\n\n".join(summaries)


def _extract_section(content: str, section_name: str) -> str:
    """从 Markdown 中提取指定章节的内容，从 ## section_name 到下一个同级 ## 标题"""
    pattern = rf'^##\s+{re.escape(section_name)}\s*$'
    lines = content.split("\n")
    start = -1
    for i, line in enumerate(lines):
        if re.match(pattern, line.strip()):
            start = i + 1
            break
    if start < 0:
        return ""
    # 收集直到遇到下一个同级 ## 标题
    result = []
    for line in lines[start:]:
        if re.match(r'^##\s+\S', line.strip()):
            break  # 下一个同级标题，停止
        result.append(line)
    text = "\n".join(result).strip()
    if len(text) > 500:
        text = text[:500] + "..."
    return text


async def _gen_search_queries(topic: str, chapter_title: str) -> list[str]:
    """生成针对本章的搜索关键词"""
    resp = await chat(
        [{"role": "user", "content": f"为撰写关于 '{topic}' 的章节 '{chapter_title}' 生成 3 个英文搜索关键词，每行一个，只输出关键词。"}],
    )
    lines = [line.strip().lstrip("0123456789. -") for line in resp.strip().split("\n") if line.strip()]
    return lines[:3]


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
