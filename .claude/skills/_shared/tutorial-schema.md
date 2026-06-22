# 教程文件结构规范

## 目录结构

```
tutorials/{topic-slug}/
├── index.json
├── chapter-01-{slug}.md
├── chapter-02-{slug}.md
└── ...
```

- `{topic-slug}` 为主题英文短名，小写连字符分隔（如 `langgraph`、`react-hooks`）
- 章节文件命名：`chapter-{XX}-{slug}.md`，XX 为两位数字（01, 02, ...）
- 所有文件写入 `tutorials/{topic-slug}/` 目录

## 路径配置

如果项目用相对路径 `TUTORIALS_DIR`，服务器后台进程的 CWD 可能与项目目录不同。解决方案：在 `.env` 中设为绝对路径（如 `TUTORIALS_DIR=d:/Code/lesson/tutorials`）。写完第一章后应验证服务器能正确列出教程。

## index.json 格式

```json
{
  "schema_version": "1.0",
  "id": "{topic-slug}",
  "title": "从零学习 {topic}",
  "language": "zh",
  "created_at": "ISO 8601",
  "user_profile": {
    "topic": "...",
    "why": "...",
    "level": "...",
    "goal": "...",
    "os": "...",
    "dev_tools": "...",
    "hours_per_day": "...",
    "learning_style": "...",
    "project_idea": "...",
    "extended": {
      "debug_skill": "会排查/不会排查/...",
      "ai_assistant": "ChatGPT/Copilot/不用",
      "learning_obstacle": "理解概念/配环境/坚持/...",
      "anchor_tech_stack": "Java 2年/...",
      "content_language_pref": "中文文档/英文文档",
      "reading_environment": "通勤/午休/睡前/...",
      "prior_attempts": "上次卡在环境配置",
      "codebase_familiarity": "理解for循环和class/..."
    }
  },
  "chapters": [
    {
      "file": "chapter-01-intro.md",
      "title": "...",
      "status": "completed",
      "project_symbols_added": ["main", "greet()"]
    }
  ],
  "current_chapter": 0,
  "knowledge_checklist": {
    "core_concepts": ["..."],
    "patterns": ["..."],
    "pitfalls": ["..."],
    "deployment": ["..."],
    "best_practices": ["..."]
  },
  "glossary": [
    {"term": "StateGraph", "chapter": 1, "definition": "LangGraph 的核心类..."}
  ],
  "analogies_used": [
    {"domain": "快递分拣", "chapters": [1, 2]}
  ]
}
```

### 字段说明

| 字段 | 类型 | 说明 |
|------|------|------|
| `schema_version` | string | index.json 结构版本号（当前 "1.0"）。learn-review 据此判断兼容性 |
| `id` | string | 主题英文短名，与目录名一致 |
| `title` | string | 教程标题 |
| `language` | string | 教程语言：`zh`（中文）或 `en`（英文），Phase 1 采集 |
| `created_at` | string | ISO 8601 时间戳 |
| `user_profile` | object | Phase 1 采集的完整用户画像。`extended` 子对象存放从 question-bank 追问中获得的深层洞察（调试能力、AI 辅助习惯、学习障碍、技术锚点等）——这些字段均为可选，有则填无则省略。 |
| `chapters` | array | 章节列表，每项含 file/title/status/`project_symbols_added`（可选） |
| `current_chapter` | number | 当前正在写的章节序号（从 0 开始） |
| `knowledge_checklist` | object | Phase 2 搜索到的完整知识清单（按类别分组） |
| `glossary` | array | 已定义的所有术语，每项含 term/chapter/definition |
| `analogies_used` | array | 已使用的类比领域追踪，每项含 domain/chapters |

### 进度状态

- `pending`：未开始
- `writing`：正在撰写
- `completed`：已完成

每章写完立即更新 `index.json`。对话中断后说「继续生成教程」即可从断点恢复。

**`project_symbols_added`（章节子字段，可选）：** 每章在主线项目上新增的顶级符号名列表（函数名、类名、常量名等）。learn Phase 4 写完代码后填写，learn-review 在维度 6 中据此精确验证主线项目是否贯穿而非断档。纯概念章（无代码实战）此字段为空数组或省略。

## 写文件注意事项

- **Markdown 文件优先使用 `Write` 工具**——避免 shell heredoc 与代码块冲突
- 如果必须用 shell：用 Python 的 `open().write()` 而非 bash heredoc
