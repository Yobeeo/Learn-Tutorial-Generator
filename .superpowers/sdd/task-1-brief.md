# Task Brief: Fix Future References (ch2, ch12)

**Goal:** Remove 2 future references in chapter 2 and 1 in chapter 12. Readers should not be sent to chapters they haven't reached yet.

**Files to modify:**
- `tutorials/algorithms/chapter-02-sorting.md` — 2 edits
- `tutorials/algorithms/chapter-12-greedy.md` — 1 edit

**Exact edits:**

### Edit 1: ch2 L149-150
Replace:
```
详见第 6 章《堆、优先队列与摊还分析》——本章先给结论：
```
With:
```
堆排序的细节和建堆 O(n) 的严格证明会在后续章节展开——本章先给结论：
```

### Edit 2: ch2 L544
Replace:
```
总和 = Σ (n/2ʰ⁺¹)·h = n · Σ h/2ʰ⁺¹ < n —— 等比数列极限。详见第 6 章。
```
With:
```
总和 = Σ (n/2ʰ⁺¹)·h = n · Σ h/2ʰ⁺¹ < n —— 等比数列极限。我们后续会专门讲建堆的 O(n) 证明。
```

### Edit 3: ch12 L114-115
Replace:
```
**常见的贪心成立条件：** 问题具有**拟阵（Matroid）**结构——如最小生成树（Kruskal 算法）。详见第 14 章。
```
With:
```
**常见的贪心成立条件：** 问题具有**拟阵（Matroid）**结构——如最小生成树（Kruskal 算法）。拟阵的精确定义涉及"独立集"的概念，简单来说：如果一个问题的可行解集合满足遗传性和交换性，贪心策略就成立。最小生成树就是一个经典例子——我们会在图算法章节看到它的具体实现。
```

**Verification:** After all edits, run `grep -rn "详见第.*章" tutorials/algorithms/chapter-02-sorting.md tutorials/algorithms/chapter-12-greedy.md` — should return no matches.

**Commit message:**
```
fix: remove future references to later chapters

Readers shouldn't be sent to chapters they haven't reached yet.
- ch2 x2: heap sort and build-heap proof
- ch12: matroid structure

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
```
