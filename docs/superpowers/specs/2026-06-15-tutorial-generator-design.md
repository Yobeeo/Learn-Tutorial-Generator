# 智能学习教程生成器 — 设计文档

> 日期：2026-06-15 | 状态：待审批

## 一、产品概述

基于 AI Agent 的工具，为用户自动生成定制化的系统性编程学习教程。用户只需输入想学的知识、当前水平和学习目标，系统自动完成资料搜集、大纲规划、逐章撰写，生成一个完整的多页分章节文档站式教程。

### 核心原则

- **AI 主导，用户跟随**：初学者不知道什么结构合理，AI 以专家身份直接规划最优学习路径，用户只需跟着学
- **从零到能用**：每章包含知识讲解、代码实战、动手练习、本章小结，杜绝空谈
- **开箱即用**：`pip install -r requirements.txt && uvicorn main:app` 一条命令启动

---

## 二、产品形态

- **Web 应用**，本地部署，个人工具
- 后端：Python FastAPI
- 前端：Jinja2 模板 + HTMX + marked.js
- 面向领域：编程/技术学习（架构上不排斥其他学科）

---

## 三、用户流程

### 阶段 1：需求采集

用户打开首页 `/`，填写表单：

| 字段 | 说明 |
|------|------|
| 想学什么 | 自由文本，如 "Python FastAPI" |
| 当前水平 | 选择：完全零基础 / 有一点编程基础 / 熟悉其他语言 / 有一定经验 |
| 学习目标 | 自由文本，如 "能用 FastAPI 写后端 API 并部署上线" |
| 每天可用时间 | 选择：不到30分钟 / 30分钟-1小时 / 1-2小时 / 2小时以上 |

提交后跳转到 `/tutorial/{id}`，系统开始自动生成。

### 阶段 2：自动规划

LLM 分析用户输入，生成章节大纲并展示给用户（只展示，用户不需要审核或修改）。然后直接开始生成第一章。

### 阶段 3：逐章生成 & 阅读

系统逐章生成教程内容，每章完成后自动出现在左侧导航中。用户每章生成完毕即可阅读，无需等待全部完成。

每章包含四部分：
1. **知识讲解**：简明扼要讲清楚概念和原理
2. **代码实战**：可运行的代码示例，有注释
3. **动手练习**：3-4 个递进式练习题（含一个挑战题）
4. **本章小结**：关键知识点回顾

---

## 四、整体架构

```
用户浏览器 ←→ FastAPI (serve 页面 + API)
                  ├── LLM 抽象层 (Anthropic / DeepSeek / OpenAI / 自定义)
                  ├── 搜索服务 (DuckDuckGo + 网页抓取)
                  └── 教程存储 (本地 Markdown + JSON 索引)
```

- 单进程应用，无数据库依赖
- 无外部服务依赖（DuckDuckGo 免费无需 Key）
- `.env` 文件配置 LLM 连接信息

---

## 五、LLM 抽象层

### 接口定义

统一封装为两个接口：
- `chat(messages, tools?)` → 非流式调用
- `stream_chat(messages)` → 流式调用，返回生成器

### 支持的后端

| 后端 | SDK | 说明 |
|------|-----|------|
| Anthropic | `anthropic` | 原生 SDK，支持服务端工具 |
| DeepSeek | `openai` | 兼容 OpenAI 接口格式 |
| OpenAI | `openai` | 原生 |
| 自定义兼容 API | `openai` | 任何兼容 OpenAI Chat Completions 格式的 API |

### 环境变量

```ini
LLM_PROVIDER=deepseek           # anthropic | deepseek | openai | custom
LLM_API_KEY=sk-xxxxx
LLM_BASE_URL=https://api.deepseek.com   # 非 Anthropic 时需填
LLM_MODEL=deepseek-chat                  # 非 Anthropic 时需填
```

---

## 六、搜索服务

### 设计决策

