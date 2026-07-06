# 代码自动化语法验证

> 本文档是 learn-review 维度 1（代码可运行性）的配套参考。定义代码块分类策略、工具链探测和按语言的语法验证命令。

---

## Step A — 代码块分类

先分类，再决定验证策略。

读取每个代码块时，判断它属于哪种类型：

| 类型 | 特征 | 验证策略 |
|------|------|---------|
| **完整可运行** | 含 `main`/入口函数、import 齐全、自包含 | 自动化语法验证（Step C） |
| **片段** | 缺少 import、只展示关键几行、依赖前文上下文 | 手动审查（检查行内语法、拼写、缩进） |
| **伪代码/示意图** | 不含语言标记或标记为 `text`/`plain` | 跳过语法验证 |

只对「完整可运行」类型的代码块执行自动化验证。片段和伪代码归类为手动审查，不因不完整而被标为语法错误。

**代码块标注优先读取**：如果 learn 技能在代码块上方标注了 `<!-- runnable -->` 或 `<!-- snippet -->`，以标注为准，无需重新判断。

---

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

---

## Step B — 工具探测

运行验证命令前，先用 `{tool} --version`（或等效命令）确认语言工具链已安装。

如果工具不可用，降级为手动审查，并在报告中标注：
> ⚠️ {语言} 工具链未安装，语法检查为手动审查

---

## Step C — 按语言选择检查器

统一使用临时文件方式验证语法——持久化到文件可以避免 shell 转义问题（Python 的三重引号冲突、JavaScript 的 `${}` 模板字符串转义等）。验证完毕后立即删除临时文件。

| 教程语言 | 工具探测 | 验证命令 | 备注 |
|---------|---------|---------|------|
| Python | `python --version` | `python -c "import ast; ast.parse(open('_review_snippet.py').read()); print('OK')"` | `ast.parse` 只做语法解析，不执行代码 |
| JavaScript | `node --version` | `node --check _review_snippet.js` | `--check` 只做语法解析，不执行代码 |
| TypeScript | `npx tsc --version` | `npx tsc --noEmit _review_snippet.ts` | `--noEmit` 只做类型检查，不生成文件 |
| Go | `go version` | `go build -o /dev/null _review_snippet.go` | 编译但不保留二进制 |
| Rust | `rustc --version` | `rustc --edition 2021 --check _review_snippet.rs` | `--check` 停于类型检查阶段 |
| Java | `javac -version` | `javac -Xlint:all _review_snippet.java 2>&1 \| grep -v "class .* is public"` | Java 要求类名=文件名；忽略 "class is public" 错误 |
| 其他语言 | — | 手动审查 import/依赖完整性和语法合理性 | — |

### 为什么弃用管道方式

管道/heredoc 输入虽然避免了临时文件，但在以下场景会引入误报或漏报：

- **Python `ast.parse(r'''...''')`**：当代码中包含 `'''`（文档字符串、多行字符串）时直接崩溃，误报为语法错误
- **JavaScript `new Function(...)`**：编译并执行函数体初始化逻辑，不是纯语法检查；不检测对未定义变量的引用
- **Bash heredoc 中的反引号和 `$`**：需要额外转义层，转义错误会改变代码语义

统一走临时文件避免了所有这些转义问题，且验证语义更准确。

---

## 临时文件规范

- 文件名统一用 `_review_snippet.{ext}`（下划线前缀标记为审查临时文件，不提交）
- 写入项目根目录或 `/tmp/`，**严禁**写入 `tutorials/` 目录
- 验证完毕后**必须立即删除**（用 Bash `rm _review_snippet.{ext}`）
- 如果删除失败（权限等），在报告中标注 `⚠️ 临时文件未清理：_review_snippet.{ext}`
