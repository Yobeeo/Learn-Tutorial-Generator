"""大纲生成器：调用 LLM 生成学习大纲"""

import json
from server.llm import chat


PLANNER_SYSTEM = """你是一位资深编程教育专家，擅长设计从零到精通的学习路径。你需要根据用户的信息，设计一个系统化的学习教程大纲。

## 原则
1. 从零基础出发，循序渐进
2. 每章是一个独立的、可在一个学习 session 内完成的知识单元
3. 章节之间有明确的依赖关系，不可跳跃
4. 根据用户的水平调整：零基础多加环境搭建章节，有经验的快速跳过基础
5. 根据用户目标倒推需要的知识点，不堆砌无关内容
6. 根据用户每天可用时间调整每章覆盖范围
7. 用户偏好"先理解原理"则每章先讲概念再写代码；偏好"先跑起来"则先给代码再解释

## 输出格式
严格输出 JSON 数组，只包含章节标题字符串（不要序号，序号会自动添加）。例如：
["什么是 Python 以及为什么选择它", "安装 Python 和配置开发环境", "第一个程序：Hello World", ...]

## 章节数量
- 每天学习 < 30 分钟的：10-15 章，每章内容精简
- 每天 30 分钟 - 1 小时：8-12 章
- 每天 1-2 小时：6-10 章
- 每天 > 2 小时：5-8 章，每章内容密集"""


async def generate_outline(index: dict) -> list[str]:
    """
    根据用户输入生成章节标题列表。
    index: tutorials/{id}/index.json 的内容
    返回: ["章节标题1", "章节标题2", ...]
    """
    ui = index["user_input"]
    user_prompt = f"""用户想学：{ui.get('topic', '未知')}
学习原因：{ui.get('why_learning', '未说明')}
当前水平：{ui.get('level', 'beginner')}
学习目标：{ui.get('goal', '掌握基础知识')}
操作系统：{ui.get('os', '未知')}
开发工具状态：{ui.get('dev_tools', 'none')}
每天可用时间：{ui.get('hours_per_day', 1)} 小时
偏好学习方式：{ui.get('learning_style', 'follow_along')}
想做的项目：{ui.get('project_idea', '无')}

请生成学习大纲。只输出 JSON 数组。"""

    resp = await chat(
        [{"role": "user", "content": user_prompt}],
        system=PLANNER_SYSTEM,
    )
    return _parse_outline_response(resp)


def _parse_outline_response(resp: str) -> list[str]:
    """从 LLM 回复中提取 JSON 数组"""
    resp = resp.strip()
    # 处理 markdown code block 包裹
    if resp.startswith("```"):
        lines = resp.split("\n")
        resp = "\n".join(lines[1:]) if len(lines) > 1 else resp
        if resp.endswith("```"):
            resp = resp[:-3]
        resp = resp.strip()
    # 处理 ["json"] 前缀标注
    if resp.lower().startswith("json"):
        resp = resp[4:].strip()
    try:
        return json.loads(resp)
    except json.JSONDecodeError:
        # 尝试从文本中提取 JSON 数组
        start = resp.find("[")
        end = resp.rfind("]")
        if start >= 0 and end > start:
            return json.loads(resp[start:end + 1])
        raise
