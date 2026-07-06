# Learn & Learn-Review 技能同步性修复计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 修复 learn SKILL.md 和 learn-review SKILL.md 之间的 10 处不同步/可优化问题，使两条技能完全对齐。

**Architecture:** 所有修复集中在 3 个文件中：`learn/SKILL.md`、`learn-review/SKILL.md`、`references/code-verification.md`。不涉及新文件创建，仅编辑现有文件的精确行。

**Tech Stack:** Markdown 技能文件、Git Bash

## Global Constraints

- 所有修改必须保持中文撰写，不改变技能的行为逻辑，只增强一致性和健壮性
- 不改变 learn-review 的 8 个维度评分体系
- 不改变 index.json schema 版本（schema_version 仍为 "1.0"）
- 保留所有现有检查项，只补充缺失项

---

### Task 1: learn — 增加外部链接验证预防措施（问题 #1）

**Files:**
- Modify: `.claude/skills/learn/SKILL.md` ~行 472-477「质量」部分

**接口:**
- Consumes: 无
- Produces: 新增一条「外部链接验证」写作规则

- [ ] **Step 1: 在 Phase 4「写作规则」的「质量」部分之后，增加「外部链接验证」子规则**

在 `**质量：**` 块（约行 472-476）之后插入以下内容：

```markdown
**外部链接验证：**
- 每章写完后，对正文中引用的外部 URL（官方文档、参考文章链接）做一次 WebFetch 快速检查（只需确认非 404）
- 发现死链标记为待修，不在当章阻塞发布
- FAQ 部分如有外部链接，同样验证
```

**验证：** 修改后该规则与 learn-review 维度 6 的「外部链接验证」检查项完全对应。

---

### Task 2: learn — 统一篇幅标准（问题 #4）

**Files:**
- Modify: `.claude/skills/learn/SKILL.md` 篇幅下限部分（约行 494-498）

**接口:**
- Consumes: 无
- Produces: 篇幅下限规则改为按用户水平分级

- [ ] **Step 1: 替换现有的「篇幅下限」规则为按用户水平分级版本**

将 learn SKILL.md 中约行 494-498 的：

```markdown
**篇幅下限（写完后自检）：**
- 引用 `_shared/user-levels.md` 的「每章建议字数」标准作为硬下限——对照用户水平确认本章纯讲解部分字数在建议范围内
- 「知识讲解」小节占比 ≥ 全章 40%，「代码实战」小节占比 ≥ 全章 30%，合计 ≥ 70%
- 每章总行数 ≥ 150 行 Markdown
- 如果不够 → 补充知识讲解的深度、代码实战的变体演示、或章节练习的复杂度
```

替换为：

```markdown
**篇幅下限（写完后自检）：**
- 引用 `_shared/user-levels.md` 的「每章建议字数」标准作为硬下限——对照用户水平确认本章纯讲解部分字数在建议范围内
- 「知识讲解」小节占比 ≥ 全章 40%，「代码实战」小节占比 ≥ 全章 30%，合计 ≥ 70%
- 每章总行数按用户水平分级：Level 1-2 ≥ 200 行，Level 3-4 ≥ 150 行，Level 5 ≥ 120 行 Markdown
- 如果不够 → 补充知识讲解的深度、代码实战的变体演示、或章节练习的复杂度
```

**验证：** 确保 learn-review 维度 6 的篇幅检查项也同步更新（见 Task 5）。

---

### Task 3: learn — 修复 Phase 4 编号规范（问题 #3）

**Files:**
- Modify: `.claude/skills/learn/SKILL.md` 写前准备部分（约行 422-428）

**接口:**
- Consumes: 无
- Produces: 编号规范化

- [ ] **Step 1: 修复写前准备中的编号**

将行 422-428 的：

```markdown
**写前准备（每章必做）：**

1. **概念依赖检查**：...
1.5 **概念密度检查**：...
2. **读取前面积累的术语表**：...
```

替换为：

```markdown
**写前准备（每章必做）：**

1. **概念依赖检查**：...
2. **概念密度检查**：统计本章引入的全新概念数（名词/术语/重要的函数或类名），对照 `_shared/user-levels.md` 中用户水平的「每章可承载新概念数」上限。如果超限 → 拆分到两章，或将次要概念降级为「详见官方文档」的延伸阅读。
3. **读取前面积累的术语表**：从 index.json 的 `glossary` 数组中读取所有已定义的术语。本章不能重新定义这些术语，只能引用。
```