**不使用 Anthropic 服务端 web_search/web_fetch 工具**，原因：
- Anthropic 服务器在美国，GFW 阻断导致无法访问中文网站（已验证：百度不可达）
- 国内用户使用 DeepSeek 等替代 API 时，Anthropic 服务端工具完全不可用
- 需要模型无关的搜索引擎

### 实现方案

```
用户提问 → LLM 生成搜索关键词 → DuckDuckGo 搜索 → 抓取 Top N 网页正文
→ 去重 & 按权威性排序 → 送给 LLM 撰写教程
```

- **搜索引擎**：DuckDuckGo（`duckduckgo_search` 库），免费无需 Key，国内直连
- **网页抓取**：`httpx` + `BeautifulSoup`，提取正文、标题，去除广告/导航等噪声
- **源优先级**：官方文档 > 知名教程站 > 技术博客 > 论坛问答
- **可选升级路径**：用户可配置 Bing API Key 或自建 SearXNG 实例获得更好搜索效果

---

## 七、教程生成流程

### 大纲生成

输入用户信息和搜索到的学习资源，LLM 生成：

```json
{
  "title": "从零学习 FastAPI",
  "chapters": [
    {"title": "什么是 FastAPI 以及为什么选择它"},
    {"title": "环境搭建与第一个应用"},
    {"title": "路由与路径参数"},
    ...
  ]
}
```

LLM 根据用户水平和目标自动决定：
- 章节数量（通常 8-15 章）
- 每章深度和范围
- 章节间依赖关系

### 逐章生成

对每一章：
1. LLM 生成针对本章的搜索关键词
2. 搜索 & 抓取 3-5 个相关网页
3. LLM 基于源材料撰写 Markdown 教程（知识讲解 + 代码示例 + 练习题 + 小结）
4. 写入本地文件，更新 `index.json`
5. 通过 SSE 推送通知前端章节已完成

### 流式体验

- 写作过程通过 SSE 实时推到前端，用户看到 AI"正在写"
- `/api/tutorial/{id}/generate` 返回 SSE 事件流
- 事件类型：`chapter_start` | `content_delta` | `chapter_complete` | `all_complete`

---

## 八、数据存储

### 本地文件结构

```
tutorials/
└── learn-fastapi/               ← 每个教程一个目录
    ├── index.json               ← 元数据 + 章节索引 + 进度
    ├── chapter-01-intro.md
    ├── chapter-02-setup.md
    ├── chapter-03-routing.md
    └── ...
```

### index.json 结构

```json
{
  "id": "learn-fastapi",
  "title": "从零学习 FastAPI",
  "created_at": "2026-06-15T10:00:00",
  "user_input": {
    "topic": "FastAPI",
    "level": "beginner",
    "goal": "能用 FastAPI 写后端 API 并部署上线",
    "hours_per_day": 1
  },
  "chapters": [
    {"file": "chapter-01-intro.md", "title": "什么是 FastAPI", "status": "completed"},
    {"file": "chapter-02-setup.md", "title": "环境搭建", "status": "completed"},
    {"file": "chapter-03-routing.md", "title": "路由与路径参数", "status": "generating"}
  ],
  "current_chapter": 3
}
```

### 状态

- `pending`：待生成
- `generating`：生成中（前端显示旋转图标）
- `completed`：已完成（前端显示绿色勾）

### 设计特点

- 无数据库依赖，纯文件系统
- Markdown 可直接用任何编辑器打开
- Git 友好，整个 `tutorials/` 目录可提交
- 断点续传：重启后根据 `index.json` 恢复状态，已完成的不重复生成

---

## 九、界面布局

### 首页 (`/`)

居中表单。输入框 + 选择器，填写学习需求。点击"开始学习"提交。

### 教程阅读页 (`/tutorial/{id}`)

