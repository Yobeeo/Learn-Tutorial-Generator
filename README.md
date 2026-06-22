# Learn Tutorial Generator

基于 AI 的智能学习教程生成器。输入你想学的知识，AI 自动搜索资料并生成教科书级的进阶教程。

## 功能特性

- **📚 交互式生成** — 对话采集你的学习需求、水平、目标，定制专属教程
- **🔍 联网搜索** — 自动搜索官方文档、知名教程、技术博客作为知识来源
- **📝 教科书级质量** — 每章包含生活类比 → 原理推导 → 代码实战 → 练习 → 小结
- **👀 本地阅读** — 内置 Web 阅读器，浏览器查看已生成的 Markdown 教程
- **📋 质量审查** — 8 维度自动审查（代码可运行性、难度曲线、内容重复等）
- **📡 一键发布** — 支持发布到博客园、微信公众号

## 快速开始

### 1. 环境准备

需要 Python 3.11+。

```bash
git clone <repo-url>
cd lesson

# 创建虚拟环境
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
```

### 2. 配置 API Key

```bash
cp .env.example .env
# 编辑 .env，填入你的 LLM API Key
```

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `LLM_PROVIDER` | LLM 服务商：`anthropic` / `deepseek` / `openai` / `custom` | `anthropic` |
| `LLM_API_KEY` | API 密钥 | — |
| `LLM_BASE_URL` | API 地址（非 Anthropic 时必填） | — |
| `LLM_MODEL` | 模型名称（非 Anthropic 时必填） | — |

支持任意兼容 OpenAI Chat Completions 格式的 API。

### 3. 生成教程

在 Claude Code 中运行：

```
/learn
```

跟随对话回答 7 个问题（学什么、为什么、水平、目标、环境、时间、项目想法），AI 会：

1. 搜索高质量学习资料
2. 列出知识清单
3. 设计章节大纲 → **在这里你可以调整顺序、增删章节**
4. 逐章撰写，每章写入 `tutorials/{主题}/chapter-XX-xxx.md`

教程生成完毕后，系统会提示运行审查。

### 4. 审查教程质量

```
/learn-review
```

按 8 个维度打分（总分 /55），输出问题清单和修复建议。可选择自动修复发现的问题。

### 5. 本地阅读

```bash
python main.py
# 浏览器打开 http://localhost:8000
```

首页列出所有已生成的教程，点击进入逐章阅读。

### 6. 发布到博客平台（可选）

发布到博客园或微信公众号，详见[发布工具说明](tools/platform-publisher/README.md)。

```bash
# 预览
python tools/platform-publisher/publisher.py <教程目录名> --dry-run

# 正式发布
python tools/platform-publisher/publisher.py <教程目录名> -p cnblogs,wechat

# 单章测试
python tools/platform-publisher/publisher.py <教程目录名> -p cnblogs -c 1
```

发布前需在 `.env` 中配置对应平台的 API 凭证：

| 变量 | 平台 | 说明 |
|------|------|------|
| `CNBLOGS_BLOGNAME` | 博客园 | 博客园用户名 |
| `CNBLOGS_USERNAME` | 博客园 | 登录名 |
| `CNBLOGS_TOKEN` | 博客园 | MetaWeblog 令牌 |
| `WECHAT_APPID` | 微信公众号 | 公众号 AppID |
| `WECHAT_APPSECRET` | 微信公众号 | 公众号 AppSecret |

> 微信公众号需要固定 IP 白名单。详见 `tools/publish-server/` 中的代理服务器方案。

## 项目结构

```
lesson/
├── main.py                  # Web 阅读器入口
├── server/storage.py        # 教程存储与索引
├── templates/               # Jinja2 前端模板
├── static/                  # CSS / JS 静态文件
├── tutorials/               # 生成的教程（gitignore）
├── tools/
│   ├── platform-publisher/  # 跨平台发布工具
│   └── publish-server/      # 微信代理服务器
├── .claude/skills/
│   ├── learn/               # 教程生成技能
│   └── learn-review/        # 教程质量审查技能
└── memory/                  # 项目记忆文件
```
