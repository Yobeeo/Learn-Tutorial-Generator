# Learn Tutorial Generator

> AI-powered tutorial generator — input what you want to learn, get a textbook-quality, personalized multi-chapter tutorial with analogies, code, exercises, and auto-review.

<br>

[中文](#learn-tutorial-generator) | [English](#english)

---

## 中文

基于 AI 的智能学习教程生成器。输入你想学的知识，AI 自动搜索资料并生成教科书级的进阶教程。

### 功能特性

- **📚 交互式生成** — 对话采集你的学习需求、水平、目标，定制专属教程
- **🔍 联网搜索** — 自动搜索官方文档、知名教程、技术博客作为知识来源
- **📝 教科书级质量** — 每章包含生活类比 → 原理推导 → 代码实战 → 练习 → 小结
- **👀 本地阅读** — 内置 Web 阅读器，浏览器查看已生成的 Markdown 教程
- **📋 质量审查** — 10 维度自动审查（代码可运行性、跨章引用、难度曲线、内容重复、个性化、结构完整性、知识讲解深度、类比质量、练习质量、语言难度），总分 /55
- **🔄 反馈闭环** — 审查发现的模式问题自动写入 memory，下次生成教程时自动加载改进建议
- **📡 一键发布** — 支持发布到博客园、微信公众号

### 快速开始

#### 1. 环境准备

需要 Python 3.11+。

```bash
git clone https://github.com/Yobeeo/Learn-Tutorial-Generator.git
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

#### 2. 配置环境变量

```bash
cp .env.example .env
# 编辑 .env（可选——默认值通常够用）
```

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `TUTORIALS_DIR` | 教程文件存放路径 | `./tutorials` |
| `HOST` | Web 服务器监听地址 | `127.0.0.1` |
| `PORT` | Web 服务器端口 | `8000` |

> **注意：** 教程的生成由 Claude Code 的 `/learn` 技能在对话中完成，使用 Claude 自身的 API——本项目的 Python 服务器**不需要**配置 LLM API Key，它只是一个本地 Markdown 阅读器。

#### 3. 生成教程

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

#### 4. 审查教程质量

```
/learn-review
```

按 10 个维度打分（总分 /55），输出问题清单和修复建议。审查发现的模式问题自动写入 memory，下次生成教程时自动加载改进建议。可选择自动修复发现的问题。

#### 5. 本地阅读

```bash
python main.py
# 浏览器打开 http://localhost:8000
```

首页列出所有已生成的教程，点击进入逐章阅读。

#### 6. 发布到博客平台（可选）

##### 博客园（本地直接使用）

博客园使用 MetaWeblog API，本地直连即可，无需额外部署。

```bash
# 预览（不真正发布，生成 HTML 到本地）
python tools/platform-publisher/publisher.py <教程目录名> --dry-run -p cnblogs

# 正式发布（逐章发布）
python tools/platform-publisher/publisher.py <教程目录名> -p cnblogs

# 只发布某一章（如第 3 章）
python tools/platform-publisher/publisher.py <教程目录名> -p cnblogs -c 3

# 列出已生成的教程
python tools/platform-publisher/publisher.py --list
```

配置凭证到 `tools/platform-publisher/.env`：

| 变量 | 说明 |
|------|------|
| `CNBLOGS_BLOGNAME` | 博客园用户名 |
| `CNBLOGS_USERNAME` | 登录名 |
| `CNBLOGS_TOKEN` | MetaWeblog 令牌（在博客园后台 → 管理 → 启用 MetaWeblog API 后获取） |

##### 微信公众号（需要部署代理服务器）

微信公众号 API 要求请求来源 IP 在白名单中。如果你是在本地开发机（动态 IP）上调用，无法直接通过验证。

**解决方案：部署一台固定 IP 的云服务器作为代理中转。**

###### 方案 A：本地直连（适合有固定 IP 的情况）

如果你的网络有固定公网 IP 并已加入公众号白名单，可以直接本地发布：

```bash
python tools/platform-publisher/publisher.py <教程目录名> -p wechat
```

配置凭证到 `tools/platform-publisher/.env`：

| 变量 | 说明 |
|------|------|
| `WECHAT_APPID` | 公众号 AppID |
| `WECHAT_APPSECRET` | 公众号 AppSecret |

###### 方案 B：代理服务器（推荐）

在云服务器上部署代理服务器，本地通过它转发微信 API 请求。

**1. 部署代理服务器**

```bash
# 克隆项目（只需 publish-server 目录即可）
cd tools/publish-server

# 安装依赖
pip install -r requirements.txt

# 配置 API 密钥
cp .env.example .env
# 编辑 .env，设置 PUBLISH_API_KEY（自定义随机字符串）

# 启动
uvicorn server:app --host 0.0.0.0 --port 8000
```

也可以 Docker 部署：

```bash
docker compose up -d
```

**2. 本地通过代理发布**

```bash
python tools/platform-publisher/publisher.py <教程目录名> \
  -p wechat \
  --send-to http://你的服务器IP:8000 \
  --api-key 你设置的PUBLISH_API_KEY
```

**代理服务器文件说明：**

| 文件 | 说明 |
|------|------|
| `server.py` | 纯转发代理，不理解业务，只负责把微信 API 请求转发出去 |
| `requirements.txt` | 依赖（fastapi + uvicorn + requests） |
| `Dockerfile` | Docker 镜像构建文件 |
| `docker-compose.yml` | Docker Compose 配置 |
| `nginx.conf` | Nginx 反向代理配置（可选） |
| `setup-certs.sh` | SSL 证书安装脚本（可选） |

> **安全提示：** 代理服务器通过 `X-API-Key` 头鉴权，建议在生产环境中配置 HTTPS + 防火墙，仅允许你的开发机器 IP 访问。

### 项目结构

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

---

## English

An AI-powered tutorial generator. Input what you want to learn, and get a textbook-quality, personalized multi-chapter tutorial complete with analogies, runnable code, exercises, and automatic quality review.

### Features

- **📚 Interactive Generation** — Conversational intake of your learning goals, skill level, and environment to build a tailored tutorial
- **🔍 Web Search** — Automatically searches official docs, top tutorials, and tech blogs as knowledge sources
- **📝 Textbook-Quality Structure** — Each chapter follows: analogy → principle → code walkthrough → exercises → summary
- **👀 Local Reader** — Built-in web reader with table of contents, Markdown rendering, and syntax highlighting
- **📋 Auto Review** — 10-dimension quality scoring (code executability, cross-chapter references, difficulty curve, content duplication, personalization, structural integrity, knowledge depth, analogy quality, exercise quality, language match), max /55
- **🔄 Feedback Loop** — Pattern issues discovered during review are auto-written to memory and auto-loaded by the next tutorial generation
- **📡 One-Click Publish** — Publish to CNBlog or WeChat Official Account with one command

### Quick Start

#### 1. Setup

Requires Python 3.11+.

```bash
git clone https://github.com/Yobeeo/Learn-Tutorial-Generator.git
cd lesson

# Create virtual environment
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

#### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env (optional — defaults usually work fine)
```

| Variable | Description | Default |
|----------|-------------|---------|
| `TUTORIALS_DIR` | Tutorial output directory | `./tutorials` |
| `HOST` | Web server listen address | `127.0.0.1` |
| `PORT` | Web server port | `8000` |

> **Note:** Tutorial generation happens inside Claude Code via the `/learn` skill using Claude's own API — this Python server **does not** need an LLM API key. It's a local Markdown reader.

#### 3. Generate a Tutorial

Run in Claude Code:

```
/learn
```

Answer 7 questions (what to learn, why, your level, goals, environment, time, project ideas). The AI will:

1. Search for high-quality learning materials
2. Build a structured knowledge checklist
3. Design a chapter outline → **you can adjust order, add/remove chapters here**
4. Write chapters one by one, saving to `tutorials/{topic}/chapter-XX-xxx.md`

After generation completes, you'll be prompted to run a quality review.

#### 4. Review Tutorial Quality

```
/learn-review
```

Scores across 10 dimensions (max /55), outputs a problem list with fix suggestions. Pattern issues are auto-saved to memory for the next tutorial generation. Auto-fix is available.

#### 5. Read Locally

```bash
python main.py
# Open http://localhost:8000 in your browser
```

The homepage lists all generated tutorials. Click to read chapter by chapter.

#### 6. Publish to Blogs (Optional)

##### CNBlog (Local, no extra deployment needed)

CNBlog uses the MetaWeblog API — connect locally directly.

```bash
# Preview (generates HTML locally, doesn't publish)
python tools/platform-publisher/publisher.py <tutorial-dir> --dry-run -p cnblogs

# Publish all chapters
python tools/platform-publisher/publisher.py <tutorial-dir> -p cnblogs

# Publish a single chapter (e.g. chapter 3)
python tools/platform-publisher/publisher.py <tutorial-dir> -p cnblogs -c 3

# List available tutorials
python tools/platform-publisher/publisher.py --list
```

Configure credentials in `tools/platform-publisher/.env`:

| Variable | Description |
|----------|-------------|
| `CNBLOGS_BLOGNAME` | CNBlog username |
| `CNBLOGS_USERNAME` | Login name |
| `CNBLOGS_TOKEN` | MetaWeblog token (get it from CNBlog dashboard → Settings → Enable MetaWeblog API) |

##### WeChat Official Account (Proxy server required)

WeChat's API requires the request source IP to be in a whitelist. If you're publishing from a local machine with a dynamic IP, you can't pass verification directly.

**Solution: Deploy a proxy server on a cloud instance with a fixed IP.**

###### Option A: Direct Local Publishing

If your network has a fixed public IP already whitelisted in WeChat:

```bash
python tools/platform-publisher/publisher.py <tutorial-dir> -p wechat
```

Configure credentials in `tools/platform-publisher/.env`:

| Variable | Description |
|----------|-------------|
| `WECHAT_APPID` | WeChat App ID |
| `WECHAT_APPSECRET` | WeChat App Secret |

###### Option B: Proxy Server (Recommended)

Deploy a proxy server on a cloud instance, and route WeChat API requests through it.

**1. Deploy the proxy server**

```bash
cd tools/publish-server

# Install dependencies
pip install -r requirements.txt

# Configure API key
cp .env.example .env
# Edit .env, set PUBLISH_API_KEY (custom random string)

# Start
uvicorn server:app --host 0.0.0.0 --port 8000
```

Or with Docker:

```bash
docker compose up -d
```

**2. Publish locally through the proxy**

```bash
python tools/platform-publisher/publisher.py <tutorial-dir> \
  -p wechat \
  --send-to http://your-server-ip:8000 \
  --api-key your-PUBLISH_API_KEY
```

**Proxy server files:**

| File | Description |
|------|-------------|
| `server.py` | Pure HTTP forwarder — doesn't understand business logic, just relays WeChat API requests |
| `requirements.txt` | Dependencies (fastapi + uvicorn + requests) |
| `Dockerfile` | Docker image build file |
| `docker-compose.yml` | Docker Compose configuration |
| `nginx.conf` | Nginx reverse proxy config (optional) |
| `setup-certs.sh` | SSL certificate installation script (optional) |

> **Security note:** The proxy server uses `X-API-Key` header for authentication. In production, configure HTTPS + firewall to allow only your dev machine's IP.

### Project Structure

```
lesson/
├── main.py                  # Web reader entry
├── server/storage.py        # Tutorial storage & indexing
├── templates/               # Jinja2 frontend templates
├── static/                  # CSS / JS static files
├── tutorials/               # Generated tutorials (gitignored)
├── tools/
│   ├── platform-publisher/  # Cross-platform publisher
│   └── publish-server/      # WeChat proxy server
├── .claude/skills/
│   ├── learn/               # Tutorial generation skill
│   ├── learn-review/        # Quality review skill
│   └── _shared/             # Shared resources (chapter template, user levels, schema)
└── memory/                  # Project memory files
```