**验证：** 编号连续无跳跃（1, 2, 3），内容不变。

---

### Task 4: learn — LLM 规则条件化（问题 #7）

**Files:**
- Modify: `.claude/skills/learn/SKILL.md` LLM API 断崖过渡部分（约行 460-466）

**接口:**
- Consumes: 无
- Produces: 规则增加前提条件

- [ ] **Step 1: 在「LLM API 断崖过渡」标题前增加前提条件标注**

将：

```markdown
**LLM API 断崖过渡：**
- 如果前面章节用模拟 LLM，接真实 API 的那一章开头必须：
```

替换为：

```markdown
**LLM API 断崖过渡（仅当教程涉及 LLM 时适用）：**
- 如果前面章节用模拟 LLM，接真实 API 的那一章开头必须：
```

**验证：** 规则语义不变，但消除了 AI 在写非 LLM 教程时的困惑。

---

### Task 5: learn-review — 同步篇幅检查标准（问题 #4 的 learn-review 侧）

**Files:**
- Modify: `.claude/skills/learn-review/SKILL.md` 维度 6 篇幅检查部分（约行 279）

**接口:**
- Consumes: 无
- Produces: 篇幅检查与 learn 规则对齐

- [ ] **Step 1: 更新维度 6 的篇幅检查规则**

将行 279 的：

```markdown
- [ ] **篇幅检查**：每章总行数是否 ≥ 150 行 Markdown？对照 `../_shared/user-levels.md` 中用户水平的建议字数范围——该章纯讲解部分字数是否在范围内？低于下限 → 🟡 "内容量可能不足，建议补充知识讲解深度或代码变体演示"。
```

替换为：

```markdown
- [ ] **篇幅检查**：每章总行数是否达到用户水平分级下限（Level 1-2 ≥ 200 行，Level 3-4 ≥ 150 行，Level 5 ≥ 120 行）？对照 `../_shared/user-levels.md` 中用户水平的建议字数范围——该章纯讲解部分字数是否在范围内？低于下限 → 🟡 "内容量可能不足，建议补充知识讲解深度或代码变体演示"。
```

**验证：** 与 learn Task 2 的输出完全一致。

---

### Task 6: learn-review — 单章审查增加维度覆盖率声明和最后一章检查（问题 #8, #10）

**Files:**
- Modify: `.claude/skills/learn-review/SKILL.md` 单章审查模式部分（约行 461-470）

**接口:**
- Consumes: 无
- Produces: 增强单章审查报告的完整性

- [ ] **Step 1: 在单章审查模式开头增加维度覆盖率声明**

在单章审查模式标题后（行 463 之前）插入：

```markdown
> ⚠️ 单章审查模式：仅覆盖 4/8 个维度（代码可运行性、结构完整性、练习质量、语言难度）。跨章引用、难度曲线、内容重复、个性化一致性需要全教程审查。
```

- [ ] **Step 2: 在单章审查维度 2 检查项中增加最后一章结语检查**

将行 466 的：

```markdown
2. 维度 2（跨章引用）只检查引用指向的章节是否存在
```

替换为：

```markdown
2. 维度 2（跨章引用）只检查引用指向的章节是否存在；如果是最后一章，检查「下章预告」是否替换为了「🎉 结语」
```

**验证：** 单章审查报告现在会明确声明覆盖范围，并且最后一章的结语格式也会被检查。

---

### Task 7: learn-review — 修复滚动审查的跨平台兼容（问题 #2）

**Files:**
- Modify: `.claude/skills/learn-review/SKILL.md` 滚动审查模式分批规则部分（约行 85-88）

**接口:**
- Consumes: 无
- Produces: 行数统计命令跨平台兼容

- [ ] **Step 1: 在分批规则中增加跨平台行数统计说明**

在「先扫描 `index.json` 获取总章数和每章文件名」之后、「用 Grep 统计每章行数（`wc -l`）」之前插入：

```markdown
- 如果 `wc -l` 不可用（如 Windows 原生环境），用 `python -c "print(len(open(f'{chapter_file}').readlines()))"` 替代
```

**验证：** 在 Windows 平台上也能正常执行滚动审查。

---

### Task 8: code-verification — 补充框架特定陷阱列表（问题 #6）

