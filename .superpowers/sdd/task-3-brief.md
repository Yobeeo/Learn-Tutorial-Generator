# Task Brief: Remove Dead Code — Chapter 3 FindPivot

**Goal:** Remove dead `FindPivot` and `MedianOf5` functions from chapter 3.

**File to modify:**
- `tutorials/algorithms/chapter-03-searching-and-selection.md`

**Context:** `MedianOfMedians()` directly calls `QuickSelect()` with a teaching comment explaining the simplification. The `FindPivot` and `MedianOf5` functions below are scaffolding from an incomplete BFPRT implementation and are never called.

**Edit:** Find the entire block starting with `// ========== MedianOfMedians BFPRT ==========` and ending just before `// ⚠ 教学简化：MedianOfMedians()` comment. Replace it with just the comment block.

The old block looks like:
```cpp
// ========== MedianOfMedians BFPRT ==========

namespace detail {

// 对 5 个元素插入排序，返回中位数位置
int MedianOf5(std::vector<int>& data, int a, int b, int c, int d, int e) {
  ...
}

int FindPivot(std::vector<int>& data, int left, int right) {
  ...
}
}  // namespace detail

// ⚠ 教学简化：MedianOfMedians() ...
```

Replace with:
```cpp
// ========== MedianOfMedians BFPRT ==========
// ⚠ 教学简化：MedianOfMedians() 此处调用 QuickSelect() 作为快速默认实现。
// 真正的 BFPRT 最坏 O(n) 算法需完整实现递归 pivot 选择——见 ⭐⭐⭐ 挑战练习。
// 当前简化版用于日常使用（QuickSelect 期望 O(n) 在实际中已足够），
// 保留 MedianOfMedians 这个接口名是为了展示"确定性选择算法"的 API 设计。
```

**Verification:** After edit, the file should still have `MedianOfMedians()` function directly calling `QuickSelect()`. No `FindPivot` or `MedianOf5` should remain.

**Commit message:**
```
fix(ch3): remove dead FindPivot/MedianOf5 code

These functions were scaffolding for an incomplete BFPRT
implementation. MedianOfMedians() already correctly delegates
to QuickSelect() with an explanatory comment.

Co-Authored-By: Claude Opus 4.8 (1M context) <noreply@anthropic.com>
```
