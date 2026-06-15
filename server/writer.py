"""教程撰写器：逐章生成教科书级教程内容"""

import re
from server.llm import chat, stream_chat
from server.search import search_and_fetch


WRITER_SYSTEM = """你是一位资深编程教育作家，正在撰写一本连贯的教科书。读者从第1章开始，按顺序学完了前面的所有内容。

每一章只教一个明确的新知识点。你不需要担心读者"还不会什么"——前面的章节已经教过了。

## 核心原则
- 读者已经学会了前面所有章节的内容。你能引用、能基于它们扩展，但绝不能重新解释
- 引用前面的概念时只说"详见第X章"，不展开
- 代码示例假定读者已掌握前面章节的语法和模式，直接写，不需要重复基础
- "扩展"部分在当前章范围内加深，不预告后面章节的内容——那是后面章节的工作
- 每章的内容要做到非常细节，讲解越详细越好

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

### 扩展：[在本章范围内逐步加复杂度——不要预告后面章节的内容]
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
- 用户开发工具状态是 {dev_tools}
- 用户偏好 {learning_style}
- 用户想做 {project_idea}，如果章节内容相关，用这个项目做示例
- 根据每天 {hours_per_day} 小时的学习时间控制每章篇幅
- 使用中文撰写教程内容"""


async def generate_chapter(index: dict, chapter: dict):
    """逐章生成教程内容。异步生成器，yield 文本片段用于 SSE 流式推送。"""
    from server.storage import save_chapter

    ui = index["user_input"]
    topic = ui.get("topic", "")
    chapter_num = index["chapters"].index(chapter) + 1
    chapter_title = chapter["title"]

    # 搜索资料
    search_queries = await _gen_search_queries(topic, chapter_title)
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

    # 构建前序章节的详细上下文（禁用清单 + 能力描述 + 小结）
    previous_context = _build_previous_context(index, chapter)

    # 构建后续章节清单（告诉 LLM 不要碰这些内容）
    future_context = _build_future_scope(index, chapter)

    system = WRITER_SYSTEM.format(
        os=ui.get("os", "Unknown"),
        dev_tools=ui.get("dev_tools", "未知"),
        learning_style=ui.get("learning_style", "follow_along"),
        project_idea=ui.get("project_idea", "无"),
        hours_per_day=ui.get("hours_per_day", 1),
    )

    user_prompt = f"""请撰写第 {chapter_num} 章。

## 教程信息
- 主题：{topic}
- 总章节数：{len(index['chapters'])}

{previous_context}

{future_context}

## 本章信息
- 标题：{chapter_title}
- 编号：第 {chapter_num} 章

## 参考资料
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
    """
    构建前序章节的完整上下文，包含三部分：
    1. 已学概念禁用清单（告诉 LLM 不要重新解释什么）
    2. 读者当前能力描述（读者已经能做什么）
    3. 各章小结摘要
    """
    from server.storage import load_chapter

    chapters = index["chapters"]
    current_idx = chapters.index(chapter)
    if current_idx == 0:
        return ""

    all_terms = []       # 所有已学关键术语
    all_summaries = []   # 各章小结
    capability = []      # 能力描述

    for i, ch in enumerate(chapters[:current_idx]):
        if ch.get("status") != "completed":
            continue
        content = load_chapter(index["id"], ch["file"])
        if not content:
            continue

        # 提取关键术语
        terms = _extract_terms(content)
        all_terms.extend(terms)

        # 提取本章小结
        summary = _extract_section(content, "本章小结")
        if summary:
            all_summaries.append(f"第{i+1}章《{ch['title']}》小结：{summary}")
        else:
            all_summaries.append(f"第{i+1}章《{ch['title']}》：已完成")

        # 提取本章目标（作为读者已有能力）
        objectives = _extract_section(content, "本章目标")
        if objectives:
            capability.append(f"- {objectives[:200]}")

    if not all_terms:
        return ""

    # 去重
    unique_terms = list(dict.fromkeys(all_terms))
    term_list = "、".join(unique_terms[:30])

    parts = []
    # ① 禁用清单
    parts.append(f"""## ⚠️ 读者已掌握以下概念（绝对不要重新解释！）

读者已经学过：{term_list}

规则：
- 这些概念只需简要提及并标注"详见第X章"，不要重新解释
- 如果本章必须用到某个已学概念，直接使用即可，不要从头介绍
- 你的工作是教【新知识】，不是复习""")

    # ② 能力描述
    if capability:
        ability_text = "\n".join(capability[:5])
        parts.append(f"""## 📋 读者的当前水平

{ability_text}

请基于此水平撰写本章，不要低估读者""")

    # ③ 各章小结（最多传最近 3 章）
    if all_summaries:
        recent = all_summaries[-3:]
        parts.append("## 📖 前序章节内容回顾\n\n" + "\n\n".join(recent))

    return "\n\n".join(parts) + "\n"


def _build_future_scope(index: dict, chapter: dict) -> str:
    """构建后续章节清单，明确告知 LLM 不要讲这些内容"""
    chapters = index["chapters"]
    current_idx = chapters.index(chapter)
    future = chapters[current_idx + 1:]

    if not future:
        return "## 📌 这是教程的最后一章，请做总结性结尾\n"

    future_titles = [f"第{current_idx+2+i}章《{ch['title']}》" for i, ch in enumerate(future[:5])]
    future_list = "、".join(future_titles)

    return f"""## 🚫 范围限制

后续章节将专门讲授：{future_list}

规则：
- 你的"扩展"部分和代码示例必须严格在本章主题范围内
- 不要预告、不要提前演示、不要简要介绍后续章节的知识点
- 如果你发现本章知识点和后续章节有交叉，只讲本章负责的部分
- 可以在"下章预告"中简要提及下一章，但不要展开"""


def _extract_terms(content: str) -> list[str]:
    """从章节内容的关键术语表中提取术语列表"""
    table_pattern = r'\| (.+?) \| .+? \|'
    in_table = False
    terms = []
    for line in content.split("\n"):
        stripped = line.strip()
        if stripped.startswith("| 术语"):
            in_table = True
            continue
        if in_table:
            if stripped.startswith("|---"):
                continue
            if stripped.startswith("|") and "|" in stripped[1:]:
                m = re.match(table_pattern, stripped)
                if m:
                    term = m.group(1).strip()
                    if term and term != "术语":
                        terms.append(term)
            else:
                in_table = False
    return terms


def _extract_section(content: str, section_name: str) -> str:
    """从 Markdown 中提取指定章节的内容"""
    pattern = rf'^##\s+{re.escape(section_name)}\s*$'
    lines = content.split("\n")
    start = -1
    for i, line in enumerate(lines):
        if re.match(pattern, line.strip()):
            start = i + 1
            break
    if start < 0:
        return ""
    result = []
    for line in lines[start:]:
        if re.match(r'^##\s+\S', line.strip()):
            break
        result.append(line)
    text = "\n".join(result).strip()
    if len(text) > 500:
        text = text[:500] + "..."
    return text


async def _gen_search_queries(topic: str, chapter_title: str) -> list[str]:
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
