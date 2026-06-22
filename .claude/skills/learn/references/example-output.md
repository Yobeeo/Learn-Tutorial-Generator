# 示例输出参考

> 以下是一个微型完整教程的示例（2 章），展示从 Phase 1 到 Phase 5 各阶段的预期输出格式。不是硬模板，而是帮模型校准「做对了是什么样」。

---

## Phase 1 输出示例：用户画像摘要

```markdown
## ✅ 需求确认

你想学 **Python 爬虫**，目标是**抓取招聘网站数据做岗位分析**来准备跳槽。
你目前是 **Java 后端开发（2 年经验）**，熟悉面向对象和 HTTP 协议，
但没写过 Python。每天有 **1 小时**学习时间，偏好**先看代码再理解原理**。
开发环境是 **Windows + VS Code**，还没装 Python。
教程用**中文**。

总结：有编程底子但需要 Python 语法入门 + 爬虫实战，时间紧凑，
目标明确（招聘数据分析）。我会：
- 第 1 章带你装环境 + Python 速成（对标 Java 语法）
- 第 2 章起直接写爬虫，用你熟悉的 HTTP 概念做锚点
- 最后 2 章围绕你的招聘数据分析项目做实战
```

---

## Phase 2 输出示例：知识清单（写入 index.json 的 knowledge_checklist）

```json
{
  "core_concepts": [
    "HTTP 请求/响应模型",
    "HTML DOM 结构与 CSS 选择器",
    "XPath 表达式",
    "正则表达式在文本抽取中的应用",
    "requests 库的 GET/POST 与 session 管理",
    "BeautifulSoup / lxml 解析器对比",
    "Scrapy 框架的 Spider → Item → Pipeline 流程",
    "异步爬取（asyncio + aiohttp）",
    "反爬机制：User-Agent、IP 代理、验证码、JS 渲染"
  ],
  "patterns": [
    "请求 → 解析 → 存储 三段式爬虫模式",
    "中间件链（下载器中间件 → Spider 中间件）",
    "增量爬取与去重策略（Bloom Filter / Redis Set）"
  ],
  "pitfalls": [
    "requests 默认不自动处理重定向链和 cookie 持久化",
    "BeautifulSoup 的 .select() 返回 list 即使只有一个元素",
    "Scrapy 的 yield item 忘记写导致 Pipeline 收不到数据",
    "异步爬取中忘记 semaphore 会被目标站点封 IP"
  ],
  "deployment": [
    "Scrapy 项目的 deploy 到 Scrapyd",
    "爬虫日志与监控（Sentry / 自定义报警）"
  ],
  "best_practices": [
    "始终设置合理的 User-Agent 和请求间隔",
    "使用 .env 管理敏感配置（API key、数据库密码）",
    "数据存储优先用生成器而非全量加载到内存"
  ]
}
```

---

## Phase 3 输出示例：章节大纲

```markdown
## 📋 教程大纲：Python 爬虫从零到实战

**总章数**：8 章 | **预计总时长**：8-10 小时（每天 1 小时）
**主线项目**：招聘网站岗位数据采集 + 分析工具

| 章 | 标题 | 新增知识 | 里程碑 |
|----|------|---------|--------|
| 1 | Python 速成与环境搭建 | Python 语法 vs Java、pip、虚拟环境 | — |
| 2 | HTTP 与第一个爬虫 | requests、HTTP 状态码、response 对象 | 🎯 第一个爬虫跑通 |
| 3 | HTML 解析与数据提取 | BeautifulSoup、CSS 选择器、XPath | — |
| 4 | 数据存储 | CSV/JSON 写入、SQLite 入门 | — |
| 5 | Scrapy 框架 | Spider、Item、Pipeline | 🎯 工程化爬虫 |
| 6 | 反爬与应对 | User-Agent、代理、请求限速 | — |
| 7 | 实战：招聘数据采集 | 完整爬虫项目（多页、去重、异常处理） | — |
| 8 | 实战：数据分析与可视化 | pandas 基础、matplotlib 图表 | 🎯 完整作品交付 |

> 未覆盖的进阶主题（第 8 章结尾会给出自学路径）：
> - 分布式爬虫（Scrapy-Redis）
> - JS 渲染页面的爬取（Selenium / Playwright）
> - 爬虫合规与 robots.txt 法律边界
```

