---
name: learn-skill-json-validation-after-edit
description: 审查发现的模式问题 → learn SKILL.md 改进建议
metadata:
  type: feedback
---

**发现日期**：2026-06-15
**触发教程**：LangGraph 实战——构建跨平台爆款图文 Agent
**问题模式**：index.json 在逐章更新过程中出现 5 处重复 JSON 字段（`project_symbols_added` 出现两次），原因是每次 Edit 操作替换 `status + project_symbols_added` 时只匹配了 status 行，原有的空 `project_symbols_added: []` 未被替换而是残留。这导致 JSON 解析失败，任何依赖 index.json 的下游工具（learn-review、断点续传、服务器端教程列表）都会报错。
**根因**：learn SKILL.md 的 Phase 5 只说了"每章写完立即更新 index.json 状态"，但没有要求在更新后验证 JSON 有效性。
**建议修改**：在 Phase 5「存储与进度」章节末尾增加一条规则：**更新 index.json 后必须用 `python -c "import json; json.load(open('tutorials/{id}/index.json'))"` 校验 JSON 有效性。校验失败则定位重复键或缺失逗号并修复后重新校验。**
**影响范围**：Phase 5 每章写完后的索引更新流程。所有未来教程的元数据完整性都会被此规则保护。

[[learn-skill-json-validation-after-edit]]

**已应用**：2026-06-15
