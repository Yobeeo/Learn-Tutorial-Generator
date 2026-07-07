# Task 3 Report: learn-review — 消除框架检查信息重复

## Status
DONE

## Test Summary
Refactored framework check to reference code-verification.md table

## Concerns
(none)

## Exact Edit Made
Replaced the "框架特定检查" section (lines 214-218) in `.claude/skills/learn-review/SKILL.md`:

**Before (4 bullet items with verbose "教程" phrasing):**
```markdown
**框架特定检查：** 根据 `index.json` 的 `knowledge_checklist.pitfalls` 中记录的框架高频错误，逐项对照代码检查。例如：
- Python 教程 → 检查可变默认参数、缩进混用
- JavaScript/React 教程 → 检查 useEffect 依赖数组、state 不可变更新
- Rust 教程 → 检查所有权/借用/生命周期
- Go 教程 → 检查 err 是否被处理、goroutine 泄漏
```

**After (intro sentence + reference to code-verification.md table + 5 concise bullet items):**
```markdown
**框架特定检查：** 根据 `index.json` 的 `knowledge_checklist.pitfalls` 中记录的框架高频错误逐项对照代码检查。详细陷阱速查见 `references/code-verification.md` 的「框架高频陷阱速查」表。常见高风险模式：
- Python → 可变默认参数、缩进混用
- JavaScript/React → useEffect 依赖数组遗漏、setState 异步性
- Rust → clone() 滥用、unwrap() panic
- Go → err 未处理、goroutine 泄漏
- TypeScript → any 滥用、泛型约束缺失
```

Key changes:
1. Removed redundant "例如：" and "教程" suffix from bullet items
2. Added pointer to `references/code-verification.md` for the full traps table
3. Added TypeScript as a 5th language entry
4. Tightened descriptions to high-risk pattern keywords only