---

## Phase 4 输出示例：单章片段（第 2 章 代码实战部分）

```markdown
## 代码实战

### 基础版：你的第一个爬虫

```python
import requests  # pip install requests

url = "https://httpbin.org/get"
response = requests.get(url)

print(f"状态码: {response.status_code}")   # 200 表示成功
print(f"响应体前 200 字符: {response.text[:200]}")
```

**逐行解释：**
- `import requests` — requests 是 Python 的 HTTP 客户端库，对标 Java 的 OkHttp
- `requests.get(url)` — 发送 GET 请求，返回 Response 对象（对标 Java 的 HttpResponse）
- `response.status_code` — HTTP 状态码，200=成功，403=被禁，500=服务器错误
- `response.text` — 响应体字符串（requests 自动处理了编码检测）

> ⚠️ 常见坑：`requests.get()` 默认不会抛异常即使返回 404。检查 `response.status_code` 或使用 `response.raise_for_status()` 来主动抛异常。
```

---

## Phase 5 输出示例：index.json 进度状态

```json
{
  "schema_version": "1.0",
  "id": "python-crawler",
  "title": "从零学习 Python 爬虫",
  "language": "zh",
  "created_at": "2026-06-15T10:30:00+08:00",
  "user_profile": {
    "topic": "Python 爬虫",
    "why": "抓取招聘数据做岗位分析，准备跳槽",
    "level": "有开发经验",
    "goal": "独立编写爬虫并做数据分析",
    "os": "Windows",
    "dev_tools": "VS Code（未装 Python）",
    "hours_per_day": "1 小时",
    "learning_style": "先代码后原理",
    "project_idea": "招聘网站岗位数据采集 + 分析",
    "extended": {
      "debug_skill": "会排查常见报错",
      "ai_assistant": "ChatGPT",
      "anchor_tech_stack": "Java 2年",
      "content_language_pref": "中文文档"
    }
  },
  "chapters": [
    { "file": "chapter-01-python-crash-course.md", "title": "Python 速成与环境搭建", "status": "completed" },
    { "file": "chapter-02-first-crawler.md", "title": "HTTP 与第一个爬虫", "status": "writing" },
    { "file": "chapter-03-html-parsing.md", "title": "HTML 解析与数据提取", "status": "pending" }
  ],
  "current_chapter": 1,
  "knowledge_checklist": { "core_concepts": ["..."], "patterns": ["..."], "pitfalls": ["..."], "deployment": ["..."], "best_practices": ["..."] },
  "glossary": [
    {"term": "虚拟环境", "chapter": 1, "definition": "Python 项目的隔离依赖空间，对标 Java 的 classpath 隔离"},
    {"term": "pip", "chapter": 1, "definition": "Python 的包管理器，对标 Maven/Gradle"}
  ],
  "analogies_used": [
    {"domain": "快递分拣", "chapters": [1]}
  ]
}
```

---

## learn-review 输出示例（简略版）

```markdown
## 📋 教程审查报告：Python 爬虫从零到实战

**审查范围**：全教程 8 章 | **目标读者**：有开发经验（Java 2 年）

### 🔴 严重问题
| # | 章节 | 位置 | 问题 | 修复建议 |
|---|------|------|------|---------|
| 1 | 第 2 章 | 代码块 L3 | `requests.get()` 前未 import requests | 在代码块首行添加 `import requests` |

### 📈 统计
| 指标 | 数值 |
|------|------|
| 总代码块数 | 32 |
| 语法正确代码块 | 30/32 |
| 跨章引用错误 | 1 |

### 🏆 评分卡
| 维度 | 原始分 | 加权 |
|------|--------|------|
| 代码可运行性 (×3) | 4 | 12 |
| ... | ... | ... |
| **总分** | | **44/50** |

分数解读：良好，少量修复后可用。
```