```
┌──────────────────────────────────────────────────────────┐
│  [首页]  [我的教程]              从零学习 FastAPI        │
├──────────────┬───────────────────────────────────────────┤
│  📖 目录     │  # 第3章：路由与路径参数                    │
│              │                                            │
│  ✅ 第1章    │  ## 本章目标                               │
│  ✅ 第2章    │  ...                                       │
│  🔄 第3章    │  ## 知识讲解                               │
│  ⬜ 第4章    │  ...                                       │
│  ⬜ 第5章    │  ## 代码实战                               │
│  ...         │  ```python                                 │
│              │  ...                                       │
│              │  ```                                       │
│              │                                            │
│              │  ## 动手练习                               │
│              │  1. ...                                    │
│              │  2. ...                                    │
│              │                                            │
│              │  ────────────────────                      │
│              │  ← 上一章       下一章 →                    │
├──────────────┴───────────────────────────────────────────┤
│  生成进度：第3/10章                               30%    │
└──────────────────────────────────────────────────────────┘
```

- 左侧：章节导航，状态图标区分完成/进行中/待生成
- 右侧：Markdown 渲染的教程内容
- 底部：翻页按钮 + 整体进度条
- 移动端：导航折叠为汉堡菜单

### 技术实现

- **Markdown 渲染**：`marked.js` 浏览器端渲染，GFM 语法
- **代码高亮**：`highlight.js`，190+ 语言支持
- **交互**：HTMX 处理局部刷新，SSE 处理流式推送
- **样式**：手写 CSS + CSS 变量，响应式布局

---

## 十、技术选型总表

| 层次 | 选型 | 理由 |
|------|------|------|
| 后端框架 | FastAPI | 异步支持，自动 API 文档，`uvicorn` 一行启动 |
| 前端模板 | Jinja2 | FastAPI 内置，服务端渲染，零构建 |
| 前端交互 | HTMX + 原生 JS | 局部刷新 + SSE，无 Node 生态依赖 |
| Markdown | marked.js | 浏览器端渲染，GFM 支持 |
| 代码高亮 | highlight.js | 语言全，主题多 |
| LLM SDK | anthropic + openai | 两个包覆盖所有主流厂商 |
| 搜索 | duckduckgo_search | 免费、无 Key、国内可达 |
| 网页抓取 | httpx + BeautifulSoup | 异步高性能 + 成熟 HTML 解析 |
| 存储 | 文件系统 (MD + JSON) | 零依赖，可读，Git 友好 |

### 项目文件结构

```
learn-tutorial-generator/
├── main.py              ← FastAPI 入口，路由注册
├── config.py            ← .env 配置读取
├── requirements.txt     ← 依赖声明
├── .env.example         ← 配置模板（上传 GitHub）
├── README.md
├── server/
│   ├── __init__.py
│   ├── llm.py           ← LLM 抽象层 + 流式
│   ├── search.py        ← DuckDuckGo 搜索 + 抓取
│   ├── planner.py       ← 学习大纲生成
│   ├── writer.py        ← 逐章教程撰写
│   └── storage.py       ← 文件读写
├── templates/
│   ├── base.html        ← 公共布局
│   ├── index.html       ← 首页
│   └── tutorial.html    ← 教程阅读页
├── static/
│   ├── style.css
│   └── app.js
└── tutorials/           ← 生成的教程（gitignore）
```

共约 **10 个核心 Python 文件 + 3 个模板 + 少量前端代码**。

---

## 十一、非功能需求

- **部署**：一行命令启动，无数据库/外部服务依赖
- **断点续传**：重启后继续未完成的生成任务
- **离线阅读**：已生成的教程是纯 Markdown 文件，无需服务也能读
- **可移植**：整个 `tutorials/` 目录可复制到其他设备
- **扩展性**：搜索层可配置 DuckDuckGo / Bing API / SearXNG；LLM 层可添加新 Provider

---

## 十二、不在本期范围

- 多用户支持
- 用户登录/注册
- 云端部署
- 视频/音频内容
- 实时协作
- 学习进度统计和数据分析
- Anki/闪卡导出