**Files:**
- Modify: `.claude/skills/learn-review/references/code-verification.md`

**接口:**
- Consumes: 无
- Produces: 新增框架陷阱速查表

- [ ] **Step 1: 在维度 1「框架特定检查」段落之后，增加陷阱速查表**

在 `references/code-verification.md` 中，维度 1 关于「框架特定检查」的段落（learn-review SKILL.md 行 209-213）对应的参考文档中，在 Step A 之前插入一个新的速查表章节：

```markdown
## 框架高频陷阱速查

> 供 learn-review 维度 1 审查时对照检查。每条列出 2-3 个最常见错误。

| 语言/框架 | 高频陷阱 |
|-----------|---------|
| Python | 可变默认参数（`def f(lst=[])`）、缩进混用（tab+space）、`yield` 未理解导致生成器行为意外 |
| JavaScript/React | `useEffect` 依赖数组遗漏导致无限渲染、`setState` 异步性导致立即读取旧值、解构 props 未处理 undefined |
| TypeScript | `any` 滥用掩盖类型错误、泛型约束缺失导致运行时错误 |
| Rust | `clone()` 滥用导致性能退化、`unwrap()` 在生产代码中 panic、生命周期标注缺失 |
| Go | `err` 未处理（编译器拦截但 `defer` 顺序误解）、goroutine 泄漏（channel 未关闭） |
| Java | 可变默认参数类似物（静态可变字段）、equals/hashCode 未配对重写 |
| 其他语言 | 手动审查 import/依赖完整性和语法合理性 |
```

**验证：** 此表与 learn-review 维度 1 的「框架特定检查」段落完全对应。

---

### Task 9: learn — 增加 index.json schema 迁移说明（问题 #9）

**Files:**
- Modify: `.claude/skills/learn/SKILL.md` Phase 5 末尾（约行 618-622）

**接口:**
- Consumes: 无
- Produces: 新增 schema 迁移规则

- [ ] **Step 1: 在 Phase 5「写文件注意事项」之后，增加 Schema 迁移规则**

在行 622（`---` 之前）插入：

```markdown
### Schema 迁移

如果 `_shared/tutorial-schema.md` 的 schema 版本升级，旧教程的 `index.json` 在下次读写时自动迁移到新格式：
1. 读取 `index.json` 的 `schema_version` 字段
2. 与 `tutorial-schema.md` 中的最新版本对比
3. 如果版本不一致，按 schema 变更说明补全缺失字段（新字段设默认值），然后写回
4. 更新 `schema_version` 为新版本号
```

**验证：** 确保将来 schema 演进时不会破坏已有教程。

---

### Task 10: learn-review — 增加 JSON 有效性校验（来自 memory 反馈闭环）

**Files:**
- Modify: `.claude/skills/learn-review/SKILL.md` Step 1 确定审查目标之后

**接口:**
- Consumes: 无
- Produces: 新增 index.json 有效性预检

- [ ] **Step 1: 在 Step 1 之后、Step 2 之前，增加 index.json 有效性预检**

在 Step 1 和 Step 2 之间插入新的 Step 1.5：

```markdown
### Step 1.5: index.json 有效性预检

读取 `index.json` 后首先用 `python -c "import json; json.load(open('index.json'))"` 校验 JSON 有效性。如果发现重复键、缺失逗号等语法错误 → 报告为 🔴 严重问题，并停止审查（先修复 JSON 再审查）。
```

**验证：** 这与 memory 中 `learn-skill-json-validation-after-edit.md` 的反馈闭环对应——learn 产出的 index.json 可能在编辑后损坏，review 需要先校验。

---

## 执行顺序

所有任务相互独立（除了 Task 2 和 Task 5 需要同步篇幅标准），可以按以下顺序执行：

1. Task 1（外部链接验证）→ 独立
2. Task 3（编号规范）→ 独立
3. Task 4（LLM 条件化）→ 独立
4. Task 2（learn 篇幅分级）→ 独立
5. Task 5（learn-review 篇幅同步）→ 依赖 Task 2 的输出
6. Task 6（单章审查增强）→ 独立
7. Task 7（跨平台兼容）→ 独立
8. Task 8（框架陷阱表）→ 独立
9. Task 9（Schema 迁移）→ 独立
10. Task 10（JSON 预检）→ 独立

建议：先执行 1-4，然后 2+5（成对），最后 6-10。
