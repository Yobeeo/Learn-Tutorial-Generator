---
name: learn-review-page-length-standard
description: Updated dimension 6 page-length check to match learn tiered standard
---

**Status:** DONE
**Test Summary:** Updated dimension 6 page-length check to match learn tiered standard
**Concerns:** None

**Exact Edit:**

File: `d:\Code\lesson\.claude\skills\learn-review\SKILL.md` (line 279)

Changed the **篇幅检查** line in Dimension 6 from:
```
每章总行数是否 ≥ 150 行 Markdown？
```
to:
```
每章总行数是否达到用户水平分级下限（Level 1-2 ≥ 200 行，Level 3-4 ≥ 150 行，Level 5 ≥ 120 行）？
```

This aligns the learn-review skill's page-length standard with the tiered levels defined in `../_shared/user-levels.md`, replacing the flat 150-line threshold with level-specific minimums.
