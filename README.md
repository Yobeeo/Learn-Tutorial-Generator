# Learn Tutorial Generator

基于 AI 的智能学习教程生成器。输入你想学的知识，AI 自动搜索资料并生成教科书级的进阶教程。

## 快速开始

1. 克隆项目
2. 安装依赖：`pip install -r requirements.txt`
3. 配置 API Key：复制 `.env.example` 为 `.env`，填入你的 API Key
4. 启动：`python main.py`
5. 浏览器打开 `http://localhost:8000`

## 配置说明

| 变量 | 说明 | 默认值 |
|------|------|--------|
| LLM_PROVIDER | LLM 服务商：anthropic / deepseek / openai / custom | anthropic |
| LLM_API_KEY | API 密钥 | - |
| LLM_BASE_URL | API 地址（非 Anthropic 时必填） | - |
| LLM_MODEL | 模型名称（非 Anthropic 时必填） | - |

支持任意兼容 OpenAI Chat Completions 格式的 API。
